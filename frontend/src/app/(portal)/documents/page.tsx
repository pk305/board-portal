"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useState } from "react";

import { DocumentViewer } from "@/components/DocumentViewer";
import { EmptyState, ErrorNote, PageHeader, SectionCard, Spinner, StatusBadge } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ReasonDialog } from "@/features/approvals/components";
import {
  PlaceLegalHoldDocument,
  RequestLegalHoldRemovalDocument,
  SubmitDocumentDisposalDocument,
} from "@/features/documents/data/__generated__/mutations.generated";
import { DocumentsDocument, DocumentsDueForDisposalDocument } from "@/features/documents/data/__generated__/queries.generated";
import { useHashScroll } from "@/hooks/use-hash-scroll";
import { fmtDateShort, fmtDateTime, humanize } from "@/lib/format";
import { Icon } from "@/components/icons/Icon";

const TYPES = ["", "BOARD_PACK", "BOARD_PAPER", "MINUTES", "CHARTER", "POLICY", "FINANCIAL_STATEMENT", "ACTUARIAL_REPORT",
  "REGULATORY_RETURN", "REINSURANCE_TREATY", "AUDIT_REPORT", "RISK_REPORT", "INDUCTION"];

/** Labels that differ from the plain code (document 02 M07: placements arranged for clients). */
const TYPE_LABELS: Record<string, string> = { REINSURANCE_TREATY: "Reinsurance placement contract" };
const typeLabel = (t: string) => TYPE_LABELS[t] ?? humanize(t);

/** Radix Select items cannot use "" — this sentinel stands in for "All document types" (docType ""). */
const ALL_TYPES = "__all";

/** MC6 / MC7: a request awaiting Group Legal, linking to the approval request (MC-R2 "Awaiting approval"). */
function AwaitingLegal({ approval }: { approval: { id: string; makerName: string; submittedAt: string } }) {
  return (
    <Link href={`/approvals/${approval.id}`} className="inline-flex items-center gap-1 text-xs hover:underline"
      title={`Submitted by ${approval.makerName}, ${fmtDateTime(approval.submittedAt)}`}>
      <Icon name="pending_actions" className="h-4 w-4 text-muted-foreground" />
      <StatusBadge value="PENDING" label="Awaiting Group Legal approval" />
    </Link>
  );
}

type RecordAction = { kind: "dispose" | "unhold"; id: string; title: string };

const kb = (n: number) => (n > 1_048_576 ? `${(n / 1_048_576).toFixed(1)} MB` : `${Math.round(n / 1024)} KB`);

