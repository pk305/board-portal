"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState } from "react";

import { ErrorNote, Field, SectionCard, StatusBadge } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { AppointableUsersDocument } from "@/features/boards/data/__generated__/queries.generated";
import { RecordAttendanceDocument } from "@/features/meetings/data/__generated__/mutations.generated";
import type { MeetingDetailQuery } from "@/features/meetings/data/__generated__/queries.generated";
import { humanize } from "@/lib/format";

type Meeting = MeetingDetailQuery["meeting"];

/** M03-R3: voting members present, as a share of all voting members, against the board's quorum. */
function quorumOf(m: Meeting, present: Set<string>) {
  const voters = m.board.members.filter((s) => s.isVoting).map((s) => s.user.id);
  const here = voters.filter((id) => present.has(id)).length;
  const met = voters.length > 0 && (here * 100) / voters.length >= m.board.quorumPercent;
  return { here, total: voters.length, met };
}

/**
 * The secretary records who attended (M03-R5, W2 step 6), at the meeting or afterwards until the
 * minutes are approved. People without a current seat are recorded as guests.
 */
export function AttendanceRecorder({ meeting: m, onDone }: { meeting: Meeting; onDone: () => void }) {
  const [present, setPresent] = useState(() => new Set(m.attendance.filter((a) => a.attended).map((a) => a.user.id)));
  const [guests, setGuests] = useState<{ id: string; fullName: string }[]>([]);
  const [guestId, setGuestId] = useState("");
  const users = useQuery(AppointableUsersDocument);
  const [record, state] = useMutation(RecordAttendanceDocument, { onCompleted: () => { setGuests([]); onDone(); } });

  const listed = new Set([...m.attendance.map((a) => a.user.id), ...guests.map((g) => g.id)]);
  const candidates = (users.data?.users ?? []).filter((u) => !listed.has(u.id));
  const seated = new Set(m.board.members.map((s) => s.user.id));
  const q = quorumOf(m, present);
  const toggle = (id: string, on: boolean) => {
    setPresent((prev) => { const next = new Set(prev); if (on) next.add(id); else next.delete(id); return next; });
  };
  const rows = [
    ...m.attendance.map((a) => ({ id: a.user.id, name: a.user.fullName, title: a.user.title, rsvp: a.rsvp, mode: a.mode, apology: a.apologyNote, guest: a.isGuest })),
    ...guests.map((g) => ({ id: g.id, name: g.fullName, title: "", rsvp: "", mode: "", apology: "", guest: !seated.has(g.id) })),
  ];

  return (
    <SectionCard title={`Quorum ${m.board.quorumPercent}%`}
      subtitle={`${q.here} of ${q.total} voting members ticked present · last saved: quorum ${m.quorumConfirmed ? "confirmed" : "not confirmed"}`}
      action={<StatusBadge value={q.met ? "GREEN" : "RED"} label={q.met ? "Quorum met" : "No quorum"} />}>
      <Table>
        <TableHeader><TableRow><TableHead className="w-24">Present</TableHead><TableHead>Person</TableHead><TableHead>RSVP</TableHead><TableHead>Mode</TableHead><TableHead>Apology</TableHead></TableRow></TableHeader>
        <TableBody>
          {rows.map((r) => (
            <TableRow key={r.id}>
              <TableCell>
                <Checkbox aria-label={`${r.name} present`} checked={present.has(r.id)} onCheckedChange={(v) => toggle(r.id, v === true)} />
              </TableCell>
              <TableCell>
                {r.name}{r.guest && <span className="ml-2 text-xs text-muted-foreground">(guest)</span>}
                {r.title && <span className="block text-xs text-muted-foreground">{r.title}</span>}
              </TableCell>
              <TableCell>{r.rsvp ? <StatusBadge value={r.rsvp} /> : "—"}</TableCell>
              <TableCell>{r.mode ? humanize(r.mode) : "—"}</TableCell>
              <TableCell className="text-xs">{r.apology}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      <div className="mt-4 flex flex-wrap items-end gap-3">
        <Field label="Add someone not invited (recorded as a guest unless they hold a seat)" className="min-w-72">
          <Select value={guestId} onValueChange={setGuestId}>
            <SelectTrigger aria-label="Add attendee"><SelectValue placeholder={users.loading ? "Loading…" : "Choose a person"} /></SelectTrigger>
            <SelectContent>{candidates.map((u) => <SelectItem key={u.id} value={u.id}>{u.fullName} ({u.email})</SelectItem>)}</SelectContent>
          </Select>
        </Field>
        <Button variant="outline" disabled={!guestId} onClick={() => {
          const u = candidates.find((c) => c.id === guestId);
          if (u) { setGuests([...guests, u]); toggle(u.id, true); }
          setGuestId("");
        }}>Add</Button>
        <Button className="ml-auto" disabled={state.loading}
          onClick={() => record({ variables: { meetingId: m.id, presentUserIds: [...present] } }).catch(() => {})}>
          Save attendance
        </Button>
      </div>
      <ErrorNote error={state.error ?? users.error} />
    </SectionCard>
  );
}
