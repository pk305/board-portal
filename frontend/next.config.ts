import type { NextConfig } from "next";

// ISO/IEC 27001 A.8.23 / A.8.26 - strict browser security headers. The
// Content-Security-Policy for pages and route handlers is set per request (with
// a nonce and runtime origins) in src/proxy.ts; build assets get a locked-down
// one here.
const securityHeaders = [
  { key: "Strict-Transport-Security", value: "max-age=31536000; includeSubDomains; preload" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "same-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
];

const assetCsp = { key: "Content-Security-Policy", value: "default-src 'none'; frame-ancestors 'none'" };

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  // Next 16 dev blocks cross-origin dev assets/HMR; without this, opening the
  // app at 127.0.0.1 (rather than localhost) never hydrates and hangs on
  // "Securing your session…". Dev-only; ignored by `next build`/`next start`.
  allowedDevOrigins: ["127.0.0.1"],
  output: "standalone",
  async headers() {
    return [
      { source: "/(.*)", headers: securityHeaders },
      { source: "/_next/static/:path*", headers: [assetCsp] },
      { source: "/_next/image", headers: [assetCsp] },
    ];
  },
};

export default nextConfig;
