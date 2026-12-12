"use client";

import { createContext, useContext, type ReactNode } from "react";

import type { PublicRuntimeConfig } from "./server";

const RuntimeConfigContext = createContext<PublicRuntimeConfig | null>(null);

/** Provides the browser-facing URLs the root layout read from the server environment. */
export function RuntimeConfigProvider({ value, children }: { value: PublicRuntimeConfig; children: ReactNode }) {
  return <RuntimeConfigContext.Provider value={value}>{children}</RuntimeConfigContext.Provider>;
}

export function useRuntimeConfig(): PublicRuntimeConfig {
  const value = useContext(RuntimeConfigContext);
  if (!value) throw new Error("useRuntimeConfig must be used inside <RuntimeConfigProvider>");
  return value;
}
