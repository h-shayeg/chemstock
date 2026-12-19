// The Windows app's commands and events (desktop/src-tauri/src/main.rs).
// In a browser (the Docker preview) there is no Windows shell: isDesktop is false
// and nothing here is called.
import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";

export const isDesktop =
  typeof window !== "undefined" && "__TAURI_INTERNALS__" in window;

/** Follow the server's start-up: onChange gets {stages, ready, failed}. */
export async function watchStartup(onChange) {
  const unlisten = await listen("startup", (event) => onChange(event.payload));
  onChange(await invoke("startup_state"));
  return unlisten;
}

/** A newer release ({version, current_version, notes}) or null. Never throws. */
export async function checkUpdate() {
  try {
    return await invoke("check_update");
  } catch {
    return null;
  }
}

export const installUpdate = () => invoke("install_update");
export const cancelUpdate = () => invoke("cancel_update");

/** Listen to a running update; returns a function that stops listening. */
export async function watchUpdate({ progress, stage, failed }) {
  const stops = await Promise.all([
    listen("update-progress", (event) => progress(event.payload)),
    listen("update-stage", (event) => stage(event.payload)),
    listen("update-failed", (event) => failed(event.payload)),
  ]);
  return () => stops.forEach((stop) => stop());
}
