"use client";

import { useMutation } from "@apollo/client/react";
import { useState } from "react";

import { ErrorNote, Field } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { AddDocumentVersionDocument, RequestUploadDocument } from "@/features/documents/data/__generated__/mutations.generated";
import { putToStorage, sha256Hex } from "@/lib/upload";

/** M04-R1 accepted files: PDF, Word, Excel, PowerPoint, PNG and JPEG. */
const ACCEPT = ".pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.png,.jpg,.jpeg";

/**
 * Upload a new version: pre-signed URL -> PUT to storage -> register with SHA-256 checksum.
 * The server verifies the stored object and requires a change note (M04 version history).
 */
export function NewVersionDialog({ documentId, title, onClose, onDone }: {
  documentId: string;
  title: string;
  onClose: () => void;
  onDone: () => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<{ message: string } | null>(null);
  const [requestUpload] = useMutation(RequestUploadDocument);
  const [addVersion] = useMutation(AddDocumentVersionDocument);
  const ready = !!file && note.trim().length > 0 && !busy;

  async function submit() {
    if (!file) return;
    setBusy(true);
    setErr(null);
    try {
      const mimeType = file.type || "application/octet-stream";
      const [hash, ticket] = await Promise.all([
        sha256Hex(file),
        requestUpload({ variables: { fileName: file.name, mimeType, sizeBytes: file.size } }),
      ]);
      const t = ticket.data!.requestUploadUrl;
      await putToStorage(t.uploadUrl, file, t.headers as Record<string, unknown>);
      await addVersion({
        variables: {
          documentId,
          changeNote: note.trim(),
          file: { fileKey: t.fileKey, fileName: file.name, mimeType, sizeBytes: file.size, sha256: hash },
        },
      });
      onDone();
    } catch (e) {
      setErr({ message: e instanceof Error ? e.message : "Upload failed" });
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open onOpenChange={(o) => { if (!o && !busy) onClose(); }}>
      <DialogContent>
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); if (ready) void submit(); }}>
          <DialogHeader>
            <DialogTitle>Upload a new version</DialogTitle>
            <DialogDescription>
              {title}. Earlier versions are kept in the version history; readers see the new version from now on.
            </DialogDescription>
          </DialogHeader>
          <Field label="File">
            <Input type="file" accept={ACCEPT} required onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          </Field>
          <Field label="Change note (what changed in this version)">
            <Textarea required rows={3} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} />
          </Field>
          <ErrorNote error={err} />
          <DialogFooter>
            <Button type="button" variant="outline" disabled={busy} onClick={onClose}>Cancel</Button>
            <Button type="submit" disabled={!ready}>{busy ? "Uploading…" : "Upload version"}</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
