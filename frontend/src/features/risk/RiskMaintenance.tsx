"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState, type FormEvent, type ReactNode } from "react";

import { ErrorNote, Field } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { UpsertKriDocument, UpsertPlacementDocument, UpsertRiskDocument } from "@/features/risk/data/__generated__/mutations.generated";
import { RiskOwnerOptionsDocument, type RiskOverviewQuery } from "@/features/risk/data/__generated__/queries.generated";

type RiskRow = RiskOverviewQuery["risks"][number];
type KriRow = RiskRow["kris"][number];
type PlacementRow = RiskOverviewQuery["reinsurancePlacements"][number];
type Option = { id: string; label: string };
type Choices = readonly (readonly [string, string])[];

// Mirrors the server choices (apps/risk/models.py).
const CATEGORIES = [
  ["STRATEGIC", "Strategic"], ["OPERATIONAL", "Operational"], ["PROFESSIONAL_LIABILITY", "Professional liability (errors & omissions)"],
  ["COUNTERPARTY", "Insurer / reinsurer counterparty security"], ["CLIENT_MONEY", "Client money and premium handling"],
  ["MARKET", "Market / investment"], ["CREDIT", "Credit"], ["LIQUIDITY", "Liquidity"], ["CYBER", "Cyber & information security"],
  ["COMPLIANCE", "Regulatory & compliance"], ["AML_CFT", "AML / CFT / fraud"], ["REPUTATIONAL", "Reputational"], ["CLIMATE_ESG", "Climate & ESG"],
] as const;
const TREATMENTS = [["AVOID", "Avoid"], ["REDUCE", "Reduce"], ["TRANSFER", "Transfer (incl. insurance)"], ["ACCEPT", "Accept"]] as const;
const APPETITES = [["AVERSE", "Averse"], ["MINIMAL", "Minimal"], ["CAUTIOUS", "Cautious"], ["OPEN", "Open"]] as const;
const RISK_STATUSES = [["OPEN", "Open"], ["MONITORING", "Monitoring"], ["CLOSED", "Closed"]] as const;
const SCORES = [["1", "1"], ["2", "2"], ["3", "3"], ["4", "4"], ["5", "5"]] as const;
const DIRECTIONS = [["HIGHER_IS_WORSE", "Higher is worse"], ["LOWER_IS_WORSE", "Lower is worse"]] as const;
const PLACEMENT_TYPES = [
  ["QUOTA_SHARE", "Quota share treaty"], ["SURPLUS", "Surplus treaty"], ["XOL_PER_RISK", "Excess of loss – per risk"],
  ["CAT_XOL", "Catastrophe excess of loss"], ["STOP_LOSS", "Stop loss / aggregate"], ["FACULTATIVE", "Facultative"],
] as const;
// BOARD_APPROVED is set only by the company secretary against a passed resolution (MC14).
const PLACEMENT_STATUSES = [["PROPOSED", "Proposed"], ["BOUND", "Bound"], ["EXPIRED", "Expired"]] as const;

function ChoiceField({ label, value, onChange, choices, className }: {
  label: string; value: string; onChange: (v: string) => void; choices: Choices | Option[]; className?: string;
}) {
  const items = choices.map((c) => (Array.isArray(c) ? { id: c[0], label: c[1] } : (c as Option)));
  return (
    <Field label={label} className={className}>
      <Select value={value} onValueChange={onChange}>
        <SelectTrigger aria-label={label}><SelectValue placeholder="Choose" /></SelectTrigger>
        <SelectContent>{items.map((o) => <SelectItem key={o.id} value={o.id}>{o.label}</SelectItem>)}</SelectContent>
      </Select>
    </Field>
  );
}

