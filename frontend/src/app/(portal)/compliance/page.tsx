"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState, type FormEvent, type ReactNode } from "react";

import { EmptyState, ErrorNote, Field, PageHeader, SectionCard, Spinner, StatTile, StatusBadge } from "@/components/common";
import { Icon } from "@/components/icons/Icon";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import {
  ApprovePolicyDocument,
  AttestPolicyDocument,
  ConfirmObligationEvidenceDocument,
  DecideGiftDocument,
  DeclareConflictDocument,
  MarkObligationSubmittedDocument,
  ProposePolicyApprovalDocument,
  RecordGiftDocument,
  RecordTrainingDocument,
  RejectPolicyApprovalDocument,
  RejectTrainingDocument,
  ReviewConflictDocument,
  UpdateTrainingDocument,
  VerifyTrainingDocument,
} from "@/features/compliance/data/__generated__/mutations.generated";
import { ComplianceDocument, EvidenceDocumentsDocument } from "@/features/compliance/data/__generated__/queries.generated";
import { FitAndProperSection, NewObligationDialog } from "@/features/compliance/ComplianceAdmin";
import { useAuth } from "@/lib/auth/AuthProvider";
import { ApprovalNote, CheckButtons, CheckDialog, type CheckMode } from "@/features/risk/MakerChecker";
import { useHashScroll } from "@/hooks/use-hash-scroll";
import { fmtDate, fmtDateShort, fmtDateTime, humanize } from "@/lib/format";
import { cn } from "@/lib/utils";

const NO_DOC = "__none";