export default function DocumentsPage({ searchParams }: { searchParams: Promise<{ type?: string }> }) {
  const router = useRouter();
  const [search, setSearch] = useState("");
  // The type filter lives in the URL (?type=MINUTES) so the sidebar can link to it.
  const docType = use(searchParams).type ?? "";
  const setDocType = (t: string) => router.replace(t ? `/documents?type=${t}` : "/documents", { scroll: false });
  const [viewing, setViewing] = useState<{ id: string; versionId?: string | null; title: string; allowDownload: boolean } | null>(null);
  const { data, loading, error, refetch } = useQuery(DocumentsDocument, {
    variables: { search: search || null, docType: docType || null },
  });
  // M04-R9: only company secretaries get rows back; for everyone else the section stays hidden.
  const due = useQuery(DocumentsDueForDisposalDocument);
  useHashScroll(!!data && !!due.data);
  const [action, setAction] = useState<RecordAction | null>(null);
  const done = () => { setAction(null); void refetch(); void due.refetch(); };
  const [submitDisposal, disposalState] = useMutation(SubmitDocumentDisposalDocument, { onCompleted: done });
  const [requestRemoval, removalState] = useMutation(RequestLegalHoldRemovalDocument, { onCompleted: done });
  const [placeHold, holdState] = useMutation(PlaceLegalHoldDocument, { onCompleted: () => { void refetch(); void due.refetch(); } });
  const actionState = action?.kind === "dispose" ? disposalState : removalState;
  const openAction = (a: RecordAction) => { disposalState.reset(); removalState.reset(); setAction(a); };
  const dueRows = due.data?.documentsDueForDisposal ?? [];

  return (
    <>
      <PageHeader kicker="Library" title="Documents & resource centre">
        Charters, policies, financials, actuarial and risk reports, placement contracts and signed minutes.
      </PageHeader>
      <div className="mb-4 flex flex-wrap gap-3">
        <div className="relative w-72">
          <Icon name="search" className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input className="pl-9" aria-label="Search titles" placeholder="Search titles…" value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
        <Select value={docType || ALL_TYPES} onValueChange={(v) => setDocType(v === ALL_TYPES ? "" : v)}>
          <SelectTrigger className="w-60" aria-label="Document type"><SelectValue /></SelectTrigger>
          <SelectContent>
            {TYPES.map((t) => <SelectItem key={t || ALL_TYPES} value={t || ALL_TYPES}>{t ? typeLabel(t) : "All document types"}</SelectItem>)}
          </SelectContent>
        </Select>
      </div>
      <ErrorNote error={error} />
      {loading && !data ? <Spinner /> : data?.documents.length ? (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Title</TableHead><TableHead>Type</TableHead><TableHead>Classification</TableHead>
              <TableHead className="num">Version</TableHead><TableHead>Updated</TableHead><TableHead>Retention</TableHead><TableHead />
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.documents.map((d) => (
              <TableRow key={d.id}>
                <TableCell>
                  <Button variant="link" className="h-auto justify-start p-0 text-left font-semibold whitespace-normal text-foreground has-[>svg]:px-0"
                    onClick={() => setViewing({ id: d.id, versionId: d.currentVersion?.id, title: d.title, allowDownload: d.canDownload })}>
                    <Icon name="description" className="h-4 w-4 shrink-0 text-muted-foreground" />{d.title}
                    {!d.readByMe && <span className="h-2 w-2 rounded-full bg-brand" title="Unread" />}
                  </Button>
                  {d.currentVersion && <span className="ml-6 block text-xs text-muted-foreground">{d.currentVersion.fileName} · {kb(Number(d.currentVersion.sizeBytes))}</span>}
                </TableCell>
                <TableCell>{typeLabel(d.docType)}</TableCell>
                <TableCell><StatusBadge value={d.classification} /></TableCell>
                <TableCell className="num">v{d.currentVersion?.versionNumber ?? "—"}</TableCell>
                <TableCell>{fmtDateShort(d.updatedAt)}</TableCell>
                <TableCell className="text-xs">{d.legalHold ? <StatusBadge value="RESTRICTED" label="Legal hold" /> : d.retentionUntil ? `until ${fmtDateShort(d.retentionUntil)}` : "Permanent"}</TableCell>
                <TableCell className="text-right">
                  {d.canManageRecord && (d.legalHoldRemovalApproval ? <AwaitingLegal approval={d.legalHoldRemovalApproval} /> : d.legalHold ? (
                    <Button size="sm" variant="ghost" onClick={() => openAction({ kind: "unhold", id: d.id, title: d.title })}>Request hold removal</Button>
                  ) : (
                    <Button size="sm" variant="ghost" disabled={holdState.loading} title="Takes effect at once; removing it later needs Group Legal's approval"
                      onClick={() => placeHold({ variables: { id: d.id } })}>
                      <Icon name="lock" className="h-4 w-4" />Place legal hold
                    </Button>
                  ))}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : <EmptyState>No documents match.</EmptyState>}
      <ErrorNote error={holdState.error} />

      {dueRows.length > 0 && (
        <SectionCard id="disposal" title="Records due for disposal" className="mt-6"
          subtitle="Past their retention date and not under legal hold. Nothing is destroyed: on Group Legal's approval the record is archived and the approval recorded (M04-R9).">
          <Table>
            <TableHeader>
              <TableRow><TableHead>Record</TableHead><TableHead>Board</TableHead><TableHead>Classification</TableHead><TableHead>Retained until</TableHead><TableHead /></TableRow>
            </TableHeader>
            <TableBody>
              {dueRows.map((d) => (
                <TableRow key={d.id}>
                  <TableCell>{d.title}<span className="block text-xs text-muted-foreground">{typeLabel(d.docType)}</span></TableCell>
                  <TableCell>{d.boardName ?? "Group library"}</TableCell>
                  <TableCell><StatusBadge value={d.classification} /></TableCell>
                  <TableCell className="whitespace-nowrap">{fmtDateShort(d.retentionUntil)}</TableCell>
                  <TableCell className="text-right">
                    {d.disposalApproval ? <AwaitingLegal approval={d.disposalApproval} /> : d.canSubmitDisposal && (
                      <Button size="sm" variant="outline" onClick={() => openAction({ kind: "dispose", id: d.id, title: d.title })}>
                        <Icon name="send" className="h-4 w-4" />Submit for disposal approval
                      </Button>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </SectionCard>
      )}
      <ErrorNote error={due.error} />

      {action && (
        <ReasonDialog
          key={`${action.kind}-${action.id}`}
          open
          onOpenChange={(o) => { if (!o) setAction(null); }}
          title={action.kind === "dispose" ? "Submit for disposal approval" : "Request legal hold removal"}
          description={action.kind === "dispose"
            ? `${action.title} stays in the library until Group Legal approves. On approval it is archived and the disposal recorded; the file is not destroyed.`
            : `${action.title} stays under legal hold until Group Legal approves the removal.`}
          submitLabel="Send to Group Legal"
          busy={actionState.loading}
          error={actionState.error}
          onSubmit={(reason) => void (action.kind === "dispose"
            ? submitDisposal({ variables: { id: action.id, reason } })
            : requestRemoval({ variables: { id: action.id, reason } }))}
        />
      )}
      {viewing && <DocumentViewer documentId={viewing.id} versionId={viewing.versionId} title={viewing.title} allowDownload={viewing.allowDownload} onClose={() => setViewing(null)} />}
    </>
  );
}
