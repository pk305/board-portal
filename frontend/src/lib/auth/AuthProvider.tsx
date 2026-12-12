"use client";

import { useApolloClient, useQuery } from "@apollo/client/react";
import { useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

import { MeDocument, type MeQuery as MeQueryResult } from "@/features/auth/data/__generated__/queries.generated";
import { SystemSettingsDocument } from "@/features/settings/data/__generated__/queries.generated";

import { clearSession, getAccessToken, persistSession, refreshAccessToken, setAccessToken } from "./session";

type Me = MeQueryResult["me"];

interface AuthCtx {
  me: Me | null;
  loading: boolean;
  completeSignIn: (accessToken: string, refreshToken: string) => Promise<void>;
  signOut: () => Promise<void>;
  hasRole: (...roles: string[]) => boolean;
}

const Ctx = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const client = useApolloClient();
  const [ready, setReady] = useState(false);
  // State, not getAccessToken(), so that `skip` re-renders: Apollo 4 does not
  // surface a refetch() result while the query is still skipped.
  const [hasToken, setHasToken] = useState(false);

  // Restore a session from the httpOnly refresh cookie on first load.
  useEffect(() => {
    (getAccessToken() ? Promise.resolve(getAccessToken()) : refreshAccessToken())
      .then((token) => setHasToken(!!token))
      .finally(() => setReady(true));
  }, []);

  const { data, loading, refetch } = useQuery(MeDocument, { skip: !ready || !hasToken, fetchPolicy: "network-only" });

  const completeSignIn = useCallback(
    async (access: string, refresh: string) => {
      setAccessToken(access);
      await persistSession(refresh);
      if (hasToken) await refetch();
      else setHasToken(true);
    },
    [hasToken, refetch],
  );

  const signOut = useCallback(async () => {
    await clearSession();
    await client.clearStore();
    window.location.href = "/login";
  }, [client]);

  const me = data?.me ?? null;
  const hasRole = useCallback((...roles: string[]) => !!me && roles.includes(me.role), [me]);

  return (
    <Ctx.Provider value={{ me, loading: !ready || loading, completeSignIn, signOut, hasRole }}>{children}</Ctx.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}

/**
 * Redirects to /login when there is no session; signs out after the idle
 * timeout set in System settings (A.8.5), `fallbackIdleMinutes` until it loads.
 */
export function useRequireAuth(fallbackIdleMinutes = 30) {
  const { me, loading, signOut } = useAuth();
  const router = useRouter();
  const policy = useQuery(SystemSettingsDocument, { skip: !me });
  const idleMinutes = policy.data?.systemSettings.sessionIdleTimeoutMinutes ?? fallbackIdleMinutes;

  useEffect(() => {
    if (!loading && !me) router.replace("/login");
  }, [loading, me, router]);

  useEffect(() => {
    if (!me) return;
    let timer: ReturnType<typeof setTimeout>;
    const reset = () => {
      clearTimeout(timer);
      timer = setTimeout(signOut, idleMinutes * 60_000);
    };
    const events = ["mousemove", "keydown", "click", "touchstart"] as const;
    events.forEach((e) => window.addEventListener(e, reset, { passive: true }));
    reset();
    return () => {
      clearTimeout(timer);
      events.forEach((e) => window.removeEventListener(e, reset));
    };
  }, [me, signOut, idleMinutes]);

  return { me, loading };
}