function FormDialog({ title, description, error, busy, submitLabel, disabled, onClose, onSubmit, children, wide }: {
  title: string; description: ReactNode; error?: { message: string } | null; busy: boolean; submitLabel: string;
  disabled?: boolean; onClose: () => void; onSubmit: () => void; children: ReactNode; wide?: boolean;
}) {
  function submit(e: FormEvent) {
    e.preventDefault();
    onSubmit();
  }
  return (
    <Dialog open onOpenChange={(o) => !o && !busy && onClose()}>
      <DialogContent className={wide ? "max-h-[90vh] overflow-y-auto sm:max-w-2xl" : undefined}>
        <form onSubmit={submit} className="space-y-4">
          <DialogHeader>
            <DialogTitle>{title}</DialogTitle>
            <DialogDescription>{description}</DialogDescription>
          </DialogHeader>
          {children}
          <ErrorNote error={error} />
          <DialogFooter>
            <Button type="button" variant="outline" disabled={busy} onClick={onClose}>Cancel</Button>
            <Button type="submit" disabled={busy || disabled}>{submitLabel}</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

const score = (n: number) => (n >= 15 ? "Critical" : n >= 10 ? "High" : n >= 5 ? "Medium" : "Low");

/** Create or edit a risk in the register (M07). Scores are 1 to 5; the score is likelihood × impact (M07-R1, R2). */
export function RiskDialog({ risk, entities, defaultEntityId, onClose, onDone }: {
  risk?: RiskRow; entities: Option[]; defaultEntityId?: string | null; onClose: () => void; onDone: () => void;
}) {
  const owners = useQuery(RiskOwnerOptionsDocument);
  const ownerOptions = (owners.data?.riskOwnerOptions ?? []).map((u) => ({ id: u.id, label: `${u.fullName} (${u.email})` }));
  if (risk?.owner && !ownerOptions.some((o) => o.id === risk.owner?.id)) ownerOptions.unshift({ id: risk.owner.id, label: risk.owner.fullName });
  const [form, setForm] = useState({
    entityId: risk?.entity.id ?? defaultEntityId ?? entities[0]?.id ?? "",
    code: risk?.code ?? "", title: risk?.title ?? "", description: risk?.description ?? "",
    category: risk?.category ?? "OPERATIONAL", ownerId: risk?.owner?.id ?? "",
    inherentLikelihood: String(risk?.inherentLikelihood ?? 3), inherentImpact: String(risk?.inherentImpact ?? 3),
    residualLikelihood: String(risk?.residualLikelihood ?? 2), residualImpact: String(risk?.residualImpact ?? 2),
    appetite: risk?.appetite ?? "CAUTIOUS", treatment: risk?.treatment ?? "REDUCE", controls: risk?.controls ?? "",
    nextReviewOn: risk?.nextReviewOn ?? "", status: risk?.status ?? "OPEN",
  });
  const set = (k: keyof typeof form) => (v: string) => setForm({ ...form, [k]: v });
  const [save, state] = useMutation(UpsertRiskDocument, { onCompleted: onDone });
  const inherent = Number(form.inherentLikelihood) * Number(form.inherentImpact);
  const residual = Number(form.residualLikelihood) * Number(form.residualImpact);

  function submit() {
    const n = (k: keyof typeof form) => Number(form[k]);
    void save({
      variables: {
        id: risk?.id ?? null,
        data: {
          entityId: form.entityId, code: form.code, title: form.title, description: form.description, category: form.category,
          ownerId: form.ownerId || null, inherentLikelihood: n("inherentLikelihood"), inherentImpact: n("inherentImpact"),
          residualLikelihood: n("residualLikelihood"), residualImpact: n("residualImpact"), appetite: form.appetite,
          treatment: form.treatment, controls: form.controls, nextReviewOn: form.nextReviewOn || null, status: form.status,
        },
      },
    }).catch(() => {});
  }

  return (
    <FormDialog wide title={risk ? `Edit risk ${risk.code}` : "New risk"} busy={state.loading} error={state.error ?? owners.error}
      submitLabel={risk ? "Save changes" : "Add risk"} disabled={!form.entityId || !form.ownerId} onClose={onClose} onSubmit={submit}
      description="Risk codes are unique within an entity. Saving records today as the review date.">
      <div className="grid gap-3 sm:grid-cols-2">
        <ChoiceField label="Entity" value={form.entityId} onChange={set("entityId")} choices={entities} />
        <Field label="Code"><Input required maxLength={20} placeholder="R-CYB-01" value={form.code} onChange={(e) => set("code")(e.target.value)} /></Field>
        <Field label="Title" className="sm:col-span-2"><Input required maxLength={255} value={form.title} onChange={(e) => set("title")(e.target.value)} /></Field>
        <Field label="Description" className="sm:col-span-2"><Textarea rows={2} value={form.description} onChange={(e) => set("description")(e.target.value)} /></Field>
        <ChoiceField label="Category" value={form.category} onChange={set("category")} choices={CATEGORIES} />
        <ChoiceField label="Owner" value={form.ownerId} onChange={set("ownerId")} choices={ownerOptions} />
      </div>
      <div className="grid gap-3 sm:grid-cols-4">
        <ChoiceField label="Inherent likelihood" value={form.inherentLikelihood} onChange={set("inherentLikelihood")} choices={SCORES} />
        <ChoiceField label="Inherent impact" value={form.inherentImpact} onChange={set("inherentImpact")} choices={SCORES} />
        <ChoiceField label="Residual likelihood" value={form.residualLikelihood} onChange={set("residualLikelihood")} choices={SCORES} />
        <ChoiceField label="Residual impact" value={form.residualImpact} onChange={set("residualImpact")} choices={SCORES} />
      </div>
      <p className="text-xs text-muted-foreground">Inherent score {inherent} · residual score {residual} ({score(residual)})</p>
      <div className="grid gap-3 sm:grid-cols-2">
        <ChoiceField label="Appetite" value={form.appetite} onChange={set("appetite")} choices={APPETITES} />
        <ChoiceField label="Treatment" value={form.treatment} onChange={set("treatment")} choices={TREATMENTS} />
        <Field label="Controls" className="sm:col-span-2"><Textarea rows={2} value={form.controls} onChange={(e) => set("controls")(e.target.value)} /></Field>
        <Field label="Next review"><Input type="date" value={form.nextReviewOn} onChange={(e) => set("nextReviewOn")(e.target.value)} /></Field>
        <ChoiceField label="Status" value={form.status} onChange={set("status")} choices={RISK_STATUSES} />
      </div>
    </FormDialog>
  );
}

/** Define or edit a key risk indicator on a risk. A reading is amber or red when it crosses the threshold in the indicator's direction (M07-R3). */
export function KriDialog({ risk, kri, onClose, onDone }: { risk: { id: string; code: string; title: string }; kri?: KriRow; onClose: () => void; onDone: () => void }) {
  const [form, setForm] = useState({
    name: kri?.name ?? "", unit: kri?.unit ?? "%", direction: kri?.direction ?? "HIGHER_IS_WORSE",
    amberThreshold: kri?.amberThreshold ?? "", redThreshold: kri?.redThreshold ?? "",
  });
  const set = (k: keyof typeof form) => (v: string) => setForm({ ...form, [k]: v });
  const [save, state] = useMutation(UpsertKriDocument, { onCompleted: onDone });
  const higher = form.direction === "HIGHER_IS_WORSE";
  return (
    <FormDialog title={kri ? `Edit indicator: ${kri.name}` : `New indicator for ${risk.code}`} busy={state.loading} error={state.error}
      submitLabel={kri ? "Save changes" : "Add indicator"} onClose={onClose}
      onSubmit={() => void save({ variables: { id: kri?.id ?? null, riskId: kri ? null : risk.id, data: form } }).catch(() => {})}
      description={<>{risk.code} · {risk.title}.{kri && " New thresholds apply to readings recorded from now on; past readings keep the rating they were given."}</>}>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Name" className="sm:col-span-2"><Input required maxLength={200} placeholder="Client money reconciliation breaks" value={form.name} onChange={(e) => set("name")(e.target.value)} /></Field>
        <Field label="Unit"><Input maxLength={20} placeholder="%, days, count" value={form.unit} onChange={(e) => set("unit")(e.target.value)} /></Field>
        <ChoiceField label="Direction" value={form.direction} onChange={set("direction")} choices={DIRECTIONS} />
        <Field label="Amber threshold"><Input required type="number" step="any" value={form.amberThreshold} onChange={(e) => set("amberThreshold")(e.target.value)} /></Field>
        <Field label="Red threshold"><Input required type="number" step="any" value={form.redThreshold} onChange={(e) => set("redThreshold")(e.target.value)} /></Field>
      </div>
      <p className="text-xs text-muted-foreground">
        {higher ? "Amber at or above the amber threshold, red at or above the red threshold." : "Amber at or below the amber threshold, red at or below the red threshold."}
      </p>
    </FormDialog>
  );
}

/** Create or edit a reinsurance placement arranged for a client (M07). Changing the terms of an approved placement restarts its board approval (MC14, MC-R5). */
export function PlacementDialog({ placement, entities, defaultEntityId, onClose, onDone }: {
  placement?: PlacementRow; entities: Option[]; defaultEntityId?: string | null; onClose: () => void; onDone: () => void;
}) {
  const [form, setForm] = useState({
    entityId: placement?.entity.id ?? defaultEntityId ?? entities[0]?.id ?? "", client: placement?.client ?? "", name: placement?.name ?? "",
    placementType: placement?.placementType ?? "QUOTA_SHARE", lineOfBusiness: placement?.lineOfBusiness ?? "",
    inceptionDate: placement?.inceptionDate ?? "", expiryDate: placement?.expiryDate ?? "", currency: placement?.currency ?? "KES",
    retention: placement?.retention ?? "", limit: placement?.limit ?? "", premium: placement?.premium ?? "",
    leadReinsurer: placement?.leadReinsurer ?? "", leadSecurityRating: placement?.leadSecurityRating ?? "",
    placedPercent: placement?.placedPercent ?? "100", status: placement?.status ?? "PROPOSED",
  });
  const set = (k: keyof typeof form) => (v: string) => setForm({ ...form, [k]: v });
  const [save, state] = useMutation(UpsertPlacementDocument, { onCompleted: onDone });
  const approved = placement?.status === "BOARD_APPROVED";
  const statuses: Choices = approved ? [["BOARD_APPROVED", "Board approved"], ...PLACEMENT_STATUSES] : PLACEMENT_STATUSES;

  function submit() {
    const opt = (v: string) => (v.trim() === "" ? null : v);
    void save({
      variables: {
        id: placement?.id ?? null,
        data: { ...form, retention: opt(form.retention), limit: opt(form.limit), premium: opt(form.premium) },
      },
    }).catch(() => {});
  }

  return (
    <FormDialog wide title={placement ? `Edit ${placement.name}` : "New placement"} busy={state.loading} error={state.error}
      submitLabel={placement ? "Save changes" : "Add placement"} disabled={!form.entityId} onClose={onClose} onSubmit={submit}
      description={placement?.boardApprovalStatus && placement.boardApprovalStatus !== "NONE"
        ? "Changing the terms restarts board approval: the company secretary must record it again (MC14)."
        : "Board approval, where needed, is proposed against a passed resolution after saving (MC14)."}>
      <div className="grid gap-3 sm:grid-cols-2">
        <ChoiceField label="Arranged by" value={form.entityId} onChange={set("entityId")} choices={entities} />
        <Field label="Client"><Input required maxLength={200} value={form.client} onChange={(e) => set("client")(e.target.value)} /></Field>
        <Field label="Placement name" className="sm:col-span-2"><Input required maxLength={200} value={form.name} onChange={(e) => set("name")(e.target.value)} /></Field>
        <ChoiceField label="Type" value={form.placementType} onChange={set("placementType")} choices={PLACEMENT_TYPES} />
        <Field label="Line of business"><Input required maxLength={120} placeholder="Fire & engineering" value={form.lineOfBusiness} onChange={(e) => set("lineOfBusiness")(e.target.value)} /></Field>
        <Field label="Inception"><Input required type="date" value={form.inceptionDate} onChange={(e) => set("inceptionDate")(e.target.value)} /></Field>
        <Field label="Expiry"><Input required type="date" min={form.inceptionDate || undefined} value={form.expiryDate} onChange={(e) => set("expiryDate")(e.target.value)} /></Field>
      </div>
      <div className="grid gap-3 sm:grid-cols-4">
        <Field label="Currency"><Input required maxLength={3} value={form.currency} onChange={(e) => set("currency")(e.target.value)} /></Field>
        <Field label="Retention"><Input type="number" min="0" step="any" value={form.retention} onChange={(e) => set("retention")(e.target.value)} /></Field>
        <Field label="Limit"><Input type="number" min="0" step="any" value={form.limit} onChange={(e) => set("limit")(e.target.value)} /></Field>
        <Field label="Premium"><Input type="number" min="0" step="any" value={form.premium} onChange={(e) => set("premium")(e.target.value)} /></Field>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Lead reinsurer"><Input maxLength={200} value={form.leadReinsurer} onChange={(e) => set("leadReinsurer")(e.target.value)} /></Field>
        <Field label="Lead security rating"><Input maxLength={20} placeholder="AM Best A-" value={form.leadSecurityRating} onChange={(e) => set("leadSecurityRating")(e.target.value)} /></Field>
        <Field label="Share placed (%)"><Input required type="number" min="0.01" max="100" step="any" value={form.placedPercent} onChange={(e) => set("placedPercent")(e.target.value)} /></Field>
        <ChoiceField label="Status" value={form.status} onChange={set("status")} choices={statuses} />
      </div>
    </FormDialog>
  );
}
