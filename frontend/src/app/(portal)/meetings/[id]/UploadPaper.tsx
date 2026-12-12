"use client";

import { useMutation } from "@apollo/client/react";
import { useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { CreateDocumentDocument, RequestUploadDocument } from "@/features/documents/data/__generated__/mutations.generated";
import { putToStorage, sha256Hex } from "@/lib/upload";
import { Icon } from "@/components/icons/Icon";

/** Upload flow: request pre-signed URL -> PUT to storage -> register version with checksum. */
export function UploadPaper({ meetingId, agendaItemId, onDone }: { meetingId: string; agendaItemId: string; onDone: () => void }) {
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [requestUpload] = useMutation(RequestUploadDocument);
  const [createDoc] = useMutation(CreateDocumentDocument);

  async function handle(file: File) {
    setBusy(true);
    setErr(null);
    try {
      const mimeType = file.type || "application/pdf";
      const [hash, ticket] = await Promise.all([
        sha256Hex(file),
        requestUpload({ variables: { fileName: file.name, mimeType, sizeBytes: file.size } }),
      ]);
      const t = ticket.data!.requestUploadUrl;
      await putToStorage(t.uploadUrl, file, t.headers as Record<string, unknown>);
      await createDoc({
        variables: {
          data: {
            title: file.name.replace(/\.[^.]+$/, ""),
            meetingId,
            agendaItemId,
            docType: "BOARD_PAPER",
            classification: "CONFIDENTIAL",
            file: { fileKey: t.fileKey, fileName: file.name, mimeType, sizeBytes: file.size, sha256: hash },
          },
        },
      });
      onDone();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mt-2">
      <input ref={input} type="file" accept=".pdf,.docx,.xlsx,.pptx" hidden onChange={(e) => e.target.files?.[0] && handle(e.target.files[0])} />
      <Button variant="link" size="xs" className="h-auto gap-1 p-0 text-xs font-semibold text-brand has-[>svg]:px-0" disabled={busy} onClick={() => input.current?.click()}>
        <Icon name="upload" className="h-3 w-3" />{busy ? "Uploading…" : "Attach paper"}
      </Button>
      {err && <span className="ml-2 text-xs text-crit">{err}</span>}
    </div>
  );
}
