// ChemStock's Windows shell: shows the interface in a native window (Windows'
// own WebView2), starts the bundled server and installs updates.
//
// The server (resources/server/chemstock-server.exe, see packaging/) runs the
// API and its own PostgreSQL. It prints its progress ("STAGE backup") on its
// standard output; the shell passes it to the "getting ready" screen. The
// server stops when its standard input closes, which happens when this app
// exits, even after a crash, so PostgreSQL always shuts down cleanly.
//
// Commands for the interface (desktop/src/lib/desktop.js):
//   startup_state                       progress so far; "startup" events follow
//   check_update                        a newer release on GitHub, if any
//   install_update / cancel_update      "update-progress", "update-stage" and
//                                       "update-failed" events report on it

// No console window in release builds.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::fs::OpenOptions;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{SocketAddr, TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStdout, Command, Stdio};
use std::sync::Mutex;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use serde::Serialize;
use tauri::async_runtime::JoinHandle;
use tauri::{AppHandle, Emitter, Manager, RunEvent, State, WebviewUrl, WebviewWindowBuilder};
use tauri_plugin_updater::{Update, UpdaterExt};

/// How long the first start may take (it creates the database).
const START_TIMEOUT: Duration = Duration::from_secs(180);
/// How long the server gets to stop PostgreSQL before it is killed.
const STOP_TIMEOUT: Duration = Duration::from_secs(30);

/// The running server, if this app started one.
struct Server(Mutex<Option<Child>>);

/// One step of the server's start-up, as the server reported it.
#[derive(Clone, Serialize)]
struct Stage {
    name: String,
    detail: Option<String>,
}

/// What the "getting ready" screen shows.
#[derive(Clone, Default, Serialize)]
struct Startup {
    stages: Vec<Stage>,
    ready: bool,
    failed: bool,
}

struct StartupState(Mutex<Startup>);

/// The update found by check_update, waiting for install_update.
struct PendingUpdate(Mutex<Option<Update>>);

/// The download in progress, so that it can be cancelled.
struct Download(Mutex<Option<JoinHandle<()>>>);

#[derive(Serialize)]
struct UpdateInfo {
    version: String,
    current_version: String,
    notes: Option<String>,
}

#[derive(Clone, Serialize)]
struct Progress {
    downloaded: u64,
    total: Option<u64>,
}

/// Where data and logs live: %LOCALAPPDATA%\ChemStockData. Its own folder, apart
/// from the program and from the WebView's data, so neither uninstalling nor
/// the uninstaller's "delete app data" option touches the database.
fn data_dir(app: &AppHandle) -> tauri::Result<PathBuf> {
    Ok(app.path().local_data_dir()?.join("ChemStockData"))
}

/// Notes for troubleshooting, in <data>\logs\desktop.log.
fn note(app: &AppHandle, message: &str) {
    let Ok(dir) = data_dir(app).map(|dir| dir.join("logs")) else {
        return;
    };
    let _ = std::fs::create_dir_all(&dir);
    if let Ok(mut file) = OpenOptions::new()
        .create(true)
        .append(true)
        .open(dir.join("desktop.log"))
    {
        let seconds = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|time| time.as_secs())
            .unwrap_or(0);
        let _ = writeln!(file, "[{seconds}] {message}");
    }
}

fn free_port() -> std::io::Result<u16> {
    Ok(TcpListener::bind(("127.0.0.1", 0))?.local_addr()?.port())
}

/// True when GET /health answers 200.
fn is_healthy(port: u16) -> bool {
    let address = SocketAddr::from(([127, 0, 0, 1], port));
    let Ok(mut stream) = TcpStream::connect_timeout(&address, Duration::from_secs(1)) else {
        return false;
    };
    let _ = stream.set_read_timeout(Some(Duration::from_secs(2)));
    if stream
        .write_all(b"GET /health HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
        .is_err()
    {
        return false;
    }
    let mut buffer = [0u8; 32];
    match stream.read(&mut buffer) {
        // "HTTP/1.1 200 OK"
        Ok(read) => {
            String::from_utf8_lossy(&buffer[..read])
                .split_whitespace()
                .nth(1)
                == Some("200")
        }
        Err(_) => false,
    }
}

fn server_program(resources: &Path) -> PathBuf {
    let name = if cfg!(windows) {
        "chemstock-server.exe"
    } else {
        "chemstock-server"
    };
    resources.join("resources").join("server").join(name)
}

fn start_server(app: &AppHandle, program: &Path, port: u16) -> Result<Child, String> {
    let resources = app
        .path()
        .resource_dir()
        .map_err(|error| error.to_string())?;
    let data = data_dir(app).map_err(|error| error.to_string())?;
    let pg_bin = resources.join("resources").join("postgres").join("bin");

    let mut command = Command::new(program);
    command
        .arg("--data-dir")
        .arg(&data)
        .arg("--pg-bin")
        .arg(&pg_bin)
        .arg("--port")
        .arg(port.to_string())
        .arg("--exit-on-stdin-close")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null());
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        // A hidden console: no black window for the server or PostgreSQL.
        const CREATE_NO_WINDOW: u32 = 0x0800_0000;
        command.creation_flags(CREATE_NO_WINDOW);
    }
    command
        .spawn()
        .map_err(|error| format!("could not start {}: {error}", program.display()))
}

