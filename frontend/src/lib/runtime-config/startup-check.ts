import { missingRuntimeConfig } from "./server";

/** Node.js-only: exit if production runs without its required runtime configuration. */
export function assertRuntimeConfig() {
  const missing = missingRuntimeConfig();
  if (missing.length > 0) {
    console.error(`Board Portal web: missing required environment variable(s): ${missing.join(", ")}`);
    process.exit(1);
  }
}
