"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState, type FormEvent } from "react";

import { EmptyState, ErrorNote, Field, PageHeader, SectionCard, Spinner, StatTile, StatusBadge } from "@/components/common";
import { Icon } from "@/components/icons/Icon";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import {
  AttestPolicyDocument,
  ConfirmObligationEvidenceDocument,
  DecideGiftDocument,
  DeclareConflictDocument,
  MarkObligationSubmittedDocument,
  ReviewConflictDocument,
} from "@/features/compliance/data/__generated__/mutations.generated";
import { ComplianceDocument } from "@/features/compliance/data/__generated__/queries.generated";
import { useHashScroll } from "@/hooks/use-hash-scroll";
import { fmtDate, fmtDateShort, humanize } from "@/lib/format";
import { cn } from "@/lib/utils";

export default function CompliancePage() {
  const { data, loading, error, refetch } = useQuery(ComplianceDocument);
  useHashScroll(!!data);
  const [attest] = useMutation(AttestPolicyDocument, { onCompleted: () => refetch() });
  const [declare, declareState] = useMutation(DeclareConflictDocument, { onCompleted: () => { refetch(); setForm(blank); } });
  const [review, reviewState] = useMutation(ReviewConflictDocument, { onCompleted: () => refetch() });
  const [decideGift, giftState] = useMutation(DecideGiftDocument, { onCompleted: () => refetch() });
  const [markSubmitted, submitState] = useMutation(MarkObligationSubmittedDocument, { onCompleted: () => { refetch(); setFiling(null); } });
  const [confirmEvidence, confirmState] = useMutation(ConfirmObligationEvidenceDocument, { onCompleted: () => refetch() });
  const [filing, setFiling] = useState<{ id: string; note: string } | null>(null);
  const toDecide = data?.conflictsToDecide.filter((c) => c.canDecide) ?? [];
  const giftsToDecide = data?.giftRegister.filter((g) => g.canDecide) ?? [];
  const blank = { nature: "FINANCIAL", counterparty: "", description: "", kind: "AD_HOC" };
  const [form, setForm] = useState(blank);
  const s = data?.complianceSummary;

  function submit(e: FormEvent) {
    e.preventDefault();
    declare({ variables: { data: form } });
  }

  return (
    <>
      <PageHeader kicker="Compliance" title="Regulatory calendar, policies & declarations" />
      <ErrorNote error={error} />
      {loading && !data ? <Spinner /> : (
        <>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
            <StatTile label="Filings due in 30 days" value={s?.obligationsDue30Days ?? 0} />
            <StatTile label="Overdue filings" value={s?.obligationsOverdue ?? 0} tone={s?.obligationsOverdue ? "alert" : "default"} />
            <StatTile label="Policies due for review" value={s?.policiesDueForReview ?? 0} />
            <StatTile label="My pending attestations" value={s?.pendingAttestations ?? 0} tone={s?.pendingAttestations ? "alert" : "default"} />
            <StatTile label="My training hours (YTD)" value={Number(s?.myTrainingHoursThisYear ?? 0).toFixed(1)} />
          </div>

          <SectionCard id="obligations" title="Regulatory obligations" className="mt-6">
            {data?.regulatoryObligations.length ? (
              <Table>
                <TableHeader><TableRow><TableHead>Due</TableHead><TableHead>Obligation</TableHead><TableHead>Regulator</TableHead><TableHead>Entity</TableHead><TableHead>Owner</TableHead><TableHead>Status</TableHead><TableHead /></TableRow></TableHeader>
                <TableBody>
                  {data.regulatoryObligations.map((o) => (
                    <TableRow key={o.id}>
                      <TableCell className={cn("whitespace-nowrap", o.daysToDue < 0 ? "font-semibold text-brand" : o.daysToDue <= 14 && "font-semibold")}>
                        {fmtDateShort(o.dueDate)}<span className="block text-xs font-normal text-muted-foreground">{o.daysToDue < 0 ? `${-o.daysToDue} days late` : `in ${o.daysToDue} days`}</span>
                      </TableCell>
                      <TableCell>{o.title}<span className="block text-xs text-muted-foreground">{humanize(o.frequency)}</span></TableCell>
                      <TableCell>{o.regulator}</TableCell>
                      <TableCell>{o.entity.shortName || o.entity.name}</TableCell>
                      <TableCell>{o.owner?.fullName}</TableCell>
                      <TableCell>
                        <StatusBadge value={o.status} />
                        {o.evidenceConfirmedAt && <span className="block text-xs text-muted-foreground">Evidence confirmed</span>}
                      </TableCell>
                      <TableCell className="text-right">
                        {filing?.id === o.id ? (
                          <form className="flex items-center justify-end gap-2" onSubmit={(e) => { e.preventDefault(); markSubmitted({ variables: { id: o.id, evidenceNote: filing.note } }); }}>
                            <Input aria-label="Evidence reference" placeholder="Evidence, e.g. acknowledgement no." required className="h-8 w-56" value={filing.note} onChange={(e) => setFiling({ id: o.id, note: e.target.value })} />
                            <Button type="submit" size="sm" disabled={submitState.loading}>Save</Button>
                            <Button type="button" size="sm" variant="ghost" onClick={() => setFiling(null)}>Cancel</Button>
                          </form>
                        ) : (
                          <div className="flex justify-end gap-2">
                            {o.canSubmit && o.status !== "SUBMITTED" && <Button size="sm" variant="outline" onClick={() => setFiling({ id: o.id, note: o.evidenceNote ?? "" })}>Mark submitted</Button>}
                            {o.canConfirm && <Button size="sm" disabled={confirmState.loading} onClick={() => confirmEvidence({ variables: { id: o.id } })}><Icon name="check" className="h-4 w-4" />Confirm evidence</Button>}
                          </div>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            ) : <EmptyState>No obligations recorded.</EmptyState>}
            <ErrorNote error={submitState.error ?? confirmState.error} />
          </SectionCard>

          {(toDecide.length > 0 || giftsToDecide.length > 0) && (
            <SectionCard id="decisions" title="Awaiting your decision" className="mt-6">
              {toDecide.length > 0 && (
                <>
                  <h3 className="mb-2 text-xs font-bold uppercase text-muted-foreground">Conflict declarations</h3>
                  <ul className="divide-y">
                    {toDecide.map((c) => (
                      <li key={c.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                        <div>
                          <p className="font-semibold">{c.user.fullName} · {humanize(c.nature)}{c.counterparty && ` — ${c.counterparty}`}</p>
                          <p className="text-xs text-muted-foreground">{c.description} · {fmtDateShort(c.createdAt)}</p>
                        </div>
                        <div className="flex items-center gap-2">
                          <StatusBadge value={c.status} />
                          {c.status !== "NOTED" && <Button size="sm" variant="outline" disabled={reviewState.loading} onClick={() => review({ variables: { id: c.id, status: "NOTED" } })}>Note</Button>}
                          {c.status !== "RECUSED" && <Button size="sm" variant="brand" disabled={reviewState.loading} onClick={() => review({ variables: { id: c.id, status: "RECUSED" } })}>Recuse</Button>}
                          {c.status !== "DECLARED" && c.status !== "CLEARED" && <Button size="sm" variant="ghost" disabled={reviewState.loading} onClick={() => review({ variables: { id: c.id, status: "CLEARED" } })}>Clear</Button>}
                        </div>
                      </li>
                    ))}
                  </ul>
                  <ErrorNote error={reviewState.error} />
                </>
              )}
              {giftsToDecide.length > 0 && (
                <>
                  <h3 className="mt-4 mb-2 text-xs font-bold uppercase text-muted-foreground">Gifts and hospitality</h3>
                  <ul className="divide-y">
                    {giftsToDecide.map((g) => (
                      <li key={g.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                        <div>
                          <p className="font-semibold">{g.user.fullName} · {humanize(g.direction)} {g.direction === "GIVEN" ? "to" : "from"} {g.counterparty}</p>
                          <p className="text-xs text-muted-foreground">{g.description} · {g.currency} {Number(g.value).toLocaleString("en-GB")} · {fmtDateShort(g.date)}</p>
                        </div>
                        <div className="flex gap-2">
                          <Button size="sm" disabled={giftState.loading} onClick={() => decideGift({ variables: { id: g.id, accepted: true } })}><Icon name="check" className="h-4 w-4" />Accept</Button>
                          <Button size="sm" variant="outline" disabled={giftState.loading} onClick={() => decideGift({ variables: { id: g.id, accepted: false } })}><Icon name="close" className="h-4 w-4" />Decline</Button>
                        </div>
                      </li>
                    ))}
                  </ul>
                  <ErrorNote error={giftState.error} />
                </>
              )}
            </SectionCard>
          )}

          <div className="mt-6 grid gap-6 lg:grid-cols-2">
            <SectionCard id="policies" title="Policy register & attestations">
              <ul className="divide-y">
                {data?.policies.map((p) => (
                  <li key={p.id} className="flex items-center justify-between gap-3 py-3">
                    <div>
                      <p className="text-sm font-semibold">{p.code && <span className="text-muted-foreground">{p.code} · </span>}{p.title} <span className="text-xs text-muted-foreground">v{p.version}</span></p>
                      <p className="text-xs text-muted-foreground">Next review {fmtDate(p.nextReviewOn)}</p>
                    </div>
                    {p.requiresAttestation && (p.attestedByMe
                      ? <StatusBadge value="APPROVED" label="Attested" />
                      : <Button size="sm" onClick={() => attest({ variables: { policyId: p.id } })}>I have read &amp; will comply</Button>)}
                  </li>
                ))}
              </ul>
            </SectionCard>

            <SectionCard id="conflicts" title="Declare a conflict of interest">
              <form onSubmit={submit} className="space-y-3">
                <div className="grid grid-cols-2 gap-3">
                  <Field label="Nature">
                    <Select value={form.nature} onValueChange={(v) => setForm({ ...form, nature: v })}>
                      <SelectTrigger className="w-full"><SelectValue /></SelectTrigger>
                      <SelectContent>
                        {["FINANCIAL", "DIRECTORSHIP", "RELATED_PARTY", "CLIENT_OR_INTERMEDIARY", "OTHER"].map((n) => <SelectItem key={n} value={n}>{humanize(n)}</SelectItem>)}
                      </SelectContent>
                    </Select>
                  </Field>
                  <Field label="Type">
                    <Select value={form.kind} onValueChange={(v) => setForm({ ...form, kind: v })}>
                      <SelectTrigger className="w-full"><SelectValue /></SelectTrigger>
                      <SelectContent>
                        <SelectItem value="ANNUAL">Annual declaration</SelectItem><SelectItem value="AD_HOC">Ad-hoc</SelectItem>
                      </SelectContent>
                    </Select>
                  </Field>
                </div>
                <Field label="Counterparty (company, broker, reinsurer, person)"><Input value={form.counterparty} onChange={(e) => setForm({ ...form, counterparty: e.target.value })} /></Field>
                <Field label="Description"><Textarea className="h-20" required value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></Field>
                <ErrorNote error={declareState.error} />
                <Button type="submit" variant="brand" disabled={declareState.loading}>Submit declaration</Button>
              </form>
              <h3 className="mt-6 mb-2 text-xs font-bold uppercase text-muted-foreground">My declarations</h3>
              <ul className="space-y-2 text-sm">
                {data?.conflictDeclarations.map((c) => (
                  <li key={c.id} className="flex items-start justify-between gap-2">
                    <span>{humanize(c.nature)}{c.counterparty && ` — ${c.counterparty}`}<span className="block text-xs text-muted-foreground">{fmtDateShort(c.createdAt)}</span></span>
                    <StatusBadge value={c.status} />
                  </li>
                ))}
              </ul>
            </SectionCard>
          </div>
        </>
      )}
    </>
  );
}
