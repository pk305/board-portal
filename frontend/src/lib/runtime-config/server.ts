/**
 * Runtime configuration, read from the server environment on every request.
 *
 * Doc 04 principle P6 ("one build, many environments"): the same web image runs
 * in test, staging and production, so browser-facing URLs must not be inlined
 * at build time (no NEXT_PUBLIC_*). The root layout passes them to client code
 * through <RuntimeConfigProvider>, and the proxy uses them for the CSP.
 *
 * Server-only: import from proxy.ts, instrumentation.ts or Server Components.
 */
export type PublicRuntimeConfig = {
  /** Django origin for REST endpoints, e.g. calendar downloads. */
  apiUrl: string;
  /** GraphQL endpoint the browser calls. */
  graphqlUrl: string;
  /** Object storage public endpoint (pre-signed URLs point here). */
  storageUrl: string;
};

const isDev = process.env.NODE_ENV !== "production";

const DEV_DEFAULTS = {
  PUBLIC_API_URL: "http://127.0.0.1:8000",
  PUBLIC_STORAGE_URL: "http://127.0.0.1:9000",
} as const;

/** Variables that must be set when NODE_ENV=production. */
export const REQUIRED_IN_PRODUCTION = ["PUBLIC_API_URL", "PUBLIC_STORAGE_URL", "GRAPHQL_INTERNAL_URL"] as const;

function read(name: string): string | undefined {
  // Bracket access so the bundler never inlines a build-time value.
  const value = process.env[name]?.trim();
  if (value) return value;
  // Transition: during local development accept the old NEXT_PUBLIC_* names.
  if (isDev) return process.env[`NEXT_${name}`]?.trim() || undefined;
  return undefined;
}

const stripSlash = (url: string) => url.replace(/\/+$/, "");

export function getPublicRuntimeConfig(): PublicRuntimeConfig {
  const apiUrl = stripSlash(read("PUBLIC_API_URL") ?? DEV_DEFAULTS.PUBLIC_API_URL);
  return {
    apiUrl,
    graphqlUrl: read("PUBLIC_GRAPHQL_URL") ?? `${apiUrl}/graphql/`,
    storageUrl: stripSlash(read("PUBLIC_STORAGE_URL") ?? DEV_DEFAULTS.PUBLIC_STORAGE_URL),
  };
}

/** Names of required variables that are missing (always empty outside production). */
export function missingRuntimeConfig(): string[] {
  if (isDev) return [];
  return REQUIRED_IN_PRODUCTION.filter((name) => !process.env[name]?.trim());
}

/** Origin of a URL for use in a CSP source list; null if the URL is invalid. */
export function originOf(url: string): string | null {
  try {
    return new URL(url).origin;
  } catch {
    return null;
  }
}
