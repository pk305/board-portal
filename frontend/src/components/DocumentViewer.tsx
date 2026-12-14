"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { AddAnnotationDocument, DeleteAnnotationDocument, DocumentLinkDocument } from "@/features/documents/data/__generated__/mutations.generated";
import { AnnotationsDocument } from "@/features/documents/data/__generated__/queries.generated";
import { fromNow } from "@/lib/format";

import { ErrorNote, Spinner } from "./common";
import { Icon } from "@/components/icons/Icon";

interface Props {
  documentId: string;
  versionId?: string | null;
  title: string;
  allowDownload?: boolean;
  onClose: () => void;
}

/**
 * Secure viewer: fetches a per-user watermarked, short-lived link each time it opens.
 * Private annotations sit beside the paper; directors may share a note with the board.
 */
export function DocumentViewer({ documentId, versionId, title, allowDownload, onClose }: Props) {
  const [getLink, { data, loading, error }] = useMutation(DocumentLinkDocument);
  const notes = useQuery(AnnotationsDocument, { variables: { versionId: versionId ?? "" }, skip: !versionId });
  const [addNote] = useMutation(AddAnnotationDocument, { onCompleted: () => notes.refetch() });
  const [deleteNote, deleteState] = useMutation(DeleteAnnotationDocument, { onCompleted: () => notes.refetch() });
  const [note, setNote] = useState("");
  const [page, setPage] = useState(1);
  const [shared, setShared] = useState(false);

  useEffect(() => {
    getLink({ variables: { documentId, download: false, versionId: versionId ?? null } });
  }, [documentId, versionId, getLink]);

  async function download() {
    const r = await getLink({ variables: { documentId, download: true, versionId: versionId ?? null } });
    if (r.data) window.location.href = r.data.documentLink.url;
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent
        showCloseButton={false}
        aria-describedby={undefined}
        onContextMenu={(e) => e.preventDefault()}
        className="inset-0 top-0 left-0 flex h-full w-full max-w-none translate-x-0 translate-y-0 flex-col gap-0 rounded-none border-0 bg-ink-soft/95 p-0 shadow-none sm:max-w-none"
      >
        <div className="flex items-center gap-3 px-4 py-3 text-white">
          <Icon name="lock" className="h-4 w-4 text-brand-bright" />
          <DialogTitle className="flex-1 truncate text-sm font-bold">{title}</DialogTitle>
          {data?.documentLink.watermarked && <span className="text-[11px] text-muted-foreground">Watermarked for you</span>}
          {allowDownload && (
            <Button variant="outline" size="sm" className="text-foreground" onClick={download}><Icon name="download" className="h-4 w-4" />Download</Button>
          )}
          <Button variant="ghost" size="icon-sm" onClick={onClose} className="text-white hover:bg-white/10 hover:text-white" aria-label="Close"><Icon name="close" className="size-5" /></Button>
        </div>
        <div className="flex min-h-0 flex-1 gap-0">
          <div className="flex-1 bg-neutral-800">
            {loading && <div className="p-6 text-white"><Spinner label="Preparing secure copy…" /></div>}
            <ErrorNote error={error} />
            {data && <iframe title={title} src={`${data.documentLink.url}#toolbar=0`} className="h-full w-full border-0" />}
          </div>
          {versionId && (
            <aside className="flex w-80 flex-col border-l border-white/10 bg-background">
              <div className="border-b px-4 py-3 text-sm font-bold">My notes</div>
              <ul className="flex-1 space-y-3 overflow-auto p-4 text-sm">
                {notes.data?.annotations.map((a) => (
                  <li key={a.id} className="rounded-md bg-panel p-3">
                    <div className="flex items-start gap-1">
                      <p className="flex-1 text-[11px] text-muted-foreground">p.{a.page} · {a.user.fullName} · {fromNow(a.createdAt)}{a.sharedWithBoard ? " · shared" : ""}</p>
                      {a.canDelete && (
                        <Button variant="ghost" size="icon-sm" className="-mt-1 size-6" aria-label={`Delete note on page ${a.page}`}
                          disabled={deleteState.loading} onClick={() => deleteNote({ variables: { id: a.id } }).catch(() => {})}>
                          <Icon name="close" className="size-3.5" />
                        </Button>
                      )}
                    </div>
                    <p className="mt-1 whitespace-pre-wrap">{a.note}</p>
                  </li>
                ))}
                {!notes.data?.annotations.length && <li className="text-muted-foreground">Notes you add are private unless you share them.</li>}
              </ul>
              <ErrorNote error={deleteState.error} />
              <form
                className="space-y-2 border-t p-4"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!note.trim()) return;
                  addNote({ variables: { versionId, note, page, shared } });
                  setNote("");
                }}
              >
                <Textarea className="h-20 min-h-20" placeholder="Add a note…" aria-label="Note" value={note} onChange={(e) => setNote(e.target.value)} />
                <div className="flex items-center gap-2 text-xs">
                  <Label className="text-xs font-normal">Page <Input type="number" min={1} className="h-7 w-16 px-2 py-1" value={page} onChange={(e) => setPage(Number(e.target.value))} /></Label>
                  <Label className="flex items-center gap-1 text-xs font-normal"><Checkbox checked={shared} onCheckedChange={(v) => setShared(v === true)} />Share with board</Label>
                  <Button type="submit" size="icon-sm" className="ml-auto" aria-label="Add note"><Icon name="add_comment" className="h-4 w-4" /></Button>
                </div>
              </form>
            </aside>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
