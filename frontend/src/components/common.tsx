/**
 * Portal-level building blocks composed from shadcn/ui primitives
 * (src/components/ui). Pages use these for consistent headers, cards,
 * status badges and loading/error/empty states.
 */
import Link from "next/link";
import type { ReactNode } from "react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardAction, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { humanize } from "@/lib/format";
import { cn } from "@/lib/utils";
import { Icon, type IconName } from "@/components/icons/Icon";

export function PageHeader({ kicker, title, actions, children }: { kicker?: string; title: string; actions?: ReactNode; children?: ReactNode }) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        {kicker && <p className="kicker mb-1">{kicker}</p>}
        <h1 className="text-2xl font-bold tracking-[-0.01em]">{title}</h1>
        {children && <div className="mt-1 text-sm text-muted-foreground">{children}</div>}
      </div>
      {actions && <div className="flex gap-2">{actions}</div>}
    </header>
  );
}

/** A titled card section: shadcn Card with a ruled panel header (Elite SACCO panel). */
export function SectionCard({ id, title, subtitle, action, children, className }: { id?: string; title?: string; subtitle?: string; action?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <Card id={id} className={cn("gap-0 py-0", className)}>
      {title && (
        <CardHeader className="items-center gap-0.5 border-b px-4 py-3 [.border-b]:pb-3">
          <CardTitle className="text-[15px] font-bold">{title}</CardTitle>
          {subtitle && <p className="text-xs text-muted-foreground">{subtitle}</p>}
          {action && <CardAction className="self-center">{action}</CardAction>}
        </CardHeader>
      )}
      <CardContent className="p-4">{children}</CardContent>
    </Card>
  );
}

export function StatTile({ label, value, hint, tone = "default" }: { label: string; value: ReactNode; hint?: string; tone?: "default" | "alert" }) {
  return (
    <Card className="gap-0 p-4">
      <p className="text-sm text-muted-foreground">{label}</p>
      <p className={cn("mt-1 text-3xl font-bold tracking-[-0.02em] tabular-nums", tone === "alert" && "text-brand")}>{value}</p>
      {hint && <p className="mt-1 text-xs text-muted-foreground">{hint}</p>}
    </Card>
  );
}

/** Small grey label over a run of tiles or panels. */
export function SectionHeading({ children }: { children: ReactNode }) {
  return <h2 className="mb-3 text-[11px] font-bold uppercase tracking-[0.12em] text-muted-foreground">{children}</h2>;
}

/** A tile's colour code, shown on its icon chip. */
const TILE_COLORS = {
  brand: { chip: "bg-brand-soft text-brand" },
  ink: { chip: "bg-panel text-ink" },
  warn: { chip: "bg-warn-bg text-warn" },
  ok: { chip: "bg-ok-bg text-ok" },
  grey: { chip: "bg-panel text-muted-foreground" },
} as const;

/**
 * A linked summary tile: icon chip and label, the
 * figure, a note under it. `alert` turns a non-zero figure red.
 */
export function Tile({ icon, color, label, value, note, href, alert }: { icon: IconName; color: keyof typeof TILE_COLORS; label: string; value: number; note?: string; href: string; alert?: boolean }) {
  return (
    <Link href={href} className={"flex flex-col rounded-lg border bg-card p-4 transition-colors hover:bg-zebra focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"}>
      <span className="flex items-center gap-2 text-sm font-semibold">
        <span className={cn("flex size-7 shrink-0 items-center justify-center rounded-md", TILE_COLORS[color].chip)}>
          <Icon name={icon} className="size-4" />
        </span>
        {label}
      </span>
      <span className={cn("mt-3 text-[28px] leading-none font-bold tracking-[-0.02em] tabular-nums", alert && value > 0 && "text-brand")}>{value.toLocaleString()}</span>
      {note && <span className="mt-2 text-xs text-muted-foreground">{note}</span>}
    </Link>
  );
}

const TONES: Record<string, "ok" | "warn" | "crit"> = {
  PASSED: "ok", APPROVED: "ok", SUBMITTED: "ok", DONE: "ok", ACCEPTED: "ok", BOUND: "ok", GREEN: "ok", LOW: "ok",
  MINUTES_APPROVED: "ok", PACK_PUBLISHED: "ok", NOTED: "ok", CLEARED: "ok", BOARD_APPROVED: "ok",
  OPEN: "warn", IN_PROGRESS: "warn", PENDING: "warn", TENTATIVE: "warn", UPCOMING: "warn", AMBER: "warn",
  MEDIUM: "warn", UNDER_REVIEW: "warn", SCHEDULED: "warn", CIRCULATED: "warn", DECLARED: "warn", PROPOSED: "warn",
  FAILED: "crit", OVERDUE: "crit", DECLINED: "crit", RED: "crit", HIGH: "crit", CRITICAL: "crit", RECUSED: "crit",
  CANCELLED: "crit", RESTRICTED: "crit", EXPIRED: "crit", REJECTED: "crit",
};

/** Colour-coded badge for an enum status value (PASSED, OVERDUE, ...). */
export function StatusBadge({ value, label }: { value?: string | null; label?: string }) {
  if (!value) return null;
  return (
    <Badge variant={TONES[value] ?? "neutral"}>
      {label ?? humanize(value)}
    </Badge>
  );
}

export function Spinner({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 py-8 text-sm text-muted-foreground">
      <Icon name="progress_activity" className="size-4 animate-spin" /> {label}
    </div>
  );
}

export function ErrorNote({ error }: { error?: { message: string } | null }) {
  if (!error) return null;
  return (
    <Alert variant="destructive" className="my-3">
      <Icon name="error" />
      <AlertDescription>{error.message.replace(/^GraphQL error: /, "")}</AlertDescription>
    </Alert>
  );
}

export function EmptyState({ children }: { children: ReactNode }) {
  return <p className="py-6 text-center text-sm text-muted-foreground">{children}</p>;
}

/** Labelled form control. Wrapping in <label> names native inputs for screen readers. */
export function Field({ label, children, className }: { label: string; children: ReactNode; className?: string }) {
  return (
    <Label className={cn("flex flex-col items-stretch gap-1.5 text-xs font-semibold", className)}>
      <span>{label}</span>
      {children}
    </Label>
  );
}
