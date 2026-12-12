import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { GRAPHQL_URL, REFRESH_COOKIE, cookieOptions } from "./cookie";

const LOGOUT = `mutation Logout($t: String!) { logout(refreshToken: $t) { ok } }`;

/** Store refresh token in an httpOnly cookie after login / MFA / password change. */
export async function POST(req: Request) {
  const { refreshToken } = (await req.json()) as { refreshToken?: string };
  if (!refreshToken) return NextResponse.json({ error: "missing token" }, { status: 400 });
  (await cookies()).set(REFRESH_COOKIE, refreshToken, cookieOptions(refreshToken));
  return NextResponse.json({ ok: true });
}

/** Sign out this device: revoke the server-side session, then drop the cookie. */
export async function DELETE() {
  const jar = await cookies();
  const token = jar.get(REFRESH_COOKIE)?.value;
  if (token) {
    await fetch(GRAPHQL_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: LOGOUT, variables: { t: token } }),
      cache: "no-store",
    }).catch(() => undefined); // API down: the session still dies at its idle / absolute limit
  }
  jar.delete({ name: REFRESH_COOKIE, path: "/api/session" });
  return NextResponse.json({ ok: true });
}
