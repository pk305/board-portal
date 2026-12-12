"use client";

import { ApolloProvider } from "@apollo/client/react";
import { useState, type ReactNode } from "react";

import { useRuntimeConfig } from "@/lib/runtime-config/client";

import { makeClient } from "./client";

/**
 * Board papers are confidential and user-specific, so the portal renders data
 * client-side only (no SSR caching of authenticated responses).
 */
export function ApolloWrapper({ children }: { children: ReactNode }) {
  const { graphqlUrl } = useRuntimeConfig();
  const [client] = useState(() => makeClient(graphqlUrl));
  return <ApolloProvider client={client}>{children}</ApolloProvider>;
}
