"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState, type FormEvent } from "react";

import { ErrorNote, Field } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { CreateMeetingDocument } from "@/features/meetings/data/__generated__/mutations.generated";
import { MyBoardsDocument } from "@/features/meetings/data/__generated__/queries.generated";

const MEETING_TYPES = ["ORDINARY", "SPECIAL", "COMMITTEE", "AGM", "EGM", "STRATEGY", "IN_CAMERA"];

export function NewMeetingDialog({ onClose, onCreated }: { onClose: () => void; onCreated: (id: string) => void }) {
  const { data } = useQuery(MyBoardsDocument);
  const [create, { loading, error }] = useMutation(CreateMeetingDocument);
  const [form, setForm] = useState({ boardId: "", title: "", date: "", start: "09:00", end: "13:00", location: "", meetingType: "ORDINARY" });
  const set = (k: keyof typeof form) => (e: { target: { value: string } }) => setForm((f) => ({ ...f, [k]: e.target.value }));
  const setValue = (k: keyof typeof form) => (value: string) => setForm((f) => ({ ...f, [k]: value }));

  async function submit(e: FormEvent) {
    e.preventDefault();
    // Local wall-clock time -> ISO 8601 with offset
    const startsAt = new Date(`${form.date}T${form.start}`).toISOString();
    const endsAt = new Date(`${form.date}T${form.end}`).toISOString();
    const res = await create({
      variables: { data: { boardId: form.boardId, title: form.title, startsAt, endsAt, location: form.location, meetingType: form.meetingType } },
    }).catch(() => null);
    if (res?.data) onCreated(res.data.createMeeting.id);
  }

  return (
    <Dialog open onOpenChange={(open) => { if (!open) onClose(); }}>
      <DialogContent aria-describedby={undefined}>
        <form onSubmit={submit} className="space-y-4">
          <DialogHeader>
            <DialogTitle className="text-lg font-extrabold">Schedule a meeting</DialogTitle>
          </DialogHeader>
          <Field label="Board / committee">
            {/* Empty string shows the "Select…" placeholder; `required` blocks submit until a board is chosen. */}
            <Select required name="boardId" value={form.boardId} onValueChange={setValue("boardId")}>
              <SelectTrigger className="w-full"><SelectValue placeholder="Select…" /></SelectTrigger>
              <SelectContent>
                {data?.myBoards.map((b) => <SelectItem key={b.id} value={b.id}>{b.entity.shortName || b.entity.name} — {b.name}</SelectItem>)}
              </SelectContent>
            </Select>
          </Field>
          <Field label="Title"><Input required value={form.title} onChange={set("title")} placeholder="Q1 2027 Board Meeting" /></Field>
          <div className="grid grid-cols-3 gap-3">
            <Field label="Date"><Input type="date" required value={form.date} onChange={set("date")} /></Field>
            <Field label="Start"><Input type="time" required value={form.start} onChange={set("start")} /></Field>
            <Field label="End"><Input type="time" required value={form.end} onChange={set("end")} /></Field>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Type">
              <Select value={form.meetingType} onValueChange={setValue("meetingType")}>
                <SelectTrigger className="w-full"><SelectValue /></SelectTrigger>
                <SelectContent>
                  {MEETING_TYPES.map((t) => <SelectItem key={t} value={t}>{t}</SelectItem>)}
                </SelectContent>
              </Select>
            </Field>
            <Field label="Location"><Input value={form.location} onChange={set("location")} /></Field>
          </div>
          <ErrorNote error={error} />
          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
            <Button type="submit" disabled={loading}>Create &amp; invite members</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
