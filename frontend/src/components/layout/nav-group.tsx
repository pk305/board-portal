"use client";

import Link from "next/link";
import { useQuery } from "@apollo/client/react";
import { usePathname, useSearchParams } from "next/navigation";
import { useState, useSyncExternalStore, type ReactNode } from "react";

import { Icon } from "@/components/icons/Icon";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import {
  SidebarGroup,
  SidebarGroupLabel,
  SidebarMenu,
  SidebarMenuBadge,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarMenuSub,
  SidebarMenuSubButton,
  SidebarMenuSubItem,
  useSidebarActions,
} from "@/components/ui/sidebar";
import { ApprovalInboxCountDocument } from "@/features/approvals/data/__generated__/queries.generated";
import { PASSIVE_REQUEST } from "@/lib/auth/session";

import type { NavGroup as NavGroupType, NavLink } from "./nav-data";

/** The current page's icon takes the brand red. */
const ACTIVE_ICON = "data-[active=true]:[&>svg:first-child]:text-sidebar-primary";

/** `location.hash`, kept current as in-page links are followed. Nothing on the server. */
function useHash() {
  return useSyncExternalStore(
    (notify) => {
      window.addEventListener("hashchange", notify);
      window.addEventListener("popstate", notify);
      return () => {
        window.removeEventListener("hashchange", notify);
        window.removeEventListener("popstate", notify);
      };
    },
    () => window.location.hash,
    () => "",
  );
}

/** Items waiting for the user's approval (W8); polled passively so it never keeps a session alive. */
function ApprovalsBadge() {
  const { data } = useQuery(ApprovalInboxCountDocument, { pollInterval: 60_000, context: PASSIVE_REQUEST });
  const count = data?.approvalInboxCount ?? 0;
  if (!count) return null;
  return <SidebarMenuBadge aria-label={`${count} waiting for your approval`}>{count > 99 ? "99+" : count}</SidebarMenuBadge>;
}

/** Whether `url` (path, optional `?query` and `#hash`) is the page being shown. */
function matches(url: string, pathname: string, search: URLSearchParams, hash: string) {
  const parsed = new URL(url, "http://x");
  if (pathname !== parsed.pathname && !pathname.startsWith(`${parsed.pathname}/`)) return false;
  for (const [key, value] of parsed.searchParams) if (search.get(key) !== value) return false;
  return !parsed.hash || parsed.hash === hash;
}

/** The most specific of `links` that matches, so `/documents?type=…` wins over `/documents`. */
function activeLink(links: NavLink[], pathname: string, search: URLSearchParams, hash: string) {
  const score = (url: string) => { const u = new URL(url, "http://x"); return u.pathname.length + [...u.searchParams].length * 100 + (u.hash ? 1000 : 0); };
  return links.filter((l) => matches(l.url, pathname, search, hash)).sort((a, b) => score(b.url) - score(a.url))[0]?.url;
}

export function NavGroup({ title, items }: NavGroupType) {
  const pathname = usePathname();
  const search = useSearchParams();
  const hash = useHash();
  const { setOpenMobile } = useSidebarActions();

  return (
    <SidebarGroup>
      <SidebarGroupLabel className="text-[11px] font-bold uppercase tracking-[0.12em] text-sidebar-foreground/50">{title}</SidebarGroupLabel>
      <SidebarMenu>
        {items.map((item) => {
          if (!item.items) {
            const active = matches(item.url, pathname, search, hash);
            return (
              <SidebarMenuItem key={item.title}>
                <SidebarMenuButton asChild isActive={active} tooltip={item.title} className={ACTIVE_ICON}>
                  <Link href={item.url} aria-current={active ? "page" : undefined} onClick={() => setOpenMobile(false)}>
                    <Icon name={item.icon} />
                    <span>{item.title}</span>
                  </Link>
                </SidebarMenuButton>
                {item.url === "/approvals" && <ApprovalsBadge />}
              </SidebarMenuItem>
            );
          }

          // A parent is "on" while you are anywhere on its page, even between sub-items.
          const onPage = item.items.some((c) => matches(new URL(c.url, "http://x").pathname, pathname, search, hash));
          const activeUrl = activeLink(item.items, pathname, search, hash);
          return (
            <NavCollapsible key={item.title} active={onPage}>
              <SidebarMenuItem>
                <CollapsibleTrigger asChild>
                  <SidebarMenuButton tooltip={item.title} isActive={onPage} className={ACTIVE_ICON}>
                    <Icon name={item.icon} />
                    <span>{item.title}</span>
                    <Icon name="chevron_right" className="ms-auto transition-transform duration-200 group-data-[state=open]/collapsible:rotate-90" />
                  </SidebarMenuButton>
                </CollapsibleTrigger>
                <CollapsibleContent>
                  <SidebarMenuSub>
                    {item.items.map((child) => (
                      <SidebarMenuSubItem key={child.title}>
                        <SidebarMenuSubButton asChild isActive={child.url === activeUrl}>
                          <Link href={child.url} aria-current={child.url === activeUrl ? "page" : undefined} onClick={() => setOpenMobile(false)}>
                            <span>{child.title}</span>
                          </Link>
                        </SidebarMenuSubButton>
                      </SidebarMenuSubItem>
                    ))}
                  </SidebarMenuSub>
                </CollapsibleContent>
              </SidebarMenuItem>
            </NavCollapsible>
          );
        })}
      </SidebarMenu>
    </SidebarGroup>
  );
}

/** Open while one of its pages is showing; otherwise the user opens and shuts it. */
function NavCollapsible({ active, children }: { active: boolean; children: ReactNode }) {
  const [open, setOpen] = useState(active);
  const [wasActive, setWasActive] = useState(active);
  if (active !== wasActive) {
    setWasActive(active);
    if (active) setOpen(true);
  }
  return (
    <Collapsible asChild open={open} onOpenChange={setOpen} className="group/collapsible">
      {children}
    </Collapsible>
  );
}
