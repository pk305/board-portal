"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState, type FormEvent } from "react";

import { ErrorNote, Field } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { CreateResolutionDocument } from "@/features/resolutions/data/__generated__/mutations.generated";
import { ResolutionFormLinksDocument } from "@/features/resolutions/data/__generated__/queries.generated";
import { fmtDateShort } from "@/lib/format";

const CATEGORIES = [
  ["GENERAL", "General"], ["FINANCIAL", "Financial statements / dividends"], ["REINSURANCE", "Reinsurance placement approval"],
  ["INVESTMENT", "Investment policy / mandate"], ["RISK", "Risk appetite / risk management"], ["APPOINTMENT", "Appointments"],
  ["POLICY", "Policy approval"], ["REGULATORY", "Regulatory submission"],
] as const;
const TYPES = [["ORDINARY", "Ordinary (more than 50%)"], ["SPECIAL", "Special (at least 75%)"], ["UNANIMOUS", "Unanimous"]] as const;
const METHODS = [["ELECTRONIC", "Electronic vote"], ["IN_MEETING", "Voted in a meeting"], ["CIRCULAR", "Circular (written) resolution"]] as const;
const NONE = "__none";

/**
 * Draft a resolution (M06) for a board the user manages. It starts as a draft; opening voting is a
 * separate step and, for the drafter, goes to a second manager for approval (MC9).
 */
export function NewResolutionDialog({ boards, onClose, onCreated }: {
  boards: { id: string; name: string }[];
  onClose: () => void;
  onCreated: (id: string) => void;
}) {
  const [form, setForm] = useState({
    boardId: boards[0]?.id ?? "", reference: "", title: "", body: "", category: "GENERAL", resolutionType: "ORDINARY",
    method: "ELECTRONIC", secretBallot: false, meetingId: NONE, agendaItemId: NONE,
  });
  const [docIds, setDocIds] = useState<string[]>([]);
  const links = useQuery(ResolutionFormLinksDocument, { variables: { boardId: form.boardId }, skip: !form.boardId });
  const [create, state] = useMutation(CreateResolutionDocument, { onCompleted: (d) => onCreated(d.createResolution.id) });
  const meetings = (links.data?.meetings ?? []).filter((m) => m.status !== "CANCELLED");
  const agenda = meetings.find((m) => m.id === form.meetingId)?.agenda ?? [];
  const needsMeeting = form.method === "IN_MEETING";
  const set = (k: keyof typeof form) => (v: string) => setForm({ ...form, [k]: v });

  function submit(e: FormEvent) {
    e.preventDefault();
    const { meetingId, agendaItemId, ...rest } = form;
    void create({
      variables: {
        data: {
          ...rest,
          meetingId: meetingId === NONE ? null : meetingId,
          agendaItemId: agendaItemId === NONE ? null : agendaItemId,
          supportingDocumentIds: docIds,
        },
      },
    }).catch(() => {});
  }

  return (
    <Dialog open onOpenChange={(o) => !o && !state.loading && onClose()}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-2xl">
        <form onSubmit={submit} className="space-y-4">
          <DialogHeader>
            <DialogTitle>New resolution</DialogTitle>
            <DialogDescription>Saved as a draft. Voting opens as a separate step; if you drafted it, a second board manager approves the opening (MC9).</DialogDescription>
          </DialogHeader>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Board">
              <Select value={form.boardId} onValueChange={(v) => { setForm({ ...form, boardId: v, meetingId: NONE, agendaItemId: NONE }); setDocIds([]); }}>
                <SelectTrigger aria-label="Board"><SelectValue /></SelectTrigger>
                <SelectContent>{boards.map((b) => <SelectItem key={b.id} value={b.id}>{b.name}</SelectItem>)}</SelectContent>
              </Select>
            </Field>
            <Field label="Reference"><Input required placeholder="RES/BRD/2026/014" value={form.reference} onChange={(e) => set("reference")(e.target.value)} /></Field>
            <Field label="Title" className="sm:col-span-2"><Input required value={form.title} onChange={(e) => set("title")(e.target.value)} /></Field>
            <Field label="Resolution text" className="sm:col-span-2">
              <Textarea required rows={5} placeholder="RESOLVED THAT…" value={form.body} onChange={(e) => set("body")(e.target.value)} />
            </Field>
            <Field label="Category">
              <Select value={form.category} onValueChange={set("category")}>
                <SelectTrigger aria-label="Category"><SelectValue /></SelectTrigger>
                <SelectContent>{CATEGORIES.map(([c, l]) => <SelectItem key={c} value={c}>{l}</SelectItem>)}</SelectContent>
              </Select>
            </Field>
            <Field label="Type">
              <Select value={form.resolutionType} onValueChange={set("resolutionType")}>
                <SelectTrigger aria-label="Type"><SelectValue /></SelectTrigger>
                <SelectContent>{TYPES.map(([c, l]) => <SelectItem key={c} value={c}>{l}</SelectItem>)}</SelectContent>
              </Select>
            </Field>
            <Field label="Method">
              <Select value={form.method} onValueChange={set("method")}>
                <SelectTrigger aria-label="Method"><SelectValue /></SelectTrigger>
                <SelectContent>{METHODS.map(([c, l]) => <SelectItem key={c} value={c}>{l}</SelectItem>)}</SelectContent>
              </Select>
            </Field>
            <Field label={needsMeeting ? "Meeting (required)" : "Meeting (optional)"}>
              <Select value={form.meetingId} onValueChange={(v) => setForm({ ...form, meetingId: v, agendaItemId: NONE })}>
                <SelectTrigger aria-label="Meeting"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value={NONE}>None</SelectItem>
                  {meetings.map((m) => <SelectItem key={m.id} value={m.id}>{m.title} ({fmtDateShort(m.startsAt)})</SelectItem>)}
                </SelectContent>
              </Select>
            </Field>
            {form.meetingId !== NONE && (
              <Field label="Agenda item (recused members cannot vote)" className="sm:col-span-2">
                <Select value={form.agendaItemId} onValueChange={set("agendaItemId")}>
                  <SelectTrigger aria-label="Agenda item"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value={NONE}>None</SelectItem>
                    {agenda.map((a) => <SelectItem key={a.id} value={a.id}>{[a.number, a.title].filter(Boolean).join(" ")}</SelectItem>)}
                  </SelectContent>
                </Select>
              </Field>
            )}
          </div>
          <label className="flex items-center gap-2 text-sm">
            <Switch checked={form.secretBallot} onCheckedChange={(v) => setForm({ ...form, secretBallot: v })} />
            Secret ballot: counts are shown, individual votes are not (M06-R8)
          </label>
          {(links.data?.documents.length ?? 0) > 0 && (
            <fieldset className="space-y-1">
              <legend className="mb-1 text-xs font-semibold">Supporting papers</legend>
              <div className="max-h-40 space-y-1 overflow-y-auto rounded-md border p-2">
                {links.data!.documents.map((d) => (
                  <label key={d.id} className="flex items-center gap-2 text-sm">
                    <Checkbox checked={docIds.includes(d.id)}
                      onCheckedChange={(v) => setDocIds(v === true ? [...docIds, d.id] : docIds.filter((x) => x !== d.id))} />
                    {d.title}
                  </label>
                ))}
              </div>
            </fieldset>
          )}
          <ErrorNote error={state.error ?? links.error} />
          <DialogFooter>
            <Button type="button" variant="outline" disabled={state.loading} onClick={onClose}>Cancel</Button>
            <Button type="submit" disabled={state.loading || !form.boardId || (needsMeeting && form.meetingId === NONE)}>Save draft</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
