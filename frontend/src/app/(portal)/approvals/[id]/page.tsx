"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useState } from "react";

import { EmptyState, ErrorNote, Field, PageHeader, SectionCard, Spinner, StatusBadge } from "@/components/common";
import { DocumentViewer } from "@/components/DocumentViewer";
import { Icon } from "@/components/icons/Icon";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import { ApprovalStatusBadge, OneTimePasswordNote, ReasonDialog } from "@/features/approvals/components";
import {
  ApproveRequestDocument, RejectRequestDocument, ResubmitRequestDocument, WithdrawRequestDocument,
} from "@/features/approvals/data/__generated__/mutations.generated";
import { ApprovalRequestDocument } from "@/features/approvals/data/__generated__/queries.generated";
import { fmtDateTime } from "@/lib/format";

export default function ApprovalRequestPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const { data, loading, error, refetch } = useQuery(ApprovalRequestDocument, { variables: { id }, fetchPolicy: "cache-and-network" });
  const [comment, setComment] = useState("");
  const [rejecting, setRejecting] = useState(false);
  const [withdrawing, setWithdrawing] = useState(false);
  // One-time password from the approval: held in memory only, shown once (M01-R7, MC1/MC2).
  const [secret, setSecret] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [viewing, setViewing] = useState<{ id: string; versionId?: string | null; title: string; allowDownload: boolean } | null>(null);

  const [approve, approveState] = useMutation(ApproveRequestDocument, {
    onCompleted: (d) => {
      setSecret(d.approveRequest.oneTimePassword ?? null);
      setMessage(d.approveRequest.message ?? null);
      refetch();
    },
  });
  const [reject, rejectState] = useMutation(RejectRequestDocument, { onCompleted: () => { setRejecting(false); refetch(); } });
  const [withdraw, withdrawState] = useMutation(WithdrawRequestDocument, { onCompleted: () => { setWithdrawing(false); refetch(); } });
  const [resubmit, resubmitState] = useMutation(ResubmitRequestDocument, {
    onCompleted: (d) => { router.push(`/approvals/${d.resubmitRequest.id}`); },
  });

  if (loading && !data) return <Spinner />;
  if (error && !data) return <ErrorNote error={error} />;
  const r = data!.approvalRequest;
  const pending = r.status === "PENDING";

  return (
    <>
      <PageHeader kicker={`${r.rule || "Maker-checker"} · version ${r.version}`} title={r.actionTitle}
        actions={<Link href="/approvals" className="text-sm font-semibold text-brand hover:underline">All approvals</Link>}>
        {r.targetLabel}{r.boardName && ` · ${r.boardName}`}
      </PageHeader>

      {secret && <OneTimePasswordNote password={secret} onDone={() => setSecret(null)} />}
      {message && !secret && (
        <Alert className="mb-4"><Icon name="info" /><AlertDescription className="text-foreground">{message}</AlertDescription></Alert>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <SectionCard title="What will change" subtitle="Current values on the left, proposed values on the right."
            action={<ApprovalStatusBadge status={r.status} label={r.statusLabel} />}>
            <Table>
              <TableHeader><TableRow><TableHead>Field</TableHead><TableHead>Now</TableHead><TableHead>Proposed</TableHead></TableRow></TableHeader>
              <TableBody>
                {r.changes.map((c) => (
                  <TableRow key={c.label}>
                    <TableCell className="font-semibold">{c.label}</TableCell>
                    <TableCell className="text-muted-foreground">{c.old ?? "—"}</TableCell>
                    <TableCell className={c.old !== c.new ? "font-semibold" : undefined}>{c.new ?? "—"}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            {r.effectNote && <p className="mt-3 text-xs text-muted-foreground">{r.effectNote}</p>}
          </SectionCard>

          <SectionCard title="Reason given by the maker">
            <p className="whitespace-pre-wrap text-sm">{r.reason}</p>
            <p className="mt-2 text-xs text-muted-foreground">{r.maker.fullName}, {fmtDateTime(r.submittedAt)}</p>
          </SectionCard>

          <SectionCard title="Supporting papers">
            {r.supportingDocuments.length === 0 ? <EmptyState>No papers were attached.</EmptyState> : (
              <ul className="space-y-2 text-sm">
                {r.supportingDocuments.map((d) => (
                  <li key={d.id}>
                    <Button variant="link" className="h-auto p-0 text-brand"
                      onClick={() => setViewing({ id: d.id, versionId: d.currentVersion?.id, title: d.title, allowDownload: d.canDownload })}>
                      <Icon name="description" /> {d.title}
                    </Button>
                  </li>
                ))}
              </ul>
            )}
          </SectionCard>
        </div>

        <div className="space-y-6">
          <SectionCard title="Decision">
            <ErrorNote error={approveState.error ?? withdrawState.error ?? resubmitState.error} />
            {pending ? (
              <>
                {r.escalatedAt && (
                  <p className="mb-3 text-sm"><StatusBadge value="OVERDUE" label="Escalated" /> to {r.escalatedTo?.fullName ?? "the Group Company Secretary"} on {fmtDateTime(r.escalatedAt)}</p>
                )}
                <p className="text-sm text-muted-foreground">
                  Waiting {r.ageWorkingDays} working day{r.ageWorkingDays === 1 ? "" : "s"} for{" "}
                  {r.checkers.length ? r.checkers.map((c) => c.fullName).join(", ") : "a checker"}
                  {r.routedToFallback && " (no one else is eligible, so it went to the Group Company Secretary or Group CEO)"}.
                </p>
                {r.canApprove ? (
                  <div className="mt-4 space-y-3">
                    <Field label="Comment (optional)">
                      <Textarea rows={2} value={comment} onChange={(e) => setComment(e.target.value)} />
                    </Field>
                    <div className="flex gap-2">
                      <Button disabled={approveState.loading} onClick={() => approve({ variables: { id, comment } })}>
                        <Icon name="check" /> Approve
                      </Button>
                      <Button variant="outline" onClick={() => setRejecting(true)}><Icon name="close" /> Reject</Button>
                    </div>
                  </div>
                ) : (
                  r.cannotApproveReason && <p className="mt-3 text-sm">{r.cannotApproveReason}</p>
                )}
                {r.canWithdraw && (
                  <Button variant="outline" className="mt-4" onClick={() => setWithdrawing(true)}>Withdraw request</Button>
                )}
              </>
            ) : (
              <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
                <dt className="text-muted-foreground">Outcome</dt><dd><ApprovalStatusBadge status={r.status} label={r.statusLabel} /></dd>
                {r.checker && <><dt className="text-muted-foreground">Checker</dt><dd>{r.checker.fullName}</dd></>}
                {r.decidedAt && <><dt className="text-muted-foreground">Decided</dt><dd>{fmtDateTime(r.decidedAt)}</dd></>}
                {r.decisionReason && <><dt className="text-muted-foreground">Reason</dt><dd className="whitespace-pre-wrap">{r.decisionReason}</dd></>}
              </dl>
            )}
            {r.canResubmit && !pending && (
              <Button variant="outline" className="mt-4" disabled={resubmitState.loading}
                onClick={() => resubmit({ variables: { id } })}>Submit again</Button>
            )}
          </SectionCard>

          <SectionCard title="Record">
            <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-xs">
              <dt className="text-muted-foreground">Maker</dt><dd>{r.maker.fullName}</dd>
              <dt className="text-muted-foreground">Submitted</dt><dd>{fmtDateTime(r.submittedAt)}</dd>
              {r.previousId && <><dt className="text-muted-foreground">Replaces</dt><dd><Link className="text-brand hover:underline" href={`/approvals/${r.previousId}`}>Earlier version</Link></dd></>}
            </dl>
            <p className="mt-3 text-xs text-muted-foreground">Maker, checker, decision, reason and times are written to the audit trail.</p>
          </SectionCard>
        </div>
      </div>

      <ReasonDialog
        open={rejecting} onOpenChange={setRejecting} title="Reject and return to the maker"
        description="The maker sees your reason and can submit a corrected request." submitLabel="Reject"
        reasonLabel="Reason for rejecting" busy={rejectState.loading} error={rejectState.error}
        onSubmit={(reason) => reject({ variables: { id, reason } })}
      />
      <ReasonDialog
        open={withdrawing} onOpenChange={setWithdrawing} title="Withdraw this request"
        description="Nothing changes. You can submit a new request later." submitLabel="Withdraw"
        reasonLabel="Reason (optional)" required={false} busy={withdrawState.loading} error={withdrawState.error}
        onSubmit={(reason) => withdraw({ variables: { id, reason } })}
      />

      {viewing && <DocumentViewer documentId={viewing.id} versionId={viewing.versionId} title={viewing.title}
        allowDownload={viewing.allowDownload} onClose={() => setViewing(null)} />}
    </>
  );
}
