"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import Link from "next/link";
import { useState, type ReactNode } from "react";

import { AppSidebar } from "@/components/layout/app-sidebar";
import { ErrorNote } from "@/components/common";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Separator } from "@/components/ui/separator";
import { SidebarInset, SidebarProvider, SidebarTrigger } from "@/components/ui/sidebar";
import { MarkReadDocument } from "@/features/notifications/data/__generated__/mutations.generated";
import { NotificationsDocument } from "@/features/notifications/data/__generated__/queries.generated";
import { AcceptPrivacyNoticeDocument } from "@/features/profile/data/__generated__/mutations.generated";
import { useAuth } from "@/lib/auth/AuthProvider";
import { PASSIVE_REQUEST } from "@/lib/auth/session";
import { fromNow } from "@/lib/format";
import { cn } from "@/lib/utils";
import { Icon } from "@/components/icons/Icon";

function NotificationBell() {
  const [open, setOpen] = useState(false);
  const { data, refetch } = useQuery(NotificationsDocument, { pollInterval: 60_000, context: PASSIVE_REQUEST });
  const [markRead] = useMutation(MarkReadDocument, { onCompleted: () => refetch() });
  const count = data?.unreadNotificationCount ?? 0;
  return (
    <DropdownMenu open={open} onOpenChange={setOpen}>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="icon" className="relative hover:bg-panel">
          {/* Name comes from the content, so it includes the visible count (WCAG 2.5.3). */}
          <span className="sr-only">Notifications</span>
          <Icon name="notifications" className="h-5 w-5" />
          {count > 0 && (
            <span className="absolute -right-0.5 -top-0.5 grid h-4 min-w-4 place-items-center rounded-full bg-brand px-1 text-[10px] font-bold text-white">
              {count}<span className="sr-only"> unread</span>
            </span>
          )}
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-80 p-0">
        <div className="flex items-center justify-between px-3 py-2">
          <span className="text-sm font-bold">Notifications</span>
          <DropdownMenuItem
            className="px-1 py-0.5 text-xs text-muted-foreground hover:text-ink focus:text-ink"
            onSelect={(e) => { e.preventDefault(); markRead({ variables: { ids: null } }); }}
          >
            Mark all read
          </DropdownMenuItem>
        </div>
        <DropdownMenuSeparator className="mx-0 my-0" />
        <div className="max-h-96 overflow-auto">
          {data?.notifications.map((n) => (
            <DropdownMenuItem key={n.id} asChild className={cn("block rounded-none border-b px-3 py-2 text-sm", !n.readAt && "bg-zebra")}>
              <Link href={n.link || "#"} onClick={() => { setOpen(false); markRead({ variables: { ids: [n.id] } }); }}>
                <p className="font-semibold">{n.title}</p>
                {n.body && <p className="text-xs text-muted-foreground">{n.body}</p>}
                <p className="mt-0.5 text-[11px] text-muted-foreground">{fromNow(n.createdAt)}</p>
              </Link>
            </DropdownMenuItem>
          ))}
          {!data?.notifications.length && <p className="px-3 py-6 text-center text-sm text-muted-foreground">You&apos;re all caught up.</p>}
        </div>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

/** M01 workflow step 5: on first use the user accepts the privacy notice (Data Protection Act 2019). */
function PrivacyNoticePrompt() {
  const { me } = useAuth();
  const [accept, state] = useMutation(AcceptPrivacyNoticeDocument);
  if (!me || me.privacyNoticeAcceptedAt) return null;
  return (
    <Dialog open>
      <DialogContent showCloseButton={false} onEscapeKeyDown={(e) => e.preventDefault()} onInteractOutside={(e) => e.preventDefault()}>
        <DialogHeader>
          <DialogTitle>Privacy notice</DialogTitle>
          <DialogDescription asChild>
            <div className="space-y-2 text-sm">
              <p>
                The Board Portal processes your personal data - name, contact details, role, board seats, declarations,
                sign-in and access records, and votes - to run the group&apos;s boards and committees and to meet its
                legal and regulatory obligations, in line with the Kenya Data Protection Act 2019.
              </p>
              <p>
                Your data is hosted in Kenya, access follows your board seats, and every action is logged. Ask the company
                secretary or the Data Protection Officer to see or correct your data.
              </p>
            </div>
          </DialogDescription>
        </DialogHeader>
        <ErrorNote error={state.error} />
        <DialogFooter>
          <Button disabled={state.loading} onClick={() => accept()}>I have read and accept the privacy notice</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

/** Portal chrome after the Elite SACCO shell: collapsible sidebar, slim header, scrolling content. */
export function PortalShell({ children }: { children: ReactNode }) {
  return (
    <SidebarProvider>
      {/* WCAG 2.4.1: first tab stop skips the sidebar and header. */}
      <a href="#content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded-md focus:bg-background focus:px-3 focus:py-2 focus:text-sm focus:font-semibold focus:shadow-md focus:ring-2 focus:ring-ring">
        Skip to main content
      </a>
      <AppSidebar />
      <SidebarInset className="min-w-0 bg-page">
        <header className="sticky top-0 z-10 flex h-14 shrink-0 items-center gap-3 border-b bg-background/90 px-4 backdrop-blur">
          <SidebarTrigger className="-ms-1" />
          <Separator orientation="vertical" className="h-5!" />
          <span className="text-sm font-semibold">Board Portal</span>
          <div className="ms-auto flex items-center gap-1">
            <NotificationBell />
          </div>
        </header>
        <main id="content" tabIndex={-1} className="w-full flex-1 px-4 py-6 outline-none md:px-6">{children}</main>
        <PrivacyNoticePrompt />
      </SidebarInset>
    </SidebarProvider>
  );
}
