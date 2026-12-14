"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState, type FormEvent } from "react";

import { EmptyState, ErrorNote, Field, SectionCard, StatusBadge } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import {
  CreateObligationDocument, RecordFitAndProperDocument, UpdateFitAndProperDocument,
} from "@/features/compliance/data/__generated__/mutations.generated";
import {
  ComplianceAdminOptionsDocument, FitAndProperDocument, type FitAndProperQuery,
} from "@/features/compliance/data/__generated__/queries.generated";
import { fmtDateShort } from "@/lib/format";

const NONE = "__none";
const FREQUENCIES = [["ONE_OFF", "One-off"], ["MONTHLY", "Monthly"], ["QUARTERLY", "Quarterly"], ["SEMI_ANNUAL", "Half-yearly"], ["ANNUAL", "Annual"]] as const;
const FP_STATUSES = [["PENDING", "Pending"], ["SUBMITTED", "Submitted"], ["APPROVED", "Approved"], ["REJECTED", "Rejected"], ["EXPIRED", "Expired"]] as const;
const FP_TONE: Record<string, string> = { APPROVED: "APPROVED", REJECTED: "DECLINED", EXPIRED: "RED", SUBMITTED: "PENDING", PENDING: "PENDING" };

function Picker({ label, value, onChange, options, none, className }: {
  label: string; value: string; onChange: (v: string) => void; options: { id: string; label: string }[]; none?: string; className?: string;
}) {
  return (
    <Field label={label} className={className}>
      <Select value={value} onValueChange={onChange}>
        <SelectTrigger aria-label={label}><SelectValue placeholder="Choose" /></SelectTrigger>
        <SelectContent>
          {none && <SelectItem value={NONE}>{none}</SelectItem>}
          {options.map((o) => <SelectItem key={o.id} value={o.id}>{o.label}</SelectItem>)}
        </SelectContent>
      </Select>
    </Field>
  );
}

function useAdminOptions() {
  const q = useQuery(ComplianceAdminOptionsDocument);
  return {
    error: q.error,
    entities: (q.data?.entities ?? []).map((e) => ({ id: e.id, label: e.name })),
    users: (q.data?.users ?? []).map((u) => ({ id: u.id, label: `${u.fullName} (${u.email})` })),
    boards: (q.data?.myBoards ?? []).map((b) => ({ id: b.id, label: b.name })),
  };
}

