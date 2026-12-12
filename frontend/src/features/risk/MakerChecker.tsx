"use client";

import { useState, type ReactNode } from "react";

import { ErrorNote, Field } from "@/components/common";
import { Icon } from "@/components/icons/Icon";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

/**
 * MC13: figures not yet confirmed by a second executive are drafts on every board screen.
 * Renders nothing for confirmed figures.
 */
export function DraftBadge({ status, reason }: { status?: string | null; reason?: string | null }) {
  if (!status || status === "CONFIRMED") return null;
  return status === "REJECTED"
    ? <Badge variant="crit" title={reason ?? undefined}>Draft — returned for correction</Badge>
    : <Badge variant="warn">Draft — awaiting confirmation</Badge>;
}

/** MC14 / MC12 state of a board approval or verification, for registers. */
export function ApprovalNote({ status, reference, reason }: { status: string; reference?: string | null; reason?: string | null }) {
  if (status === "NONE") return reference ? <span className="block text-xs text-muted-foreground">Linked resolution {reference}</span> : null;
  const label = status === "APPROVED" ? "Board-approved" : status === "RETURNED" ? "Returned" : "Awaiting company secretary";
  return (
    <span className="block text-xs text-muted-foreground">
      {label}{reference && <> · <span className="font-semibold text-foreground">{reference}</span></>}
      {status === "RETURNED" && reason && <> · {reason}</>}
    </span>
  );
}

export type CheckMode = "confirm" | "reject" | "propose";

/** A maker-checker confirmation dialog: confirm, reject with a reason, or propose against a resolution reference. */
export function CheckDialog({ mode, title, description, busy, error, confirmLabel, onClose, onSubmit }: {
  mode: CheckMode;
  title: string;
  description: ReactNode;
  busy: boolean;
  error?: { message: string } | null;
  confirmLabel?: string;
  onClose: () => void;
  onSubmit: (text: string) => void;
}) {
  const [text, setText] = useState("");
  const needsText = mode !== "confirm";
  return (
    <AlertDialog open onOpenChange={(o) => !busy && !o && onClose()}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{title}</AlertDialogTitle>
          <AlertDialogDescription asChild><div>{description}</div></AlertDialogDescription>
        </AlertDialogHeader>
        {mode === "reject" && (
          <Field label="Reason (sent back to the person who recorded it)">
            <Textarea className="h-20" value={text} onChange={(e) => setText(e.target.value)} />
          </Field>
        )}
        {mode === "propose" && (
          <Field label="Passed resolution reference">
            <Input placeholder="e.g. RES/BRD/2026/014" value={text} onChange={(e) => setText(e.target.value)} />
          </Field>
        )}
        <ErrorNote error={error} />
        <AlertDialogFooter>
          <AlertDialogCancel disabled={busy}>Cancel</AlertDialogCancel>
          <AlertDialogAction disabled={busy || (needsText && !text.trim())} onClick={(e) => { e.preventDefault(); onSubmit(text.trim()); }}>
            {busy ? "Working…" : confirmLabel ?? (mode === "reject" ? "Return" : mode === "propose" ? "Send to company secretary" : "Confirm")}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

/** Confirm / Return buttons shown only to eligible checkers (the server enforces the rule regardless). */
export function CheckButtons({ canConfirm, canReject, onConfirm, onReject, confirmLabel = "Confirm" }: {
  canConfirm: boolean;
  canReject: boolean;
  onConfirm: () => void;
  onReject: () => void;
  confirmLabel?: string;
}) {
  if (!canConfirm && !canReject) return null;
  return (
    <span className="inline-flex gap-1">
      {canConfirm && <Button size="sm" onClick={onConfirm}><Icon name="check" className="h-4 w-4" />{confirmLabel}</Button>}
      {canReject && <Button size="sm" variant="outline" onClick={onReject}><Icon name="close" className="h-4 w-4" />Return</Button>}
    </span>
  );
}