/// Ask the server to stop (close its input), wait, and kill it only if needed.
fn stop_server(child: &mut Child) {
    drop(child.stdin.take());
    let deadline = Instant::now() + STOP_TIMEOUT;
    while Instant::now() < deadline {
        match child.try_wait() {
            Ok(Some(_)) => return,
            Ok(None) => std::thread::sleep(Duration::from_millis(200)),
            Err(_) => break,
        }
    }
    let _ = child.kill();
    let _ = child.wait();
}

fn stop_running_server(app: &AppHandle) {
    let child = app.state::<Server>().0.lock().unwrap().take();
    if let Some(mut child) = child {
        stop_server(&mut child);
        note(app, "server stopped");
    }
}

fn server_has_exited(app: &AppHandle) -> bool {
    let state = app.state::<Server>();
    let mut server = state.0.lock().unwrap();
    match server.as_mut() {
        Some(child) => !matches!(child.try_wait(), Ok(None)),
        None => true,
    }
}

/// Change the start-up state and tell the interface.
fn update_startup(app: &AppHandle, change: impl FnOnce(&mut Startup)) {
    let snapshot = {
        let state = app.state::<StartupState>();
        let mut startup = state.0.lock().unwrap();
        change(&mut startup);
        startup.clone()
    };
    let _ = app.emit("startup", snapshot);
}

/// Pass the server's "STAGE ..." and "DETAIL ..." lines to the interface.
fn read_progress(app: AppHandle, stdout: ChildStdout) {
    for line in BufReader::new(stdout).lines().map_while(Result::ok) {
        if let Some(name) = line.strip_prefix("STAGE ") {
            let stage = Stage {
                name: name.trim().to_string(),
                detail: None,
            };
            update_startup(&app, |startup| startup.stages.push(stage));
        } else if let Some(detail) = line.strip_prefix("DETAIL ") {
            let detail = detail.trim().to_string();
            update_startup(&app, |startup| {
                if let Some(last) = startup.stages.last_mut() {
                    last.detail = Some(detail);
                }
            });
        }
    }
}

/// Wait until the server answers; the "getting ready" screen then gives way.
fn wait_for_server(app: AppHandle, port: u16) {
    let deadline = Instant::now() + START_TIMEOUT;
    loop {
        if is_healthy(port) {
            update_startup(&app, |startup| startup.ready = true);
            return;
        }
        if server_has_exited(&app) {
            note(
                &app,
                "the server exited before it was ready; see server.log",
            );
            break;
        }
        if Instant::now() > deadline {
            note(&app, "the server did not answer in time; see server.log");
            break;
        }
        std::thread::sleep(Duration::from_millis(300));
    }
    update_startup(&app, |startup| startup.failed = true);
}

/// The main window. `api` is the bundled server's address; without it the
/// interface uses "/api" (development, through Vite's proxy).
fn open_window(app: &AppHandle, api: Option<&str>) -> tauri::Result<()> {
    let mut builder = WebviewWindowBuilder::new(app, "main", WebviewUrl::App("index.html".into()))
        .title("ChemStock")
        .inner_size(1280.0, 800.0)
        .min_inner_size(960.0, 640.0);
    if let Some(api) = api {
        // Read by desktop/src/lib/api.js before the interface starts.
        builder =
            builder.initialization_script(format!("window.__CHEMSTOCK_API_BASE__ = '{api}';"));
    }
    builder.build()?;
    Ok(())
}

