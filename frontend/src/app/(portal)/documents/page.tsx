"use client";

import { useQuery } from "@apollo/client/react";
import { useRouter } from "next/navigation";
import { use, useState } from "react";

import { DocumentViewer } from "@/components/DocumentViewer";
import { EmptyState, ErrorNote, PageHeader, Spinner, StatusBadge } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { DocumentsDocument } from "@/features/documents/data/__generated__/queries.generated";
import { fmtDateShort, humanize } from "@/lib/format";
import { Icon } from "@/components/icons/Icon";

const TYPES = ["", "BOARD_PACK", "BOARD_PAPER", "MINUTES", "CHARTER", "POLICY", "FINANCIAL_STATEMENT", "ACTUARIAL_REPORT",
  "REGULATORY_RETURN", "REINSURANCE_TREATY", "AUDIT_REPORT", "RISK_REPORT", "INDUCTION"];

/** Labels that differ from the plain code (document 02 M07: placements arranged for clients). */
const TYPE_LABELS: Record<string, string> = { REINSURANCE_TREATY: "Reinsurance placement contract" };
const typeLabel = (t: string) => TYPE_LABELS[t] ?? humanize(t);

/** Radix Select items cannot use "" — this sentinel stands in for "All document types" (docType ""). */
const ALL_TYPES = "__all";

const kb = (n: number) => (n > 1_048_576 ? `${(n / 1_048_576).toFixed(1)} MB` : `${Math.round(n / 1024)} KB`);

export default function DocumentsPage({ searchParams }: { searchParams: Promise<{ type?: string }> }) {
  const router = useRouter();
  const [search, setSearch] = useState("");
  // The type filter lives in the URL (?type=MINUTES) so the sidebar can link to it.
  const docType = use(searchParams).type ?? "";
  const setDocType = (t: string) => router.replace(t ? `/documents?type=${t}` : "/documents", { scroll: false });
  const [viewing, setViewing] = useState<{ id: string; versionId?: string | null; title: string; allowDownload: boolean } | null>(null);
  const { data, loading, error } = useQuery(DocumentsDocument, {
    variables: { search: search || null, docType: docType || null },
  });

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
              <TableHead className="num">Version</TableHead><TableHead>Updated</TableHead><TableHead>Retention</TableHead>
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
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : <EmptyState>No documents match.</EmptyState>}
      {viewing && <DocumentViewer documentId={viewing.id} versionId={viewing.versionId} title={viewing.title} allowDownload={viewing.allowDownload} onClose={() => setViewing(null)} />}
    </>
  );
}
