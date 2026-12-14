"use client";

import { useMutation } from "@apollo/client/react";
import { useState, type FormEvent } from "react";

import { ErrorNote, Field } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { RecordCapitalPositionDocument, RecordKriDocument } from "@/features/risk/data/__generated__/mutations.generated";

const MC13_NOTE = "The figure is shown as a draft on board screens until a second executive (CFO or Chief Risk Officer) confirms it (MC13).";

type Option = { id: string; label: string };

/** MC13 maker: record a KRI reading. Recording the same period again replaces the draft and restarts the check. */
export function RecordKriDialog({ kris, onClose, onDone }: { kris: Option[]; onClose: () => void; onDone: () => void }) {
  const [form, setForm] = useState({ kriId: kris[0]?.id ?? "", periodEnd: "", value: "", commentary: "" });
  const [record, state] = useMutation(RecordKriDocument, { onCompleted: onDone });
  function submit(e: FormEvent) {
    e.preventDefault();
    void record({ variables: form }).catch(() => {});
  }
  return (
    <Dialog open onOpenChange={(o) => !o && !state.loading && onClose()}>
      <DialogContent>
        <form onSubmit={submit} className="space-y-4">
          <DialogHeader>
            <DialogTitle>Record KRI reading</DialogTitle>
            <DialogDescription>{MC13_NOTE}</DialogDescription>
          </DialogHeader>
          <Field label="Indicator">
            <Select value={form.kriId} onValueChange={(v) => setForm({ ...form, kriId: v })}>
              <SelectTrigger aria-label="Indicator"><SelectValue placeholder="Choose an indicator" /></SelectTrigger>
              <SelectContent>{kris.map((k) => <SelectItem key={k.id} value={k.id}>{k.label}</SelectItem>)}</SelectContent>
            </Select>
          </Field>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Period end"><Input required type="date" value={form.periodEnd} onChange={(e) => setForm({ ...form, periodEnd: e.target.value })} /></Field>
            <Field label="Value"><Input required type="number" step="any" value={form.value} onChange={(e) => setForm({ ...form, value: e.target.value })} /></Field>
          </div>
          <Field label="Commentary"><Textarea rows={3} value={form.commentary} onChange={(e) => setForm({ ...form, commentary: e.target.value })} /></Field>
          <ErrorNote error={state.error} />
          <DialogFooter>
            <Button type="button" variant="outline" disabled={state.loading} onClick={onClose}>Cancel</Button>
            <Button type="submit" disabled={state.loading || !form.kriId}>Record as draft</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

/** MC13 maker: record an entity's capital position for a period (measure and minimum per entity, decision D1). */
export function RecordCapitalDialog({ entities, onClose, onDone }: { entities: Option[]; onClose: () => void; onDone: () => void }) {
  const [form, setForm] = useState({
    entityId: entities[0]?.id ?? "", periodEnd: "", availableCapital: "", requiredCapital: "",
    measure: "Minimum capital", minimumRatioPercent: "100", currency: "KES", commentary: "",
  });
  const [record, state] = useMutation(RecordCapitalPositionDocument, { onCompleted: onDone });
  const set = (k: keyof typeof form) => (e: { target: { value: string } }) => setForm({ ...form, [k]: e.target.value });
  function submit(e: FormEvent) {
    e.preventDefault();
    void record({ variables: { data: form } }).catch(() => {});
  }
  return (
    <Dialog open onOpenChange={(o) => !o && !state.loading && onClose()}>
      <DialogContent>
        <form onSubmit={submit} className="space-y-4">
          <DialogHeader>
            <DialogTitle>Record capital position</DialogTitle>
            <DialogDescription>{MC13_NOTE}</DialogDescription>
          </DialogHeader>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Entity">
              <Select value={form.entityId} onValueChange={(v) => setForm({ ...form, entityId: v })}>
                <SelectTrigger aria-label="Entity"><SelectValue placeholder="Choose an entity" /></SelectTrigger>
                <SelectContent>{entities.map((x) => <SelectItem key={x.id} value={x.id}>{x.label}</SelectItem>)}</SelectContent>
              </Select>
            </Field>
            <Field label="Period end"><Input required type="date" value={form.periodEnd} onChange={set("periodEnd")} /></Field>
            <Field label="Measure"><Input required value={form.measure} onChange={set("measure")} /></Field>
            <Field label="Currency"><Input required maxLength={3} value={form.currency} onChange={set("currency")} /></Field>
            <Field label="Available capital"><Input required type="number" min="0" step="any" value={form.availableCapital} onChange={set("availableCapital")} /></Field>
            <Field label="Required capital"><Input required type="number" min="0" step="any" value={form.requiredCapital} onChange={set("requiredCapital")} /></Field>
            <Field label="Minimum ratio (%)"><Input required type="number" min="0" step="any" value={form.minimumRatioPercent} onChange={set("minimumRatioPercent")} /></Field>
          </div>
          <Field label="Commentary"><Textarea rows={2} value={form.commentary} onChange={set("commentary")} /></Field>
          <ErrorNote error={state.error} />
          <DialogFooter>
            <Button type="button" variant="outline" disabled={state.loading} onClick={onClose}>Cancel</Button>
            <Button type="submit" disabled={state.loading || !form.entityId}>Record as draft</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
