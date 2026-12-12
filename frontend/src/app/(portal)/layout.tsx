"use client";

import type { ReactNode } from "react";

import { PortalShell } from "@/components/PortalShell";
import { Spinner } from "@/components/common";
import { useRequireAuth } from "@/lib/auth/AuthProvider";

export default function PortalLayout({ children }: { children: ReactNode }) {
  const { me, loading } = useRequireAuth(30);
  if (loading || !me) {
    return (
      <div className="grid min-h-screen place-items-center">
        <Spinner label="Securing your session…" />
      </div>
    );
  }
  return <PortalShell>{children}</PortalShell>;
}
