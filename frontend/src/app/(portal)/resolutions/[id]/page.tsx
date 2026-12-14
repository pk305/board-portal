"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { use, useState } from "react";

import { ErrorNote, Field, PageHeader, SectionCard, Spinner, StatusBadge } from "@/components/common";
import { DocumentViewer } from "@/components/DocumentViewer";
import { Icon } from "@/components/icons/Icon";
import { Alert, AlertDescription } from "@/components/ui/alert";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Table, TableBody, TableCell, TableRow } from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import {
  CastVoteDocument, CloseVotingDocument, OpenVotingDocument, WithdrawResolutionDocument,
} from "@/features/resolutions/data/__generated__/mutations.generated";
import { ApprovalStatusBadge } from "@/features/approvals/components";
import { ResolutionDetailDocument, type ResolutionDetailQuery } from "@/features/resolutions/data/__generated__/queries.generated";
import { fmtDateShort, fmtDateTime, humanize } from "@/lib/format";

export default function ResolutionPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { data, loading, error, refetch } = useQuery(ResolutionDetailDocument, { variables: { id } });
  const [choice, setChoice] = useState<"FOR" | "AGAINST" | "ABSTAIN" | null>(null);
  const [comment, setComment] = useState("");
  const [confirming, setConfirming] = useState(false);
  const [cast, castState] = useMutation(CastVoteDocument, { onCompleted: () => { setConfirming(false); refetch(); } });
  const [viewing, setViewing] = useState<{ id: string; versionId?: string | null; title: string; allowDownload: boolean } | null>(null);

  if (loading && !data) return <Spinner />;
  if (error) return <ErrorNote error={error} />;
  const r = data!.resolution;
  const t = r.tally;

  return (
    <>
      <PageHeader kicker={r.reference} title={r.title}>
        {r.boardName} · {humanize(r.resolutionType)} · {humanize(r.method)} {r.secretBallot && "· secret ballot"}
      </PageHeader>
      <div className="grid gap-6 lg:grid-cols-3">
        <SectionCard title="Resolution" className="lg:col-span-2" action={<StatusBadge value={r.status} />}>
          <Alert role="note" className="bg-panel"><AlertDescription className="block whitespace-pre-wrap text-[15px] leading-relaxed text-foreground">{r.body}</AlertDescription></Alert>
          {r.outcomeNote && <p className="mt-4 text-sm"><strong>Outcome note:</strong> {r.outcomeNote}</p>}
          <dl className="mt-4 grid grid-cols-2 gap-2 text-xs text-muted-foreground">
            <dt>Opened</dt><dd>{fmtDateTime(r.opensAt)}</dd>
            <dt>Closes</dt><dd>{fmtDateTime(r.closesAt)}</dd>
            {r.lapsesAt && <><dt>Lapses if not closed</dt><dd>{fmtDateTime(r.lapsesAt)}</dd></>}
            {r.closedAt && <><dt>Closed</dt><dd>{fmtDateTime(r.closedAt)}</dd></>}
            {r.method === "IN_MEETING" && <><dt>Meeting quorum</dt><dd>{r.meetingQuorumConfirmed ? "Confirmed" : "Not confirmed"}</dd></>}
          </dl>
        </SectionCard>

        <div className="space-y-6">
          {r.canManage && <ManageCard r={r} onDone={() => refetch()} />}

          <SectionCard title="Your vote">
            {r.myVote ? (
              <div className="space-y-2 text-sm">
                <p>You voted <StatusBadge value={r.myVote.choice === "FOR" ? "APPROVED" : r.myVote.choice === "AGAINST" ? "FAILED" : "PENDING"} label={r.myVote.choice} /> on {fmtDateTime(r.myVote.castAt)}.</p>
                <p className="break-all text-[11px] text-muted-foreground">Receipt: {r.myVote.receiptHash}</p>
              </div>
            ) : r.canVote ? (
              <div className="space-y-3">
                <ToggleGroup type="single" variant="choice" spacing={2} aria-label="Your vote" className="grid w-full grid-cols-3"
                  value={choice ?? ""} onValueChange={(v) => setChoice((v || null) as typeof choice)}>
                  {(["FOR", "AGAINST", "ABSTAIN"] as const).map((c) => (
                    <ToggleGroupItem key={c} value={c}>{humanize(c)}</ToggleGroupItem>
                  ))}
                </ToggleGroup>
                <Textarea className="h-20" aria-label="Comment" placeholder="Optional comment for the record" value={comment} onChange={(e) => setComment(e.target.value)} />
                <AlertDialog open={confirming} onOpenChange={(o) => !castState.loading && setConfirming(o)}>
                  <AlertDialogTrigger asChild>
                    <Button variant="brand" className="w-full" disabled={!choice}>Cast vote</Button>
                  </AlertDialogTrigger>
                  <AlertDialogContent>
                    <AlertDialogHeader>
                      <AlertDialogTitle>Confirm your vote: {choice && humanize(choice)}</AlertDialogTitle>
                      <AlertDialogDescription>Votes cannot be changed once cast.</AlertDialogDescription>
                    </AlertDialogHeader>
                    <ErrorNote error={castState.error} />
                    <AlertDialogFooter>
                      <AlertDialogCancel disabled={castState.loading}>Cancel</AlertDialogCancel>
                      <AlertDialogAction disabled={castState.loading}
                        onClick={(e) => { e.preventDefault(); cast({ variables: { resolutionId: r.id, choice: choice!, comment } }).catch(() => {}); }}>
                        {castState.loading ? "Casting…" : "Confirm"}
                      </AlertDialogAction>
                    </AlertDialogFooter>
                  </AlertDialogContent>
                </AlertDialog>
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">{r.status === "OPEN" ? "You are not eligible to vote (non-voting or recused)." : "Voting is not open."}</p>
            )}
          </SectionCard>

          {t && (
            <SectionCard title="Tally">
              <div className="mb-3 h-2 overflow-hidden rounded-full bg-line">
                <div className="h-full bg-ink" style={{ width: `${t.eligible ? (t.votesFor / t.eligible) * 100 : 0}%` }} />
              </div>
              {t.quorumBlocked && (
                <p className="mb-2 text-xs text-muted-foreground"><Icon name="warning" className="mr-1 inline h-3.5 w-3.5" />The threshold is met but the meeting&apos;s quorum is not confirmed, so it cannot pass.</p>
              )}
              <Table>
                <TableBody>
                  {[["For", t.votesFor], ["Against", t.against], ["Abstain", t.abstain], ["Not voted", t.notVoted], ["Eligible", t.eligible]].map(([k, v]) => (
                    <TableRow key={k as string} className="even:bg-transparent hover:bg-transparent"><TableCell className="px-0 py-1">{k}</TableCell><TableCell className="num px-0 py-1">{v}</TableCell></TableRow>
                  ))}
                  <TableRow className="even:bg-transparent hover:bg-transparent"><TableCell className="px-0 py-1 font-semibold">% for</TableCell><TableCell className="num px-0 py-1 font-semibold">{t.percentFor}%</TableCell></TableRow>
                </TableBody>
              </Table>
            </SectionCard>
          )}

          {r.votes.length > 0 && !r.secretBallot && (
            <SectionCard title="Votes recorded">
              <ul className="space-y-2 text-sm">
                {r.votes.map((v) => (
                  <li key={v.id}>
                    <div className="flex justify-between"><span>{v.voter?.fullName}</span><span className="font-semibold">{v.choice}</span></div>
                    {v.comment && <p className="text-xs text-muted-foreground">{v.comment}</p>}
                  </li>
                ))}
              </ul>
            </SectionCard>
          )}

          <SectionCard title="Supporting papers">
            {r.supportingDocuments.length === 0 ? (
              <p className="text-sm text-muted-foreground">No supporting papers linked.</p>
            ) : (
              <ul className="space-y-1 text-sm">
                {r.supportingDocuments.map((d) => (
                  <li key={d.id}>
                    <Button variant="link" className="h-auto p-0 text-left"
                      onClick={() => setViewing({ id: d.id, versionId: d.currentVersion?.id, title: d.title, allowDownload: d.canDownload })}>
                      <Icon name="description" className="h-4 w-4" />{d.title}
                    </Button>
                    <span className="ml-2 text-xs text-muted-foreground">{humanize(d.docType)}</span>
                  </li>
                ))}
              </ul>
            )}
          </SectionCard>
        </div>
      </div>
      {viewing && <DocumentViewer documentId={viewing.id} versionId={viewing.versionId} title={viewing.title}
        allowDownload={viewing.allowDownload} onClose={() => setViewing(null)} />}
    </>
  );
}

