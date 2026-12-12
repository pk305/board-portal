/**
 * Token handling (ISO/IEC 27001 A.8.5):
 *  - access token: memory only (never localStorage) - 15 min lifetime
 *  - refresh token: httpOnly, Secure, SameSite=Strict cookie set by the Next.js
 *    route handler /api/session - JavaScript can never read it.
 */
let accessToken: string | null = null;
const listeners = new Set<(t: string | null) => void>();

export function getAccessToken() {
  return accessToken;
}

export function setAccessToken(token: string | null) {
  accessToken = token;
  listeners.forEach((l) => l(token));
}

export function onTokenChange(fn: (t: string | null) => void) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

/** Store the refresh token server-side in an httpOnly cookie. */
export async function persistSession(refreshToken: string) {
  await fetch("/api/session", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refreshToken }),
  });
}

let refreshing: Promise<string | null> | null = null;

/** Exchange the httpOnly refresh cookie for a new access token (deduplicated). */
export function refreshAccessToken(): Promise<string | null> {
  if (!refreshing) {
    refreshing = fetch("/api/session/refresh", { method: "POST" })
      .then(async (r) => (r.ok ? ((await r.json()) as { accessToken: string }).accessToken : null))
      .catch(() => null)
      .then((t) => {
        setAccessToken(t);
        refreshing = null;
        return t;
      });
  }
  return refreshing;
}

export async function clearSession() {
  setAccessToken(null);
  await fetch("/api/session", { method: "DELETE" });
}

/**
 * Apollo context for background polling: the API serves it but does not count it
 * as user activity, so the server-side idle timeout (M01-R5) still applies.
 */
export const PASSIVE_REQUEST = { headers: { "X-Portal-Passive": "1" } } as const;
