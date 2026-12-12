import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { GRAPHQL_URL, REFRESH_COOKIE, cookieOptions } from "../cookie";

const REFRESH = `mutation Refresh($t: String!) { refreshToken(refreshToken: $t) { accessToken refreshToken } }`;

/**
 * Rotate tokens server-side; the refresh token never reaches browser JavaScript.
 * Refresh tokens are single use: the cookie is replaced by the new one each time.
 */
export async function POST() {
  const jar = await cookies();
  const token = jar.get(REFRESH_COOKIE)?.value;
  if (!token) return NextResponse.json({ error: "no session" }, { status: 401 });

  const res = await fetch(GRAPHQL_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query: REFRESH, variables: { t: token } }),
    cache: "no-store",
  });
  const body = (await res.json()) as {
    data?: { refreshToken: { accessToken: string; refreshToken: string } };
    errors?: unknown[];
  };
  if (!res.ok || body.errors || !body.data) {
    jar.delete({ name: REFRESH_COOKIE, path: "/api/session" });
    return NextResponse.json({ error: "session expired" }, { status: 401 });
  }
  const next = body.data.refreshToken.refreshToken;
  jar.set(REFRESH_COOKIE, next, cookieOptions(next));
  return NextResponse.json({ accessToken: body.data.refreshToken.accessToken });
}