type Detail = ResolutionDetailQuery["resolution"];

/** Chair/secretary actions. The server decides; the reasons it returns explain disabled buttons. */
function ManageCard({ r, onDone }: { r: Detail; onDone: () => void }) {
  const [dialog, setDialog] = useState<"open" | "close" | "withdraw" | null>(null);
  const [closesAt, setClosesAt] = useState("");
  const [text, setText] = useState("");
  const done = () => { setDialog(null); setText(""); setClosesAt(""); onDone(); };
  const [open, openState] = useMutation(OpenVotingDocument, { onCompleted: done });
  const [close, closeState] = useMutation(CloseVotingDocument, { onCompleted: done });
  const [withdraw, withdrawState] = useMutation(WithdrawResolutionDocument, { onCompleted: done });
  const busy = openState.loading || closeState.loading || withdrawState.loading;
  const err = dialog === "open" ? openState.error : dialog === "close" ? closeState.error : withdrawState.error;

  const actions = [
    { key: "open" as const, label: "Open voting", icon: "how_to_vote" as const, reason: r.openBlockedReason, show: r.status === "DRAFT" },
    { key: "close" as const, label: "Close voting", icon: "lock" as const, reason: r.closeBlockedReason, show: r.status === "OPEN" },
    { key: "withdraw" as const, label: "Withdraw", icon: "close" as const, reason: r.withdrawBlockedReason, show: r.status === "DRAFT" || r.status === "OPEN" },
  ].filter((a) => a.show);
  const pending = r.pendingApproval;
  if (actions.length === 0 && !pending) return null;
  // MC9: the drafter's open or withdraw is a request for a second manager, and needs a reason.
  const asks = r.needsApproval && (dialog === "open" || dialog === "withdraw");

  function confirm() {
    if (dialog === "open") open({ variables: { id: r.id, closesAt: closesAt ? new Date(closesAt).toISOString() : null, reason: text } }).catch(() => {});
    if (dialog === "close") close({ variables: { id: r.id, outcomeNote: text } }).catch(() => {});
    if (dialog === "withdraw") withdraw({ variables: { id: r.id, reason: text } }).catch(() => {});
  }

  return (
    <SectionCard title="Manage voting">
      {pending && (
        <div className="mb-3 space-y-1 text-xs text-muted-foreground">
          <ApprovalStatusBadge status="PENDING" />
          <p>{pending.actionTitle}: sent by {pending.makerName}, {fmtDateShort(pending.submittedAt)}. <a className="underline" href={`/approvals/${pending.id}`}>View request</a></p>
        </div>
      )}
      {r.needsApproval && !pending && actions.length > 0 && (
        <p className="mb-3 text-xs text-muted-foreground">You drafted this resolution, so opening or withdrawing it goes to the chair or another board manager for approval (MC9).</p>
      )}
      <div className="space-y-3">
        {!pending && actions.map((a) => (
          <div key={a.key}>
            <Button variant={a.key === "withdraw" ? "outline" : "brand"} className="w-full" disabled={!!a.reason} onClick={() => setDialog(a.key)}
              aria-describedby={a.reason ? `reason-${a.key}` : undefined}>
              <Icon name={a.icon} className="h-4 w-4" />{a.label}
            </Button>
            {a.reason && <p id={`reason-${a.key}`} className="mt-1 text-xs text-muted-foreground">{a.reason}</p>}
          </div>
        ))}
        {pending && r.status === "OPEN" && actions.filter((a) => a.key === "close").map((a) => (
          <Button key={a.key} variant="brand" className="w-full" disabled={!!a.reason} onClick={() => setDialog(a.key)}>
            <Icon name={a.icon} className="h-4 w-4" />{a.label}
          </Button>
        ))}
      </div>
      <AlertDialog open={dialog !== null} onOpenChange={(o) => !busy && !o && setDialog(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>
              {dialog === "open" ? `Open voting on ${r.reference}` : dialog === "close" ? `Close voting on ${r.reference}` : `Withdraw ${r.reference}`}
            </AlertDialogTitle>
            <AlertDialogDescription>
              {dialog === "open" && (asks
                ? "Your request goes to the chair or another board manager. Voting opens, and eligible voters are fixed, when they approve it."
                : "Eligible voters are fixed now and notified. Members who are recused or join later cannot vote.")}
              {dialog === "close" && "The portal applies the threshold, records the result and notifies the board."}
              {dialog === "withdraw" && "A reason is required and is recorded on the resolution."}
            </AlertDialogDescription>
          </AlertDialogHeader>
          {dialog === "open" && (
            <Field label={r.method === "CIRCULAR" ? "Closes (optional; defaults to the longest allowed period)" : "Closes (optional)"}>
              <Input type="datetime-local" value={closesAt} onChange={(e) => setClosesAt(e.target.value)} />
            </Field>
          )}
          {dialog === "open" && asks && (
            <Textarea className="h-20" aria-label="Reason (the checker sees this)" placeholder="Reason (the checker sees this)" value={text} onChange={(e) => setText(e.target.value)} />
          )}
          {dialog === "close" && (
            <Textarea className="h-20" aria-label="Outcome note" placeholder="Optional outcome note" value={text} onChange={(e) => setText(e.target.value)} />
          )}
          {dialog === "withdraw" && (
            <Textarea className="h-20" aria-label="Reason for withdrawal" placeholder="Reason for withdrawal" value={text} onChange={(e) => setText(e.target.value)} />
          )}
          <ErrorNote error={err} />
          <AlertDialogFooter>
            <AlertDialogCancel disabled={busy}>Cancel</AlertDialogCancel>
            <AlertDialogAction disabled={busy || ((dialog === "withdraw" || asks) && !text.trim())} onClick={(e) => { e.preventDefault(); confirm(); }}>
              {busy ? "Working…" : asks ? "Submit for approval" : "Confirm"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </SectionCard>
  );
}