/** Add a filing to the regulatory calendar (M08). Recurring filings create the next one on submission. */
export function NewObligationDialog({ onClose, onDone }: { onClose: () => void; onDone: () => void }) {
  const opts = useAdminOptions();
  const [form, setForm] = useState({
    entityId: "", regulator: "", title: "", dueDate: "", frequency: "QUARTERLY", legalReference: "",
    ownerId: NONE, oversightBoardId: NONE, penaltyNote: "",
  });
  const [create, state] = useMutation(CreateObligationDocument, { onCompleted: onDone });
  const set = (k: keyof typeof form) => (v: string) => setForm({ ...form, [k]: v });
  function submit(e: FormEvent) {
    e.preventDefault();
    void create({
      variables: {
        data: {
          ...form,
          ownerId: form.ownerId === NONE ? null : form.ownerId,
          oversightBoardId: form.oversightBoardId === NONE ? null : form.oversightBoardId,
        },
      },
    }).catch(() => {});
  }
  return (
    <Dialog open onOpenChange={(o) => !o && !state.loading && onClose()}>
      <DialogContent className="sm:max-w-2xl">
        <form onSubmit={submit} className="space-y-4">
          <DialogHeader>
            <DialogTitle>Add regulatory obligation</DialogTitle>
            <DialogDescription>Reminders go to the owner 14, 7 and 1 days before the due date. Recurring filings create the next one when submitted.</DialogDescription>
          </DialogHeader>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Title" className="sm:col-span-2"><Input required value={form.title} onChange={(e) => set("title")(e.target.value)} /></Field>
            <Picker label="Entity" value={form.entityId} onChange={set("entityId")} options={opts.entities} />
            <Field label="Regulator"><Input required placeholder="e.g. IRA Kenya" value={form.regulator} onChange={(e) => set("regulator")(e.target.value)} /></Field>
            <Field label="Due date"><Input required type="date" value={form.dueDate} onChange={(e) => set("dueDate")(e.target.value)} /></Field>
            <Picker label="Frequency" value={form.frequency} onChange={set("frequency")} options={FREQUENCIES.map(([id, label]) => ({ id, label }))} />
            <Picker label="Owner" value={form.ownerId} onChange={set("ownerId")} options={opts.users} none="No owner yet" />
            <Picker label="Overseeing board" value={form.oversightBoardId} onChange={set("oversightBoardId")} options={opts.boards} none="None" />
            <Field label="Legal reference" className="sm:col-span-2"><Input placeholder="e.g. Insurance Act s. 54" value={form.legalReference} onChange={(e) => set("legalReference")(e.target.value)} /></Field>
            <Field label="Penalty for late filing" className="sm:col-span-2"><Input value={form.penaltyNote} onChange={(e) => set("penaltyNote")(e.target.value)} /></Field>
          </div>
          <ErrorNote error={state.error ?? opts.error} />
          <DialogFooter>
            <Button type="button" variant="outline" disabled={state.loading} onClick={onClose}>Cancel</Button>
            <Button type="submit" disabled={state.loading || !form.entityId}>Add obligation</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

type Assessment = FitAndProperQuery["fitAndProper"][number];

function FitAndProperDialog({ existing, onClose, onDone }: { existing?: Assessment; onClose: () => void; onDone: () => void }) {
  const opts = useAdminOptions();
  const [form, setForm] = useState({
    userId: existing?.user.id ?? "", entityId: existing?.entity.id ?? "", regulator: existing?.regulator ?? "IRA",
    status: (existing?.status as string | undefined) ?? "PENDING", submittedOn: existing?.submittedOn ?? "",
    approvedOn: existing?.approvedOn ?? "", nextDueOn: existing?.nextDueOn ?? "", notes: existing?.notes ?? "",
  });
  const [record, recordState] = useMutation(RecordFitAndProperDocument, { onCompleted: onDone });
  const [update, updateState] = useMutation(UpdateFitAndProperDocument, { onCompleted: onDone });
  const busy = recordState.loading || updateState.loading;
  const set = (k: keyof typeof form) => (v: string) => setForm({ ...form, [k]: v });
  function submit(e: FormEvent) {
    e.preventDefault();
    const data = { ...form, submittedOn: form.submittedOn || null, approvedOn: form.approvedOn || null, nextDueOn: form.nextDueOn || null };
    void (existing ? update({ variables: { id: existing.id, data } }) : record({ variables: { data } })).catch(() => {});
  }
  return (
    <Dialog open onOpenChange={(o) => !o && !busy && onClose()}>
      <DialogContent className="sm:max-w-2xl">
        <form onSubmit={submit} className="space-y-4">
          <DialogHeader>
            <DialogTitle>{existing ? "Update fit-and-proper status" : "Record fit-and-proper status"}</DialogTitle>
            <DialogDescription>Regulator approval of a director or key person for an entity. Notes are seen only by administrators and the person.</DialogDescription>
          </DialogHeader>
          <div className="grid gap-3 sm:grid-cols-2">
            <Picker label="Person" value={form.userId} onChange={set("userId")} options={opts.users} />
            <Picker label="Entity" value={form.entityId} onChange={set("entityId")} options={opts.entities} />
            <Field label="Regulator"><Input required value={form.regulator} onChange={(e) => set("regulator")(e.target.value)} /></Field>
            <Picker label="Status" value={form.status} onChange={set("status")} options={FP_STATUSES.map(([id, label]) => ({ id, label }))} />
            <Field label="Submitted on"><Input type="date" value={form.submittedOn} onChange={(e) => set("submittedOn")(e.target.value)} /></Field>
            <Field label={form.status === "APPROVED" ? "Approved on (required)" : "Approved on"}>
              <Input type="date" required={form.status === "APPROVED"} value={form.approvedOn} onChange={(e) => set("approvedOn")(e.target.value)} />
            </Field>
            <Field label="Next due"><Input type="date" value={form.nextDueOn} onChange={(e) => set("nextDueOn")(e.target.value)} /></Field>
            <Field label="Notes" className="sm:col-span-2"><Textarea rows={2} value={form.notes} onChange={(e) => set("notes")(e.target.value)} /></Field>
          </div>
          <ErrorNote error={recordState.error ?? updateState.error ?? opts.error} />
          <DialogFooter>
            <Button type="button" variant="outline" disabled={busy} onClick={onClose}>Cancel</Button>
            <Button type="submit" disabled={busy || !form.userId || !form.entityId}>Save</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

/** M08 fit-and-proper register: everyone for register readers, otherwise the user's own records. */
export function FitAndProperSection({ canEdit }: { canEdit: boolean }) {
  const { data, error, refetch } = useQuery(FitAndProperDocument);
  const [editing, setEditing] = useState<{ existing?: Assessment } | null>(null);
  const rows = data?.fitAndProper ?? [];
  const today = new Date().toISOString().slice(0, 10);
  return (
    <SectionCard id="fit-and-proper" title="Fit and proper" subtitle="Regulator approval of directors and key persons, with the next due date" className="mt-6"
      action={canEdit && <Button size="sm" variant="outline" onClick={() => setEditing({})}>Record status</Button>}>
      <ErrorNote error={error} />
      {rows.length ? (
        <Table>
          <TableHeader><TableRow><TableHead>Person</TableHead><TableHead>Entity</TableHead><TableHead>Regulator</TableHead><TableHead>Status</TableHead><TableHead>Next due</TableHead><TableHead /></TableRow></TableHeader>
          <TableBody>
            {rows.map((r) => (
              <TableRow key={r.id}>
                <TableCell>{r.user.fullName}{r.notes && <span className="block text-xs text-muted-foreground">{r.notes}</span>}</TableCell>
                <TableCell>{r.entity.shortName || r.entity.name}</TableCell>
                <TableCell>{r.regulator}</TableCell>
                <TableCell>
                  <StatusBadge value={FP_TONE[r.status] ?? r.status} label={FP_STATUSES.find(([c]) => c === r.status)?.[1] ?? r.status} />
                  {r.approvedOn && <span className="block text-xs text-muted-foreground">Approved {fmtDateShort(r.approvedOn)}</span>}
                </TableCell>
                <TableCell className={r.nextDueOn && r.nextDueOn < today ? "font-semibold text-brand" : undefined}>
                  {r.nextDueOn ? fmtDateShort(r.nextDueOn) : "—"}
                </TableCell>
                <TableCell className="text-right">{canEdit && <Button size="sm" variant="ghost" onClick={() => setEditing({ existing: r })}>Update</Button>}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : <EmptyState>No fit-and-proper records.</EmptyState>}
      {editing && (
        <FitAndProperDialog existing={editing.existing} onClose={() => setEditing(null)} onDone={() => { setEditing(null); refetch(); }} />
      )}
    </SectionCard>
  );
}
