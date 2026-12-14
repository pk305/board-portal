"use client";

import { useQuery } from "@apollo/client/react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { EmptyState, ErrorNote, PageHeader, Spinner, StatusBadge } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ResolutionFormBoardsDocument, ResolutionsDocument } from "@/features/resolutions/data/__generated__/queries.generated";
import { fmtDateShort, humanize } from "@/lib/format";

import { NewResolutionDialog } from "./NewResolutionDialog";

export default function ResolutionsPage() {
  const { data, loading, error } = useQuery(ResolutionsDocument);
  const boards = useQuery(ResolutionFormBoardsDocument);
  const managed = (boards.data?.myBoards ?? []).filter((b) => b.canManage);
  const [creating, setCreating] = useState(false);
  const router = useRouter();
  return (
    <>
      <PageHeader kicker="Decisions" title="Resolutions & e-voting"
        actions={managed.length > 0 && <Button onClick={() => setCreating(true)}>New resolution</Button>}>
        Meeting votes, electronic votes and circular (written) resolutions with verifiable receipts.
      </PageHeader>
      <ErrorNote error={error} />
      {loading && !data ? <Spinner /> : data?.resolutions.length ? (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Reference</TableHead><TableHead>Resolution</TableHead><TableHead>Board</TableHead><TableHead>Category</TableHead>
              <TableHead>Method</TableHead><TableHead>Status</TableHead><TableHead><span className="sr-only">Actions</span></TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.resolutions.map((r) => (
              <TableRow key={r.id}>
                <TableCell className="whitespace-nowrap font-semibold">{r.reference}</TableCell>
                <TableCell><Link href={`/resolutions/${r.id}`} className="hover:underline">{r.title}</Link>
                  {r.closesAt && r.status === "OPEN" && <span className="block text-xs text-muted-foreground">Closes {fmtDateShort(r.closesAt)}</span>}</TableCell>
                <TableCell>{r.boardName}</TableCell>
                <TableCell>{humanize(r.category)}</TableCell>
                <TableCell>{humanize(r.method)} · {humanize(r.resolutionType)}</TableCell>
                <TableCell><StatusBadge value={r.status} /></TableCell>
                <TableCell>{r.canVote && <Button asChild variant="brand" size="sm"><Link href={`/resolutions/${r.id}`}>Vote</Link></Button>}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : <EmptyState>No resolutions yet.</EmptyState>}
      {creating && (
        <NewResolutionDialog boards={managed} onClose={() => setCreating(false)}
          onCreated={(id) => router.push(`/resolutions/${id}`)} />
      )}
    </>
  );
}
