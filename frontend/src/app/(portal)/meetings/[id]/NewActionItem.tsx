"use client";

import { useMutation } from "@apollo/client/react";
import { useState, type FormEvent } from "react";

import { ErrorNote, Field, SectionCard } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { CreateActionItemDocument } from "@/features/meetings/data/__generated__/mutations.generated";
import type { MeetingDetailQuery } from "@/features/meetings/data/__generated__/queries.generated";

import { presenterOptions } from "./AgendaEditor";

type Meeting = MeetingDetailQuery["meeting"];
const NONE = "__none";

/** Raise an action from the meeting (M05). Owners are seat holders or people on the attendance list. */
export function NewActionItem({ meeting: m, onDone }: { meeting: Meeting; onDone: () => void }) {
  const blank = { title: "", ownerId: "", dueDate: "", agendaItemId: NONE };
  const [form, setForm] = useState(blank);
  const [create, state] = useMutation(CreateActionItemDocument, { onCompleted: () => { setForm(blank); onDone(); } });
  const owners = presenterOptions(m);
  const items = m.agenda.flatMap((t) => [t, ...t.children]);

  function submit(e: FormEvent) {
    e.preventDefault();
    void create({
      variables: { data: { meetingId: m.id, ...form, agendaItemId: form.agendaItemId === NONE ? null : form.agendaItemId } },
    }).catch(() => {});
  }

  return (
    <SectionCard title="New action" className="mb-4">
      <form onSubmit={submit} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
        <Field label="Action" className="lg:col-span-2"><Input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
        <Field label="Owner">
          <Select value={form.ownerId} onValueChange={(v) => setForm({ ...form, ownerId: v })}>
            <SelectTrigger aria-label="Owner"><SelectValue placeholder="Choose" /></SelectTrigger>
            <SelectContent>{owners.map((o) => <SelectItem key={o.id} value={o.id}>{o.name}</SelectItem>)}</SelectContent>
          </Select>
        </Field>
        <Field label="Due"><Input required type="date" value={form.dueDate} onChange={(e) => setForm({ ...form, dueDate: e.target.value })} /></Field>
        <Field label="Agenda item" className="lg:col-span-2">
          <Select value={form.agendaItemId} onValueChange={(v) => setForm({ ...form, agendaItemId: v })}>
            <SelectTrigger aria-label="Agenda item"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value={NONE}>None</SelectItem>
              {items.map((a) => <SelectItem key={a.id} value={a.id}>{[a.number, a.title].filter(Boolean).join(" ")}</SelectItem>)}
            </SelectContent>
          </Select>
        </Field>
        <div className="flex items-end lg:col-span-6">
          <Button type="submit" disabled={state.loading || !form.ownerId}>Add action</Button>
        </div>
      </form>
      <ErrorNote error={state.error} />
    </SectionCard>
  );
}
