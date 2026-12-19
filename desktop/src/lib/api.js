// The only place that talks to the ChemStock API.

// Where the API is. The Windows app (desktop/src-tauri) sets
// window.__CHEMSTOCK_API_BASE__ to its bundled server, which listens on a free
// port of 127.0.0.1. Otherwise VITE_API_BASE decides (default "/api", proxied
// to the API by nginx or Vite).
export function resolveBase(injected, configured) {
  return (injected || configured || "/api").replace(/\/$/, "");
}

const BASE = resolveBase(
  globalThis.__CHEMSTOCK_API_BASE__,
  import.meta.env.VITE_API_BASE,
);
const TOKEN_KEY = "chemstock.token";

const MESSAGES = {
  401: "نام کاربری یا رمز عبور درست نیست.",
  403: "اجازه‌ی این کار را ندارید.",
  404: "موردی که دنبالش بودید پیدا نشد.",
  429: "تلاش‌های ناموفق زیاد بود. چند دقیقه‌ی دیگر دوباره امتحان کنید.",
};

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

// sessionStorage: closing the app logs the user out.
export function getToken() {
  try {
    return sessionStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

function setToken(token) {
  try {
    if (token) sessionStorage.setItem(TOKEN_KEY, token);
    else sessionStorage.removeItem(TOKEN_KEY);
  } catch {
    // Storage can be unavailable; the user then logs in again.
  }
}

export async function request(path, { method = "GET", body, form } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let payload;
  if (form) {
    payload = new URLSearchParams(form);
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(BASE + path, { method, headers, body: payload });
  } catch {
    throw new ApiError(
      "ارتباط با سرور برقرار نشد. روشن بودن سرور را بررسی کنید.",
      0,
    );
  }

  if (!response.ok) {
    if (response.status === 401 && token) setToken(null);
    const message =
      MESSAGES[response.status] ?? `خطای سرور (${response.status})`;
    throw new ApiError(message, response.status);
  }
  return response.status === 204 ? null : response.json();
}

export async function login(username, password) {
  const data = await request("/auth/login", {
    method: "POST",
    form: { username, password },
  });
  setToken(data.access_token);
  return request("/auth/me");
}

export function logout() {
  setToken(null);
}

/** ChemStock's version, as the server reports it (pyproject.toml). */
export async function serverVersion() {
  return (await request("/health")).version;
}

export function currentUser() {
  return getToken() ? request("/auth/me") : Promise.resolve(null);
}
