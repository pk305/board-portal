"use client";

import { useQuery } from "@apollo/client/react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useState } from "react";

import { EmptyState, ErrorNote, PageHeader, Spinner, StatusBadge } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { MeetingsDocument } from "@/features/meetings/data/__generated__/queries.generated";
import { useAuth } from "@/lib/auth/AuthProvider";
import { fmtDateShort, fmtTime, humanize } from "@/lib/format";

import { NewMeetingDialog } from "./NewMeetingDialog";

export default function MeetingsPage({ searchParams }: { searchParams: Promise<{ view?: string }> }) {
  const { hasRole } = useAuth();
  const router = useRouter();
  // The tab lives in the URL (?view=past) so the sidebar can link to it.
  const upcoming = use(searchParams).view !== "past";
  const [creating, setCreating] = useState(false);
  const { data, loading, error, refetch } = useQuery(MeetingsDocument, { variables: { upcoming } });

  return (
    <>
      <PageHeader
        kicker="Meetings"
        title="Board & committee meetings"
        actions={hasRole("SUPER_ADMIN", "COMPANY_SECRETARY", "CHAIR") && (
          <Button variant="brand" onClick={() => setCreating(true)}>New meeting</Button>
        )}
      />
      <Tabs value={upcoming ? "upcoming" : "past"} onValueChange={(v) => router.replace(v === "past" ? "/meetings?view=past" : "/meetings", { scroll: false })}>
        <TabsList className="mb-4 border bg-background">
          <TabsTrigger value="upcoming" className="px-3 font-semibold data-[state=active]:bg-ink data-[state=active]:text-white">Upcoming</TabsTrigger>
          <TabsTrigger value="past" className="px-3 font-semibold data-[state=active]:bg-ink data-[state=active]:text-white">Past</TabsTrigger>
        </TabsList>
        {/* One panel for the current view, so each tab's aria-controls points at a real element (WCAG 4.1.2). */}
        <TabsContent value={upcoming ? "upcoming" : "past"}>
      <ErrorNote error={error} />
      {loading && !data ? <Spinner /> : data?.meetings.length ? (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Date</TableHead><TableHead>Meeting</TableHead><TableHead>Board / committee</TableHead>
              <TableHead>Type</TableHead><TableHead>Status</TableHead><TableHead>My RSVP</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.meetings.map((m) => (
              <TableRow key={m.id}>
                <TableCell className="whitespace-nowrap">{fmtDateShort(m.startsAt)}<span className="block text-xs text-muted-foreground">{fmtTime(m.startsAt)}–{fmtTime(m.endsAt)}</span></TableCell>
                <TableCell><Link href={`/meetings/${m.id}`} className="font-semibold hover:underline">{m.title}</Link>{m.reference && <span className="block text-xs text-muted-foreground">{m.reference}</span>}</TableCell>
                <TableCell>{m.board.name}<span className="block text-xs text-muted-foreground">{m.board.entity.shortName || m.board.entity.name}</span></TableCell>
                <TableCell>{humanize(m.meetingType)}</TableCell>
                <TableCell><StatusBadge value={m.status} /></TableCell>
                <TableCell><StatusBadge value={m.myRsvp ?? "PENDING"} /></TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : <EmptyState>No meetings found.</EmptyState>}
        </TabsContent>
      </Tabs>
      {creating && <NewMeetingDialog onClose={() => setCreating(false)} onCreated={() => { setCreating(false); refetch(); }} />}
    </>
  );
}
