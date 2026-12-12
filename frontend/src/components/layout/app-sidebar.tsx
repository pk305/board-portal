"use client";

import Link from "next/link";
import { Suspense } from "react";

import { Logo } from "@/components/Logo";
import { Sidebar, SidebarContent, SidebarFooter, SidebarHeader, SidebarRail, SidebarSeparator } from "@/components/ui/sidebar";
import { useAuth } from "@/lib/auth/AuthProvider";

import { navFor } from "./nav-data";
import { NavGroup } from "./nav-group";
import { NavUser } from "./nav-user";
import { Icon } from "@/components/icons/Icon";

export function AppSidebar() {
  const { me } = useAuth();
  return (
    <Sidebar collapsible="icon">
      <SidebarHeader className="px-4 py-4 group-data-[collapsible=icon]:px-2">
        <Link href="/dashboard" aria-label="Board Portal home" className="flex items-center">
          <Logo variant="light" className="h-9 w-auto group-data-[collapsible=icon]:hidden" />
          <Logo variant="light" mark className="hidden size-8 group-data-[collapsible=icon]:block" />
        </Link>
      </SidebarHeader>
      <SidebarSeparator className="mx-0" />
      <SidebarContent>
        {/* useSearchParams in the nav needs a Suspense boundary. */}
        <Suspense>
          {navFor(me?.role).map((group) => <NavGroup key={group.title} {...group} />)}
        </Suspense>
      </SidebarContent>
      <SidebarFooter>
        <p className="flex items-center gap-2 px-2 text-[11px] text-sidebar-foreground/60 group-data-[collapsible=icon]:hidden">
          <Icon name="verified_user" className="size-3.5" /> Activity is logged
        </p>
        <NavUser />
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  );
}
