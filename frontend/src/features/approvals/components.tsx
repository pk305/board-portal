"use client";

import { useState, type ReactNode } from "react";

import { ErrorNote, Field, StatusBadge } from "@/components/common";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";

/** Maker-checker status; PENDING/APPROVED/REJECTED/FAILED use the shared tones, others are neutral. */
export function ApprovalStatusBadge({ status, label }: { status: string; label?: string }) {
  return <StatusBadge value={status} label={label ?? (status === "PENDING" ? "Awaiting approval" : undefined)} />;
}

/**
 * Asks for a reason before calling `onSubmit` (W8 step 1 for makers, MC-R4 for rejections).
 * `extra` renders above the reason, e.g. a role picker.
 */
export function ReasonDialog({
  open, title, description, submitLabel = "Submit for approval", reasonLabel = "Reason (the checker sees this)",
  required = true, busy, error, extra, canSubmit = true, onSubmit, onOpenChange,
}: {
  open: boolean;
  title: string;
  description?: ReactNode;
  submitLabel?: string;
  reasonLabel?: string;
  required?: boolean;
  busy?: boolean;
  error?: { message: string } | null;
  extra?: ReactNode;
  canSubmit?: boolean;
  onSubmit: (reason: string) => void;
  onOpenChange: (open: boolean) => void;
}) {
  const [reason, setReason] = useState("");
  const ready = canSubmit && (!required || reason.trim().length > 0);
  return (
    <Dialog open={open} onOpenChange={(o) => { if (!busy) { onOpenChange(o); if (!o) setReason(""); } }}>
      <DialogContent>
        <form
          className="space-y-4"
          onSubmit={(e) => { e.preventDefault(); if (ready) onSubmit(reason.trim()); }}
        >
          <DialogHeader>
            <DialogTitle>{title}</DialogTitle>
            {description && <DialogDescription>{description}</DialogDescription>}
          </DialogHeader>
          {extra}
          <Field label={reasonLabel}>
            <Textarea required={required} rows={3} value={reason} onChange={(e) => setReason(e.target.value)} />
          </Field>
          <ErrorNote error={error} />
          <DialogFooter>
            <Button type="button" variant="outline" disabled={busy} onClick={() => onOpenChange(false)}>Cancel</Button>
            <Button type="submit" disabled={busy || !ready}>{submitLabel}</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

/** A one-time password returned to the approving checker. Shown once; never stored in the browser. */
export function OneTimePasswordNote({ password, onDone }: { password: string; onDone: () => void }) {
  return (
    <Alert className="mb-4">
      <AlertDescription className="block space-y-2 text-foreground">
        <p>
          One-time password. Give it to the user in person or by phone, never by email. It is shown only now and must be
          changed at their next sign-in.
        </p>
        <p className="select-all rounded bg-panel px-2 py-1 font-mono text-sm">{password}</p>
        <Button size="xs" variant="outline" onClick={onDone}>Done - hide it</Button>
      </AlertDescription>
    </Alert>
  );
}
