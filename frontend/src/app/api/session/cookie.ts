/** Shared refresh-cookie settings for /api/session (document 04 "Session"). */
export const REFRESH_COOKIE = "bp_rt";
export const GRAPHQL_URL = process.env.GRAPHQL_INTERNAL_URL ?? "http://127.0.0.1:8000/graphql/";

const TWELVE_HOURS = 60 * 60 * 12;

/**
 * Cookie lifetime follows the refresh token's own `exp`, which the API caps at
 * 12 hours after sign-in (absolute limit) - refreshing never extends it.
 */
export function maxAgeFor(token: string): number {
  try {
    const payload = JSON.parse(Buffer.from(token.split(".")[1], "base64url").toString("utf8")) as { exp?: number };
    if (payload.exp) return Math.max(0, Math.min(TWELVE_HOURS, payload.exp - Math.floor(Date.now() / 1000)));
  } catch {
    // not a JWT: fall through to the default; the API will reject it anyway
  }
  return TWELVE_HOURS;
}

export function cookieOptions(token: string) {
  return {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "strict" as const,
    path: "/api/session",
    maxAge: maxAgeFor(token),
  };
}
