/**
 * Runs once when the server starts. In production, refuse to start without the
 * runtime configuration (doc 04 P6: one image, configured per environment),
 * rather than serving pages that point browsers at a developer's laptop.
 */
export async function register() {
  if (process.env.NEXT_RUNTIME === "nodejs" && process.env.NEXT_PHASE !== "phase-production-build") {
    const { assertRuntimeConfig } = await import("@/lib/runtime-config/startup-check");
    assertRuntimeConfig();
  }
}
