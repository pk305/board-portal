"use client";

import { useQuery } from "@apollo/client/react";
import Link from "next/link";

import { EmptyState, ErrorNote, SectionCard, SectionHeading, Spinner, StatusBadge, Tile } from "@/components/common";
import { Button } from "@/components/ui/button";
import { DashboardDocument } from "@/features/dashboard/data/__generated__/queries.generated";
import { useAuth } from "@/lib/auth/AuthProvider";
import { fmtDate, fmtDateTime, fmtTime, humanize } from "@/lib/format";
import { cn } from "@/lib/utils";
import { Icon } from "@/components/icons/Icon";

export default function DashboardPage() {
  const { me } = useAuth();
  const { data, loading, error, refetch, networkStatus } = useQuery(DashboardDocument, { notifyOnNetworkStatusChange: true });
  const s = data?.dashboardStats;
  const refreshing = networkStatus === 4;

  return (
    <>
      <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="kicker mb-1">Home</p>
          <h1 className="text-2xl font-bold tracking-[-0.01em]">Good day, {me?.firstName || "Director"}</h1>
          <p className="mt-1 text-sm text-muted-foreground">What is waiting on you across your boards and committees.</p>
          <dl className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted-foreground">
            <div className="inline-flex items-center gap-1.5">
              <Icon name="person" className="size-3.5" aria-hidden />
              <dt className="sr-only">Role</dt>
              <dd className="font-semibold text-foreground">{me?.title || humanize(me?.role)}</dd>
            </div>
            <div className="inline-flex items-center gap-1.5">
              <Icon name="calendar_month" className="size-3.5" aria-hidden />
              <dt className="sr-only">Today</dt>
              <dd>{fmtDate(new Date().toISOString())}</dd>
            </div>
          </dl>
        </div>
        <Button variant="outline" size="sm" onClick={() => refetch()} disabled={refreshing}>
          <Icon name="refresh" className={cn("size-3.5", refreshing && "animate-spin")} aria-hidden /> Refresh
        </Button>
      </header>
      <ErrorNote error={error} />
      {loading && !data ? (
        <Spinner />
      ) : (
        <>
          <SectionHeading>At a glance</SectionHeading>
          <div className="mb-8 grid grid-cols-2 gap-4 lg:grid-cols-5">
            <Tile icon="calendar_month" color="ink" label="Meetings" value={s?.upcomingMeetings ?? 0} note="upcoming" href="/meetings" />
            <Tile icon="how_to_vote" color="brand" label="Votes" value={s?.pendingVotes ?? 0} note="awaiting your vote" href="/resolutions" alert />
            <Tile icon="description" color="grey" label="Papers" value={s?.unreadPapers ?? 0} note="not yet read" href="/meetings" />
            <Tile icon="checklist" color="warn" label="Actions" value={s?.openActionItems ?? 0} note={s?.overdueActionItems ? `${s.overdueActionItems} overdue` : "open, none overdue"} href="/actions" />
            <Tile icon="assignment_turned_in" color="ok" label="Attestations" value={s?.pendingAttestations ?? 0} note="policies to attest" href="/compliance#policies" />
          </div>

          <SectionHeading>Your work</SectionHeading>
          <div className="grid gap-6 lg:grid-cols-3">
            <SectionCard title="Upcoming meetings" subtitle="Your next five, with your RSVP" className="lg:col-span-2" action={<Button asChild variant="link" size="xs" className="h-auto p-0 font-semibold text-brand"><Link href="/meetings">View all</Link></Button>}>
              {data?.meetings.length ? (
                <ul className="divide-y divide-border">
                  {data.meetings.slice(0, 5).map((m) => (
                    <li key={m.id} className="flex items-center gap-4 py-3">
                      <div className="w-14 shrink-0 rounded-md border text-center">
                        <div className="bg-ink py-0.5 text-[10px] font-bold uppercase text-white">{new Date(m.startsAt).toLocaleString("en-GB", { month: "short" })}</div>
                        <div className="py-1 text-lg font-extrabold">{new Date(m.startsAt).getDate()}</div>
                      </div>
                      <div className="min-w-0 flex-1">
                        <Link href={`/meetings/${m.id}`} className="font-semibold hover:underline">{m.title}</Link>
                        <p className="flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
                          <span>{m.board.name}</span>
                          <span className="flex items-center gap-1"><Icon name="calendar_month" className="h-3 w-3" />{fmtTime(m.startsAt)}</span>
                          {m.location && <span className="flex items-center gap-1"><Icon name="location_on" className="h-3 w-3" />{m.location}</span>}
                        </p>
                      </div>
                      <StatusBadge value={m.myRsvp ?? "PENDING"} label={m.myRsvp ? undefined : "RSVP needed"} />
                    </li>
                  ))}
                </ul>
              ) : (
                <EmptyState>No upcoming meetings.</EmptyState>
              )}
            </SectionCard>

            <div className="space-y-6">
              <SectionCard title="Votes awaiting you" subtitle="Open resolutions you have not voted on">
                {data?.pendingVotes.length ? (
                  <ul className="space-y-3">
                    {data.pendingVotes.map((r) => (
                      <li key={r.id}>
                        <Link href={`/resolutions/${r.id}`} className="block rounded-md border p-3 hover:border-ink">
                          <p className="kicker">{r.reference}</p>
                          <p className="text-sm font-semibold">{r.title}</p>
                          <p className="text-xs text-muted-foreground">{r.boardName}{r.closesAt ? ` · closes ${fmtDateTime(r.closesAt)}` : ""}</p>
                        </Link>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <EmptyState>Nothing to vote on.</EmptyState>
                )}
              </SectionCard>
              <SectionCard title="My action items" action={<Button asChild variant="link" size="xs" className="h-auto p-0 font-semibold text-brand"><Link href="/actions">All</Link></Button>}>
                {data?.myActionItems.length ? (
                  <ul className="space-y-2 text-sm">
                    {data.myActionItems.slice(0, 5).map((a) => (
                      <li key={a.id} className="flex items-start justify-between gap-2">
                        <span>{a.title}<span className="block text-xs text-muted-foreground">Due {fmtDate(a.dueDate)}</span></span>
                        <StatusBadge value={a.status} />
                      </li>
                    ))}
                  </ul>
                ) : (
                  <EmptyState>No open actions.</EmptyState>
                )}
              </SectionCard>
            </div>
          </div>
        </>
      )}
    </>
  );
}
