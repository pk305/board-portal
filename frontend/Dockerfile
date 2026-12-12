# syntax=docker/dockerfile:1
# Board Portal web (Next.js standalone). One image for every environment:
# no URLs or secrets are baked in; configuration is runtime env only (see
# .env.example). Doc 05: base image pinned by version and digest, pnpm pinned
# via package.json "packageManager" (with checksum), installs from the lock file.

# node:26.15.0-alpine (multi-arch index digest, resolved 2026-12-12)
ARG NODE_IMAGE=node:26.15.0-alpine@sha256:86e5f875d14818ce8131f24a3e8936c20694140045b8f03b645e60534852424e

FROM ${NODE_IMAGE} AS base
ENV NEXT_TELEMETRY_DISABLED=1 \
    COREPACK_ENABLE_DOWNLOAD_PROMPT=0
# Corepack is not bundled with Node 25+; install a pinned version, then let it
# fetch the exact pnpm named (and checksummed) in package.json.
RUN npm install -g --force corepack@0.37.0 && corepack enable pnpm
WORKDIR /app

FROM base AS deps
COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile

FROM base AS build
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN pnpm build

FROM ${NODE_IMAGE} AS runtime
WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    HOSTNAME=0.0.0.0 \
    PORT=3000
RUN addgroup -S -g 10001 web && adduser -S -D -H -u 10001 -G web web
# App files stay root-owned (read-only to the runtime user); only Next's cache
# directory is writable.
COPY --from=build /app/public ./public
COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
RUN mkdir -p .next/cache && chown web:web .next/cache
USER 10001:10001
EXPOSE 3000
CMD ["node", "server.js"]