export default function CompliancePage() {
  const { data, loading, error, refetch } = useQuery(ComplianceDocument);
  useHashScroll(!!data);
  const [attest] = useMutation(AttestPolicyDocument, { onCompleted: () => refetch() });
  const [declare, declareState] = useMutation(DeclareConflictDocument, { onCompleted: () => { refetch(); setForm(blank); } });
  const [review, reviewState] = useMutation(ReviewConflictDocument, { onCompleted: () => refetch() });
  const [decideGift, giftState] = useMutation(DecideGiftDocument, { onCompleted: () => refetch() });
  const [markSubmitted, submitState] = useMutation(MarkObligationSubmittedDocument, { onCompleted: () => { refetch(); setFiling(null); } });
  const [confirmEvidence, confirmState] = useMutation(ConfirmObligationEvidenceDocument, { onCompleted: () => refetch() });
  const [filing, setFiling] = useState<{ id: string; note: string; docId: string } | null>(null);
  // Evidence picker (M08, W7 step 4): any paper the filer can see, fetched when a filing is being marked.
  const evidence = useQuery(EvidenceDocumentsDocument, { skip: !filing });
  const { hasRole } = useAuth();
  const isAdmin = hasRole("SUPER_ADMIN", "COMPANY_SECRETARY");
  const [addingObligation, setAddingObligation] = useState(false);
  const toDecide = data?.conflictsToDecide.filter((c) => c.canDecide) ?? [];
  const giftsToDecide = data?.giftsToDecide.filter((g) => g.canDecide) ?? [];
  const filingsToConfirm = data?.filingsToConfirm.filter((o) => o.canConfirm) ?? [];
  const blank = { nature: "FINANCIAL", counterparty: "", description: "", kind: "AD_HOC" };
  const [form, setForm] = useState(blank);
  const s = data?.complianceSummary;

  // MC12 (training) and MC14 (policy approval) checks share one dialog.
  type Check = { kind: "training" | "policy"; mode: CheckMode; id: string; title: string; description: ReactNode };
  const [check, setCheck] = useState<Check | null>(null);
  const checkDone = () => { setCheck(null); refetch(); };
  const [verifyTraining, verifyState] = useMutation(VerifyTrainingDocument, { onCompleted: checkDone });
  const [rejectTraining, rejectTrainingState] = useMutation(RejectTrainingDocument, { onCompleted: checkDone });
  const [proposePolicy, proposeState] = useMutation(ProposePolicyApprovalDocument, { onCompleted: checkDone });
  const [approvePolicy, approveState] = useMutation(ApprovePolicyDocument, { onCompleted: checkDone });
  const [rejectPolicy, rejectPolicyState] = useMutation(RejectPolicyApprovalDocument, { onCompleted: checkDone });
  const checkStates = [verifyState, rejectTrainingState, proposeState, approveState, rejectPolicyState];
  const openCheck = (c: Check) => { checkStates.forEach((x) => x.reset()); setCheck(c); };
  function submitCheck(text: string) {
    if (!check) return;
    const { kind, mode, id } = check;
    if (kind === "training") void (mode === "confirm" ? verifyTraining({ variables: { id } }) : rejectTraining({ variables: { id, reason: text } }));
    else if (mode === "propose") void proposePolicy({ variables: { id, resolutionReference: text } });
    else void (mode === "confirm" ? approvePolicy({ variables: { id } }) : rejectPolicy({ variables: { id, reason: text } }));
  }
  const trainingToVerify = data?.trainingToVerify ?? [];
  const policiesToApprove = data?.policies.filter((p) => p.canApprove || p.canRejectApproval) ?? [];

  // MC12 maker: the director records and corrects their own training.
  const blankTraining = { id: "", title: "", provider: "", topic: "", hours: "", completedOn: "" };
  const [training, setTraining] = useState(blankTraining);
  const trainingDone = () => { setTraining(blankTraining); refetch(); };
  const [recordTraining, recordTrainingState] = useMutation(RecordTrainingDocument, { onCompleted: trainingDone });
  const [updateTraining, updateTrainingState] = useMutation(UpdateTrainingDocument, { onCompleted: trainingDone });
  // MC11 maker: the recipient (or giver) records the entry; the company secretary decides it.
  const blankGift = { direction: "RECEIVED", counterparty: "", description: "", value: "", currency: "KES", date: "" };
  const [gift, setGift] = useState(blankGift);
  const [recordGift, recordGiftState] = useMutation(RecordGiftDocument, { onCompleted: () => { setGift(blankGift); refetch(); } });
  function saveGift(e: FormEvent) {
    e.preventDefault();
    void recordGift({ variables: { data: gift } }).catch(() => {});
  }

  function saveTraining(e: FormEvent) {
    e.preventDefault();
    const { id, ...fields } = training;
    if (id) void updateTraining({ variables: { id, data: fields } });
    else void recordTraining({ variables: { data: fields } });
  }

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

          <SectionCard id="obligations" title="Regulatory obligations" className="mt-6"
            action={isAdmin && <Button size="sm" variant="outline" onClick={() => setAddingObligation(true)}>Add obligation</Button>}>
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
                          <form className="flex flex-wrap items-center justify-end gap-2" onSubmit={(e) => {
                            e.preventDefault();
                            markSubmitted({ variables: { id: o.id, evidenceNote: filing.note, evidenceDocumentId: filing.docId === NO_DOC ? null : filing.docId } });
                          }}>
                            <Input aria-label="Evidence reference" placeholder="Evidence, e.g. acknowledgement no." required className="h-8 w-56" value={filing.note} onChange={(e) => setFiling({ ...filing, note: e.target.value })} />
                            <Select value={filing.docId} onValueChange={(v) => setFiling({ ...filing, docId: v })}>
                              <SelectTrigger className="h-8 w-56" aria-label="Evidence document"><SelectValue /></SelectTrigger>
                              <SelectContent>
                                <SelectItem value={NO_DOC}>{evidence.loading ? "Loading papers…" : "No document attached"}</SelectItem>
                                {evidence.data?.documents.map((d) => <SelectItem key={d.id} value={d.id}>{d.title}</SelectItem>)}
                              </SelectContent>
                            </Select>
                            <Button type="submit" size="sm" disabled={submitState.loading}>Save</Button>
                            <Button type="button" size="sm" variant="ghost" onClick={() => setFiling(null)}>Cancel</Button>
                          </form>
                        ) : (
                          <div className="flex justify-end gap-2">
                            {o.canSubmit && o.status !== "SUBMITTED" && <Button size="sm" variant="outline" onClick={() => setFiling({ id: o.id, note: o.evidenceNote ?? "", docId: NO_DOC })}>Mark submitted</Button>}
                            {o.canConfirm && <Button size="sm" disabled={confirmState.loading} onClick={() => confirmEvidence({ variables: { id: o.id } })}><Icon name="check" className="h-4 w-4" />Confirm evidence</Button>}
                          </div>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            ) : <EmptyState>No obligations recorded.</EmptyState>}
            <ErrorNote error={submitState.error ?? confirmState.error ?? evidence.error} />
          </SectionCard>
          {addingObligation && <NewObligationDialog onClose={() => setAddingObligation(false)} onDone={() => { setAddingObligation(false); refetch(); }} />}

          {(toDecide.length > 0 || giftsToDecide.length > 0 || filingsToConfirm.length > 0 || trainingToVerify.length > 0 || policiesToApprove.length > 0) && (
            <SectionCard id="decisions" title="Awaiting your decision" subtitle="You never decide your own declarations, gifts or filings" className="mt-6">
              {toDecide.length > 0 && (
                <>
                  <h3 className="mb-2 text-xs font-bold uppercase text-muted-foreground">Conflict declarations</h3>
                  <p className="mb-2 text-xs text-muted-foreground">Decided by the chair or secretary of the board; when the chair declares, by the vice chair or the Group Company Secretary.</p>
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
              {filingsToConfirm.length > 0 && (
                <>
                  <h3 className="mt-4 mb-2 text-xs font-bold uppercase text-muted-foreground">Filing evidence to confirm</h3>
                  <ul className="divide-y">
                    {filingsToConfirm.map((o) => (
                      <li key={o.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                        <div>
                          <p className="font-semibold">{o.regulator} · {o.title} <span className="font-normal text-muted-foreground">({o.entity.shortName || o.entity.name})</span></p>
                          <p className="text-xs text-muted-foreground">
                            Evidence: {o.evidenceNote || (o.evidenceDocumentId ? "attached document" : "—")} · submitted {fmtDateShort(o.submittedOn)}
                            {o.submittedBy && ` by ${o.submittedBy.fullName}`} · due {fmtDateShort(o.dueDate)}
                          </p>
                        </div>
                        <Button size="sm" disabled={confirmState.loading} onClick={() => confirmEvidence({ variables: { id: o.id } })}><Icon name="check" className="h-4 w-4" />Confirm evidence</Button>
                      </li>
                    ))}
                  </ul>
                  <ErrorNote error={confirmState.error} />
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
              {trainingToVerify.length > 0 && (
                <>
                  <h3 className="mt-4 mb-2 text-xs font-bold uppercase text-muted-foreground">Training to verify</h3>
                  <ul className="divide-y">
                    {trainingToVerify.map((t) => (
                      <li key={t.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                        <div>
                          <p className="font-semibold">{t.user.fullName} · {t.title}</p>
                          <p className="text-xs text-muted-foreground">{t.provider && `${t.provider} · `}{Number(t.hours).toFixed(1)} hours · completed {fmtDateShort(t.completedOn)} · submitted {fmtDateTime(t.submittedAt)}</p>
                        </div>
                        <CheckButtons canConfirm={t.canVerify} canReject={t.canReject} confirmLabel="Verify"
                          onConfirm={() => openCheck({ kind: "training", mode: "confirm", id: t.id, title: "Verify training record", description: `${t.user.fullName}: ${t.title}, ${Number(t.hours).toFixed(1)} hours, completed ${fmtDateShort(t.completedOn)}.` })}
                          onReject={() => openCheck({ kind: "training", mode: "reject", id: t.id, title: "Return training record", description: `${t.user.fullName}: ${t.title}. The director can correct and resubmit it.` })} />
                      </li>
                    ))}
                  </ul>
                </>
              )}
              {policiesToApprove.length > 0 && (
                <>
                  <h3 className="mt-4 mb-2 text-xs font-bold uppercase text-muted-foreground">Policies awaiting board approval</h3>
                  <ul className="divide-y">
                    {policiesToApprove.map((p) => (
                      <li key={p.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                        <div>
                          <p className="font-semibold">{p.code && `${p.code} · `}{p.title} v{p.version}</p>
                          <p className="text-xs text-muted-foreground">Resolution {p.approvingResolutionReference} · proposed by {p.approvalProposedBy?.fullName ?? "—"}, {fmtDateTime(p.approvalProposedAt)}</p>
                        </div>
                        <CheckButtons canConfirm={p.canApprove} canReject={p.canRejectApproval} confirmLabel="Mark approved"
                          onConfirm={() => openCheck({ kind: "policy", mode: "confirm", id: p.id, title: `Mark ${p.title} v${p.version} approved`, description: `Recorded against resolution ${p.approvingResolutionReference}. The portal checks that it has passed.` })}
                          onReject={() => openCheck({ kind: "policy", mode: "reject", id: p.id, title: `Return ${p.title}`, description: `Proposed against resolution ${p.approvingResolutionReference}.` })} />
                      </li>
                    ))}
                  </ul>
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
                      {p.status === "APPROVED" && p.boardApprovalStatus === "NONE"
                        ? <span className="block text-xs text-muted-foreground">Approved {fmtDate(p.approvedOn)} · no resolution linked</span>
                        : <ApprovalNote status={p.boardApprovalStatus} reference={p.approvingResolutionReference} reason={p.approvalRejectionReason} />}
                    </div>
                    <div className="flex shrink-0 flex-col items-end gap-1">
                      {p.status !== "APPROVED" && <StatusBadge value={p.status} />}
                      {p.canProposeApproval && (
                        <Button size="sm" variant="outline"
                          onClick={() => openCheck({ kind: "policy", mode: "propose", id: p.id, title: `Propose approval of ${p.title} v${p.version}`, description: "Give the reference of the passed resolution (M06) that approved this policy. The company secretary then marks it approved." })}>
                          <Icon name="send" className="h-4 w-4" />Propose approval
                        </Button>
                      )}
                      {p.status === "APPROVED" && p.requiresAttestation && (p.attestedByMe
                        ? <StatusBadge value="APPROVED" label="Attested" />
                        : <Button size="sm" onClick={() => attest({ variables: { policyId: p.id } })}>I have read &amp; will comply</Button>)}
                    </div>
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

          <SectionCard id="training" title="My training and CPD" subtitle="Each record is verified by the company secretary; changing a record sends it for verification again" className="mt-6">
            <form onSubmit={saveTraining} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
              <Field label="Course or event" className="lg:col-span-2"><Input required value={training.title} onChange={(e) => setTraining({ ...training, title: e.target.value })} /></Field>
              <Field label="Provider"><Input value={training.provider} onChange={(e) => setTraining({ ...training, provider: e.target.value })} /></Field>
              <Field label="Topic"><Input placeholder="e.g. AML/CFT" value={training.topic} onChange={(e) => setTraining({ ...training, topic: e.target.value })} /></Field>
              <Field label="Hours"><Input required type="number" min="0.5" step="0.5" value={training.hours} onChange={(e) => setTraining({ ...training, hours: e.target.value })} /></Field>
              <Field label="Completed on"><Input required type="date" value={training.completedOn} onChange={(e) => setTraining({ ...training, completedOn: e.target.value })} /></Field>
              <div className="flex items-end gap-2 lg:col-span-6">
                <Button type="submit" disabled={recordTrainingState.loading || updateTrainingState.loading}>{training.id ? "Save and resubmit" : "Record training"}</Button>
                {training.id && <Button type="button" variant="ghost" onClick={() => setTraining(blankTraining)}>Cancel</Button>}
              </div>
            </form>
            <ErrorNote error={recordTrainingState.error ?? updateTrainingState.error} />
            {data?.trainingRecords.length ? (
              <Table className="mt-4">
                <TableHeader><TableRow><TableHead>Completed</TableHead><TableHead>Training</TableHead><TableHead className="num">Hours</TableHead><TableHead>Verification</TableHead><TableHead /></TableRow></TableHeader>
                <TableBody>
                  {data.trainingRecords.map((t) => (
                    <TableRow key={t.id}>
                      <TableCell className="whitespace-nowrap">{fmtDateShort(t.completedOn)}</TableCell>
                      <TableCell>{t.title}<span className="block text-xs text-muted-foreground">{[t.provider, t.topic].filter(Boolean).join(" · ")}</span></TableCell>
                      <TableCell className="num">{Number(t.hours).toFixed(1)}</TableCell>
                      <TableCell>
                        <StatusBadge value={t.verificationStatus === "VERIFIED" ? "APPROVED" : t.verificationStatus === "REJECTED" ? "DECLINED" : "PENDING"}
                          label={t.verificationStatus === "VERIFIED" ? "Verified" : t.verificationStatus === "REJECTED" ? "Returned" : "Awaiting verification"} />
                        {t.verifiedBy && <span className="block text-xs text-muted-foreground">by {t.verifiedBy.fullName}, {fmtDateShort(t.verifiedAt)}</span>}
                        {t.verificationStatus === "REJECTED" && <span className="block text-xs text-muted-foreground">{t.rejectedBy?.fullName}: {t.rejectionReason}</span>}
                      </TableCell>
                      <TableCell className="text-right">
                        {t.canEdit && (
                          <Button size="sm" variant="ghost" onClick={() => setTraining({ id: t.id, title: t.title, provider: t.provider, topic: t.topic, hours: String(t.hours), completedOn: t.completedOn })}>
                            {t.verificationStatus === "REJECTED" ? "Correct" : "Edit"}
                          </Button>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            ) : <EmptyState>No training recorded yet.</EmptyState>}
          </SectionCard>

          <FitAndProperSection canEdit={isAdmin} />

          <SectionCard id="gifts" title="My gifts and hospitality" subtitle="Record anything given or received; the company secretary accepts or declines each entry" className="mt-6">
            <form onSubmit={saveGift} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
              <Field label="Given or received">
                <Select value={gift.direction} onValueChange={(v) => setGift({ ...gift, direction: v })}>
                  <SelectTrigger aria-label="Given or received"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="RECEIVED">Received</SelectItem>
                    <SelectItem value="GIVEN">Given</SelectItem>
                  </SelectContent>
                </Select>
              </Field>
              <Field label="From or to"><Input required value={gift.counterparty} onChange={(e) => setGift({ ...gift, counterparty: e.target.value })} /></Field>
              <Field label="Description" className="lg:col-span-2"><Input required value={gift.description} onChange={(e) => setGift({ ...gift, description: e.target.value })} /></Field>
              <Field label="Value"><Input required type="number" min="0" step="0.01" value={gift.value} onChange={(e) => setGift({ ...gift, value: e.target.value })} /></Field>
              <Field label="Date"><Input required type="date" value={gift.date} onChange={(e) => setGift({ ...gift, date: e.target.value })} /></Field>
              <div className="flex items-end lg:col-span-6">
                <Button type="submit" disabled={recordGiftState.loading}>Record entry</Button>
              </div>
            </form>
            <ErrorNote error={recordGiftState.error} />
            {data?.myGifts.length ? (
              <Table className="mt-4">
                <TableHeader><TableRow><TableHead>Date</TableHead><TableHead>Entry</TableHead><TableHead className="num">Value</TableHead><TableHead>Decision</TableHead></TableRow></TableHeader>
                <TableBody>
                  {data.myGifts.map((g) => (
                    <TableRow key={g.id}>
                      <TableCell className="whitespace-nowrap">{fmtDateShort(g.date)}</TableCell>
                      <TableCell>{humanize(g.direction)} · {g.counterparty}<span className="block text-xs text-muted-foreground">{g.description}</span></TableCell>
                      <TableCell className="num">{g.currency} {Number(g.value).toLocaleString()}</TableCell>
                      <TableCell>
                        <StatusBadge value={g.accepted === true ? "APPROVED" : g.accepted === false ? "DECLINED" : "PENDING"}
                          label={g.accepted === true ? "Accepted" : g.accepted === false ? "Declined" : "Awaiting company secretary"} />
                        {g.approvedBy && g.decidedAt && <span className="block text-xs text-muted-foreground">by {g.approvedBy.fullName}, {fmtDateShort(g.decidedAt)}</span>}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            ) : <EmptyState>No gifts or hospitality recorded.</EmptyState>}
          </SectionCard>
        </>
      )}
      {check && (
        <CheckDialog key={`${check.kind}-${check.mode}-${check.id}`} mode={check.mode} title={check.title} description={check.description}
          busy={checkStates.some((x) => x.loading)} error={checkStates.find((x) => x.error)?.error} onClose={() => setCheck(null)} onSubmit={submitCheck}
          confirmLabel={check.mode === "confirm" ? (check.kind === "training" ? "Verify" : "Mark approved") : undefined} />
      )}
    </>
  );
}
