"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState } from "react";

import { EmptyState, ErrorNote, Spinner, StatusBadge } from "@/components/common";
import { Icon } from "@/components/icons/Icon";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ArchiveDocumentDocument } from "@/features/documents/data/__generated__/mutations.generated";
import {
  DocumentReadReceiptsDocument,
  type DocumentsQuery,
  DocumentVersionsDocument,
} from "@/features/documents/data/__generated__/queries.generated";
import { fmtDateShort, fmtDateTime, humanize } from "@/lib/format";

import { AwaitingLegal } from "./AwaitingLegal";
import { NewVersionDialog } from "./NewVersionDialog";

export type DocumentRow = DocumentsQuery["documents"][number];

const size = (n: number) => (n > 1_048_576 ? `${(n / 1_048_576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`);

/**
 * Document details: version history (M04), read receipts and access log (chair, secretary, auditors),
 * and records controls (M04-R7 archive; legal hold status). Every control follows a server flag.
 */
export function DocumentDetailsSheet({ doc, onClose, onView, onChanged }: {
  doc: DocumentRow;
  onClose: () => void;
  onView: (versionId: string, label: string) => void;
  onChanged: () => void;
}) {
  const [uploading, setUploading] = useState(false);
  const versions = useQuery(DocumentVersionsDocument, { variables: { id: doc.id } });
  const receipts = useQuery(DocumentReadReceiptsDocument, { variables: { id: doc.id }, skip: !doc.canViewReadReceipts });
  const [archive, archiveState] = useMutation(ArchiveDocumentDocument, { onCompleted: () => { onChanged(); onClose(); } });
  const readers = receipts.data?.documentReadStatus ?? [];
  const opened = readers.filter((r) => r.opened).length;

  return (
    <Sheet open onOpenChange={(o) => { if (!o) onClose(); }}>
      <SheetContent className="w-full overflow-y-auto sm:max-w-2xl">
        <SheetHeader>
          <SheetTitle>{doc.title}</SheetTitle>
          <SheetDescription>
            {doc.boardName ?? "Group library"} · {humanize(doc.docType)} · {doc.classification ? humanize(doc.classification) : ""}
          </SheetDescription>
        </SheetHeader>

        <div className="space-y-6 px-4 pb-6">
          <section aria-labelledby="records-heading" className="rounded-md border p-4 text-sm">
            <h3 id="records-heading" className="mb-2 font-semibold">Records controls</h3>
            <dl className="grid grid-cols-[10rem_1fr] gap-y-1">
              <dt className="text-muted-foreground">Retention</dt>
              <dd>{doc.retentionUntil ? `Until ${fmtDateShort(doc.retentionUntil)}` : "Kept permanently"}</dd>
              <dt className="text-muted-foreground">Legal hold</dt>
              <dd className="flex flex-wrap items-center gap-2">
                {doc.legalHold ? <StatusBadge value="RESTRICTED" label="Under legal hold" /> : "None"}
                {doc.legalHoldRemovalApproval && <AwaitingLegal approval={doc.legalHoldRemovalApproval} />}
              </dd>
            </dl>
            {doc.canManageRecord && (
              <div className="mt-3 flex flex-wrap items-center gap-2">
                {doc.canArchive ? (
                  <AlertDialog>
                    <AlertDialogTrigger asChild>
                      <Button size="sm" variant="outline" disabled={archiveState.loading}>Archive document</Button>
                    </AlertDialogTrigger>
                    <AlertDialogContent>
                      <AlertDialogHeader>
                        <AlertDialogTitle>Archive “{doc.title}”?</AlertDialogTitle>
                        <AlertDialogDescription>
                          The document leaves the library but is not deleted: the file, its versions and its access log are kept
                          in the records store. The archive is recorded in the audit trail.
                        </AlertDialogDescription>
                      </AlertDialogHeader>
                      <AlertDialogFooter>
                        <AlertDialogCancel>Keep</AlertDialogCancel>
                        <AlertDialogAction onClick={() => archive({ variables: { id: doc.id } }).catch(() => {})}>Archive</AlertDialogAction>
                      </AlertDialogFooter>
                    </AlertDialogContent>
                  </AlertDialog>
                ) : doc.legalHold && (
                  <p className="text-xs text-muted-foreground">A document under legal hold cannot be archived.</p>
                )}
              </div>
            )}
            <ErrorNote error={archiveState.error} />
          </section>

          <Tabs defaultValue="versions">
            <TabsList>
              <TabsTrigger value="versions">Versions</TabsTrigger>
              {doc.canViewReadReceipts && <TabsTrigger value="receipts">Read receipts</TabsTrigger>}
              {doc.canViewReadReceipts && <TabsTrigger value="log">Access log</TabsTrigger>}
            </TabsList>

            <TabsContent value="versions" className="space-y-3">
              {doc.canAddVersion && (
                <Button size="sm" variant="outline" onClick={() => setUploading(true)}>
                  <Icon name="upload" className="h-4 w-4" />Upload new version
                </Button>
              )}
              {doc.legalHold && (
                <p className="text-xs text-muted-foreground">Under legal hold: no new versions can be added until Group Legal lifts the hold.</p>
              )}
              <ErrorNote error={versions.error} />
              {versions.loading && !versions.data ? <Spinner /> : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead className="num">Version</TableHead><TableHead>File and change note</TableHead>
                      <TableHead>Uploaded</TableHead><TableHead />
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {versions.data?.document.versions.map((v) => (
                      <TableRow key={v.id}>
                        <TableCell className="num align-top">
                          v{v.versionNumber}
                          {v.id === doc.currentVersion?.id && <span className="block text-[11px] text-muted-foreground">current</span>}
                        </TableCell>
                        <TableCell className="align-top">
                          <span className="block">{v.fileName} · {size(Number(v.sizeBytes))}</span>
                          {v.changeNote && <span className="block text-xs text-muted-foreground">{v.changeNote}</span>}
                          <span className="block font-mono text-[10px] text-muted-foreground" title="SHA-256 checksum">{v.sha256.slice(0, 16)}…</span>
                        </TableCell>
                        <TableCell className="align-top text-xs whitespace-nowrap">
                          {fmtDateTime(v.createdAt)}
                          {v.createdBy && <span className="block text-muted-foreground">{v.createdBy.fullName}</span>}
                        </TableCell>
                        <TableCell className="text-right align-top">
                          <Button size="sm" variant="ghost" onClick={() => onView(v.id, `v${v.versionNumber}`)}>Open</Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </TabsContent>

            {doc.canViewReadReceipts && (
              <TabsContent value="receipts" className="space-y-3">
                <ErrorNote error={receipts.error} />
                {receipts.loading && !receipts.data ? <Spinner /> : readers.length ? (
                  <>
                    <p className="text-sm text-muted-foreground">{opened} of {readers.length} current board members have opened this paper.</p>
                    <Table>
                      <TableHeader>
                        <TableRow><TableHead>Member</TableHead><TableHead>Seat</TableHead><TableHead>Status</TableHead><TableHead>Last opened</TableHead></TableRow>
                      </TableHeader>
                      <TableBody>
                        {readers.map((r) => (
                          <TableRow key={r.user.id}>
                            <TableCell>{r.user.fullName}</TableCell>
                            <TableCell>{r.position}</TableCell>
                            <TableCell>
                              {r.opened
                                ? <StatusBadge value="DONE" label={r.timesOpened > 1 ? `Opened ${r.timesOpened} times` : "Opened"} />
                                : <StatusBadge value="PENDING" label="Not opened" />}
                            </TableCell>
                            <TableCell className="text-xs whitespace-nowrap">{r.lastOpenedAt ? fmtDateTime(r.lastOpenedAt) : "—"}</TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </>
                ) : <EmptyState>No current board members.</EmptyState>}
              </TabsContent>
            )}

            {doc.canViewReadReceipts && (
              <TabsContent value="log">
                {receipts.data?.documentAccessLog.length ? (
                  <Table>
                    <TableHeader><TableRow><TableHead>When</TableHead><TableHead>Who</TableHead><TableHead>Action</TableHead></TableRow></TableHeader>
                    <TableBody>
                      {receipts.data.documentAccessLog.map((l) => (
                        <TableRow key={l.id}>
                          <TableCell className="text-xs whitespace-nowrap">{fmtDateTime(l.at)}</TableCell>
                          <TableCell>{l.user.fullName}</TableCell>
                          <TableCell>{humanize(l.action)}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                ) : <EmptyState>Nobody has opened this document yet.</EmptyState>}
              </TabsContent>
            )}
          </Tabs>
        </div>

        {uploading && (
          <NewVersionDialog documentId={doc.id} title={doc.title} onClose={() => setUploading(false)}
            onDone={() => { setUploading(false); void versions.refetch(); onChanged(); }} />
        )}
      </SheetContent>
    </Sheet>
  );
}
