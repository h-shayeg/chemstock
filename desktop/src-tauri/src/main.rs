// ChemStock's Windows shell: starts the bundled server, waits until it answers,
// then shows the interface in a native window (Windows' own WebView2).
//
// The server (resources/server/chemstock-server.exe, see packaging/) runs the
// API and its own PostgreSQL. It stops when its standard input closes, which
// happens when this app exits, even after a crash, so PostgreSQL always shuts
// down cleanly.

// No console window in release builds.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::fs::OpenOptions;
use std::io::{Read, Write};
use std::net::{SocketAddr, TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use tauri::{AppHandle, Manager, RunEvent, WebviewUrl, WebviewWindowBuilder};

/// How long the first start may take (it creates the database).
const START_TIMEOUT: Duration = Duration::from_secs(180);
/// How long the server gets to stop PostgreSQL before it is killed.
const STOP_TIMEOUT: Duration = Duration::from_secs(30);

/// The running server, if this app started one.
struct Server(Mutex<Option<Child>>);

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
        .stdout(Stdio::null())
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

fn server_has_exited(app: &AppHandle) -> bool {
    let state = app.state::<Server>();
    let mut server = state.0.lock().unwrap();
    match server.as_mut() {
        Some(child) => !matches!(child.try_wait(), Ok(None)),
        None => true,
    }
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
        open_window(app, None)?;
        return Ok(());
    }

    let port = free_port()?;
    let child = start_server(app, &program, port)?;
    note(app, &format!("server started on port {port}"));
    app.state::<Server>().0.lock().unwrap().replace(child);

    // Wait for the server in the background; the window opens when it answers.
    let app = app.clone();
    std::thread::spawn(move || {
        let api = format!("http://127.0.0.1:{port}");
        let deadline = Instant::now() + START_TIMEOUT;
        loop {
            if is_healthy(port) {
                break;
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
        // Even if the server failed, open the window: the login screen then
        // says that it cannot reach the server.
        if let Err(error) = open_window(&app, Some(&api)) {
            note(&app, &format!("could not open the window: {error}"));
            app.exit(1);
        }
    });
    Ok(())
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
        .manage(Server(Mutex::new(None)))
        .setup(|app| setup(app.handle()))
        .build(tauri::generate_context!())
        .expect("ChemStock could not start")
        .run(|app, event| {
            if let RunEvent::Exit = event {
                let child = app.state::<Server>().0.lock().unwrap().take();
                if let Some(mut child) = child {
                    stop_server(&mut child);
                    note(app, "server stopped");
                }
            }
        });
}
