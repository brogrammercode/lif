import { WORKSPACE_PATH } from "./auth.constant";

const RETURN_TO_KEY = "onemore-admin-google-return-to";

export function isGoogleReturn() {
  return (
    window.location.pathname === "/login" &&
    new URLSearchParams(window.location.search).get("google") === "success"
  );
}

export function rememberLoginDestination(state: unknown) {
  if (state == null) return;
  try {
    sessionStorage.setItem(RETURN_TO_KEY, loginDestination(state));
  } catch {
    // The workspace default still works when session storage is unavailable.
  }
}

export function googleReturnDestination() {
  try {
    return loginDestination({
      returnTo: sessionStorage.getItem(RETURN_TO_KEY),
    });
  } catch {
    return WORKSPACE_PATH;
  }
}

export function clearLoginDestination() {
  try {
    sessionStorage.removeItem(RETURN_TO_KEY);
  } catch {
    // Session storage can be unavailable in private browsers.
  }
}

export function loginDestination(state: unknown): string {
  const path = (state as { returnTo?: unknown } | null)?.returnTo;
  if (
    typeof path !== "string" ||
    !path.startsWith("/") ||
    /[\\\u0000-\u0020]/.test(path)
  )
    return WORKSPACE_PATH;
  try {
    const base = "https://admin.invalid";
    const url = new URL(path, base);
    if (
      url.origin !== base ||
      url.pathname.startsWith("//") ||
      url.pathname.replace(/\/+$/, "") === "/login"
    )
      return WORKSPACE_PATH;
    return url.pathname + url.search + url.hash;
  } catch {
    return WORKSPACE_PATH;
  }
}
