"use client";

import { useMutation } from "@apollo/client/react";
import { useState, type FormEvent } from "react";

import { ErrorNote, Field } from "@/components/common";
import { Icon } from "@/components/icons/Icon";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import {
  DeleteAgendaItemDocument, ReorderAgendaDocument, UpsertAgendaItemDocument,
} from "@/features/meetings/data/__generated__/mutations.generated";
import type { MeetingDetailQuery } from "@/features/meetings/data/__generated__/queries.generated";

type Meeting = MeetingDetailQuery["meeting"];
type TopItem = Meeting["agenda"][number];
type ChildItem = TopItem["children"][number];
export type EditableItem = (TopItem | ChildItem) & { parentId?: string | null };

const ITEM_TYPES = [
  { code: "PROCEDURAL", label: "Procedural" },
  { code: "DECISION", label: "For approval or decision" },
  { code: "DISCUSSION", label: "For discussion" },
  { code: "NOTING", label: "For noting" },
  { code: "INFORMATION", label: "For information" },
];
const NO_ONE = "__none";

/** People who may present: current seat holders and anyone invited (executives attend as guests). */
export function presenterOptions(m: Meeting) {
  const people = new Map<string, string>();
  for (const s of m.board.members) people.set(s.user.id, s.user.fullName);
  for (const a of m.attendance) people.set(a.user.id, a.user.fullName);
  return [...people].map(([id, name]) => ({ id, name })).sort((a, b) => a.name.localeCompare(b.name));
}

/**
 * Add or edit an agenda item (W2 step 2). Only offered while the agenda is still a draft:
 * the chair approves it with the pack (MC8), after which the server refuses changes.
 */
