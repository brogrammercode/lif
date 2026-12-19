import { apiRequest } from "../../lib/api-client";
import { clearSession, withBrowserSessionLock } from "../../lib/session";
import { AUTH_PATHS } from "./auth.constant";

export async function signOut() {
  return withBrowserSessionLock(async () => {
    await apiRequest(AUTH_PATHS.LOGOUT, { method: "POST", anonymous: true });
    try {
      window.google?.accounts.id.disableAutoSelect();
    } finally {
      clearSession(true);
    }
  });
}
