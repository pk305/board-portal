import { NextResponse, type NextRequest } from "next/server";

import { getPublicRuntimeConfig, originOf } from "@/lib/runtime-config/server";

/**
 * ISO/IEC 27001 A.8.23 / A.8.26 - strict Content Security Policy with a fresh
 * nonce per request. Next.js reads the nonce from the request's CSP header and
 * puts it on its own scripts; 'strict-dynamic' lets those scripts load the
 * page's chunks, so no 'unsafe-inline' is needed for scripts.
 *
 * style-src keeps 'unsafe-inline': Radix UI and sonner set inline style
 * attributes, which nonces cannot cover.
 *
 * Origins come from the runtime environment (see lib/runtime-config), so one
 * image serves every environment.
 */
export function proxy(request: NextRequest) {
  const nonce = Buffer.from(crypto.randomUUID()).toString("base64");
  const isDev = process.env.NODE_ENV === "development";
  const { apiUrl, graphqlUrl, storageUrl } = getPublicRuntimeConfig();
  const connect = [...new Set([apiUrl, graphqlUrl, storageUrl].map(originOf).filter(Boolean))].join(" ");
  const storage = originOf(storageUrl) ?? "";

  const csp = [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${isDev ? " 'unsafe-eval'" : ""}`,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob:",
    "font-src 'self' data:",
    `connect-src 'self' ${connect}`,
    `frame-src 'self' ${storage} blob:`,
    "object-src 'none'",
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "form-action 'self'",
  ].join("; ");

  const requestHeaders = new Headers(request.headers);
  requestHeaders.set("x-nonce", nonce);
  requestHeaders.set("Content-Security-Policy", csp);

  const response = NextResponse.next({ request: { headers: requestHeaders } });
  response.headers.set("Content-Security-Policy", csp);
  return response;
}

export const config = {
  // Everything except build assets, which get a static CSP from next.config.ts.
  matcher: ["/((?!_next/static|_next/image).*)"],
};