export function AgendaItemDialog({ meeting, item, parentId, onClose, onDone }: {
  meeting: Meeting;
  item?: EditableItem;
  parentId?: string | null;
  onClose: () => void;
  onDone: () => void;
}) {
  const siblings = parentId ? meeting.agenda.find((t) => t.id === parentId)?.children ?? [] : meeting.agenda;
  const [form, setForm] = useState({
    number: item?.number ?? "",
    title: item?.title ?? "",
    description: item?.description ?? "",
    itemType: (item?.itemType as string | undefined) ?? "DISCUSSION",
    durationMinutes: item?.durationMinutes ?? 15,
    presenterId: item?.presenter?.id ?? NO_ONE,
    isConfidential: item?.isConfidential ?? false,
  });
  const [save, state] = useMutation(UpsertAgendaItemDocument, { onCompleted: onDone });
  const people = presenterOptions(meeting);

  function submit(e: FormEvent) {
    e.preventDefault();
    void save({
      variables: {
        id: item?.id ?? null,
        data: {
          meetingId: meeting.id,
          parentId: parentId ?? null,
          order: item?.order ?? siblings.length,
          ...form,
          presenterId: form.presenterId === NO_ONE ? null : form.presenterId,
        },
      },
    }).catch(() => {});
  }

  return (
    <Dialog open onOpenChange={(o) => !o && !state.loading && onClose()}>
      <DialogContent>
        <form onSubmit={submit} className="space-y-4">
          <DialogHeader>
            <DialogTitle>{item ? "Edit agenda item" : parentId ? "Add sub-item" : "Add agenda item"}</DialogTitle>
            <DialogDescription>The chair approves the agenda with the board pack; it is fixed once the pack is published.</DialogDescription>
          </DialogHeader>
          <div className="grid gap-3 sm:grid-cols-4">
            <Field label="No."><Input placeholder={parentId ? "4.1" : "4"} value={form.number} onChange={(e) => setForm({ ...form, number: e.target.value })} /></Field>
            <Field label="Title" className="sm:col-span-3"><Input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
            <Field label="Type" className="sm:col-span-2">
              <Select value={form.itemType} onValueChange={(v) => setForm({ ...form, itemType: v })}>
                <SelectTrigger aria-label="Type"><SelectValue /></SelectTrigger>
                <SelectContent>{ITEM_TYPES.map((t) => <SelectItem key={t.code} value={t.code}>{t.label}</SelectItem>)}</SelectContent>
              </Select>
            </Field>
            <Field label="Minutes" className="sm:col-span-2">
              <Input required type="number" min={1} max={600} value={form.durationMinutes}
                onChange={(e) => setForm({ ...form, durationMinutes: e.target.valueAsNumber })} />
            </Field>
            <Field label="Presenter" className="sm:col-span-4">
              <Select value={form.presenterId} onValueChange={(v) => setForm({ ...form, presenterId: v })}>
                <SelectTrigger aria-label="Presenter"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value={NO_ONE}>No presenter</SelectItem>
                  {people.map((p) => <SelectItem key={p.id} value={p.id}>{p.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </Field>
            <Field label="Description" className="sm:col-span-4">
              <Textarea rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
            </Field>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <Switch checked={form.isConfidential} onCheckedChange={(v) => setForm({ ...form, isConfidential: v })} />
            Confidential: shown to voting members only (M03-R6)
          </label>
          <p className="text-xs text-muted-foreground">The presenter can upload papers to this item.</p>
          <ErrorNote error={state.error} />
          <DialogFooter>
            <Button type="button" variant="outline" disabled={state.loading} onClick={onClose}>Cancel</Button>
            <Button type="submit" disabled={state.loading}>{item ? "Save" : "Add"}</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

/** Move up/down, edit and remove controls for one agenda item among its siblings. */
export function AgendaItemControls({ meetingId, item, siblings, onEdit, onAddChild, onChanged }: {
  meetingId: string;
  item: { id: string; title: string };
  siblings: { id: string }[];
  onEdit: () => void;
  onAddChild?: () => void;
  onChanged: () => void;
}) {
  const [reorder, reorderState] = useMutation(ReorderAgendaDocument, { onCompleted: onChanged });
  const [remove, removeState] = useMutation(DeleteAgendaItemDocument, { onCompleted: onChanged });
  const idx = siblings.findIndex((s) => s.id === item.id);
  function move(by: -1 | 1) {
    const ids = siblings.map((s) => s.id);
    [ids[idx], ids[idx + by]] = [ids[idx + by], ids[idx]];
    void reorder({ variables: { meetingId, orderedIds: ids } }).catch(() => {});
  }
  const busy = reorderState.loading || removeState.loading;
  return (
    <div className="flex flex-col items-end gap-1">
      <div className="flex flex-wrap justify-end gap-1">
        <Button size="icon-sm" variant="ghost" aria-label={`Move ${item.title} up`} disabled={busy || idx <= 0} onClick={() => move(-1)}>
          <Icon name="keyboard_arrow_up" className="h-4 w-4" />
        </Button>
        <Button size="icon-sm" variant="ghost" aria-label={`Move ${item.title} down`} disabled={busy || idx >= siblings.length - 1} onClick={() => move(1)}>
          <Icon name="keyboard_arrow_down" className="h-4 w-4" />
        </Button>
        <Button size="sm" variant="ghost" disabled={busy} onClick={onEdit}>Edit</Button>
        {onAddChild && <Button size="sm" variant="ghost" disabled={busy} onClick={onAddChild}>Add sub-item</Button>}
        <AlertDialog>
          <AlertDialogTrigger asChild><Button size="sm" variant="ghost" disabled={busy}>Remove</Button></AlertDialogTrigger>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Remove “{item.title}”?</AlertDialogTitle>
              <AlertDialogDescription>
                Only items with no papers, sub-items, resolutions, actions or conflict declarations can be removed. The removal is recorded in the audit trail.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel>Keep</AlertDialogCancel>
              <AlertDialogAction onClick={() => remove({ variables: { id: item.id } }).catch(() => {})}>Remove</AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </div>
      <ErrorNote error={reorderState.error ?? removeState.error} />
    </div>
  );
}