fn setup(app: &AppHandle) -> Result<(), Box<dyn std::error::Error>> {
    let program = server_program(&app.path().resource_dir()?);
    if cfg!(debug_assertions) && !program.exists() {
        // `npm run tauri dev` without a built server: use the API that runs
        // in Docker or uvicorn, through Vite's "/api" proxy.
        update_startup(app, |startup| startup.ready = true);
        open_window(app, None)?;
        return Ok(());
    }

    let port = free_port()?;
    let mut child = start_server(app, &program, port)?;
    note(app, &format!("server started on port {port}"));
    let stdout = child.stdout.take();
    app.state::<Server>().0.lock().unwrap().replace(child);

    // The window opens at once and shows the "getting ready" screen.
    open_window(app, Some(&format!("http://127.0.0.1:{port}")))?;
    if let Some(stdout) = stdout {
        let reader_app = app.clone();
        std::thread::spawn(move || read_progress(reader_app, stdout));
    }
    let waiter_app = app.clone();
    std::thread::spawn(move || wait_for_server(waiter_app, port));
    Ok(())
}

#[tauri::command]
fn startup_state(state: State<'_, StartupState>) -> Startup {
    state.0.lock().unwrap().clone()
}

/// Look for a newer release. Offline or on any error: no update, no message.
#[tauri::command]
async fn check_update(
    app: AppHandle,
    pending: State<'_, PendingUpdate>,
) -> Result<Option<UpdateInfo>, String> {
    let updater = app.updater().map_err(|error| error.to_string())?;
    match updater.check().await {
        Ok(Some(update)) => {
            let info = UpdateInfo {
                version: update.version.clone(),
                current_version: update.current_version.clone(),
                notes: update.body.clone(),
            };
            pending.0.lock().unwrap().replace(update);
            Ok(Some(info))
        }
        Ok(None) => Ok(None),
        Err(error) => {
            note(&app, &format!("update check failed: {error}"));
            Ok(None)
        }
    }
}

/// Download the update (its signature is checked), stop the server, install.
/// On Windows the installer then replaces the app and opens it again.
#[tauri::command]
fn install_update(
    app: AppHandle,
    pending: State<'_, PendingUpdate>,
    download: State<'_, Download>,
) -> Result<(), String> {
    let update = pending
        .0
        .lock()
        .unwrap()
        .take()
        .ok_or("no update to install")?;
    let task_app = app.clone();
    let handle = tauri::async_runtime::spawn(async move {
        let progress_app = task_app.clone();
        let finish_app = task_app.clone();
        let mut downloaded: u64 = 0;
        let result = update
            .download(
                move |chunk, total| {
                    downloaded += chunk as u64;
                    let _ = progress_app.emit("update-progress", Progress { downloaded, total });
                },
                move || {
                    let _ = finish_app.emit("update-stage", "verify");
                },
            )
            .await;
        match result {
            Ok(bytes) => {
                let _ = task_app.emit("update-stage", "install");
                note(&task_app, &format!("installing version {}", update.version));
                stop_running_server(&task_app);
                if let Err(error) = update.install(bytes) {
                    // The server is already stopped: start everything again.
                    note(&task_app, &format!("update install failed: {error}"));
                    task_app.restart();
                }
            }
            Err(error) => {
                note(&task_app, &format!("update download failed: {error}"));
                let _ = task_app.emit("update-failed", error.to_string());
            }
        }
    });
    download.0.lock().unwrap().replace(handle);
    Ok(())
}

#[tauri::command]
fn cancel_update(download: State<'_, Download>) {
    if let Some(handle) = download.0.lock().unwrap().take() {
        handle.abort();
    }
}

fn main() {
    tauri::Builder::default()
        // Starting ChemStock again only brings the open window forward.
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            if let Some(window) = app.get_webview_window("main") {
                let _ = window.unminimize();
                let _ = window.set_focus();
            }
        }))
        .plugin(tauri_plugin_updater::Builder::new().build())
        .manage(Server(Mutex::new(None)))
        .manage(StartupState(Mutex::new(Startup::default())))
        .manage(PendingUpdate(Mutex::new(None)))
        .manage(Download(Mutex::new(None)))
        .invoke_handler(tauri::generate_handler![
            startup_state,
            check_update,
            install_update,
            cancel_update
        ])
        .setup(|app| setup(app.handle()))
        .build(tauri::generate_context!())
        .expect("ChemStock could not start")
        .run(|app, event| {
            if let RunEvent::Exit = event {
                stop_running_server(app);
            }
        });
}
