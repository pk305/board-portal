"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState, type ReactNode } from "react";

import { EmptyState, ErrorNote, PageHeader, SectionCard, Spinner, StatTile, StatusBadge } from "@/components/common";
import { Icon } from "@/components/icons/Icon";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import {
  ApprovePlacementDocument,
  ConfirmCapitalPositionDocument,
  ConfirmKriReadingDocument,
  ProposePlacementApprovalDocument,
  RejectCapitalPositionDocument,
  RejectKriReadingDocument,
  RejectPlacementApprovalDocument,
} from "@/features/risk/data/__generated__/mutations.generated";
import { RiskOverviewDocument, type RiskOverviewQuery } from "@/features/risk/data/__generated__/queries.generated";
import { ApprovalNote, CheckButtons, CheckDialog, DraftBadge, type CheckMode } from "@/features/risk/MakerChecker";
import { RecordCapitalDialog, RecordKriDialog } from "@/features/risk/RecordFigure";
import { KriDialog, PlacementDialog, RiskDialog } from "@/features/risk/RiskMaintenance";
import { useAuth } from "@/lib/auth/AuthProvider";
import { useHashScroll } from "@/hooks/use-hash-scroll";
import { fmtDateShort, fmtDateTime, fmtMoney, fmtPct, humanize } from "@/lib/format";
import { cn } from "@/lib/utils";

const ALL_ENTITIES = "__all";

/** 5x5 heat map (ISO 31000) - colour by likelihood x impact band. */
function Heatmap({ cells }: { cells: { likelihood: number; impact: number; count: number }[] }) {
  const get = (l: number, i: number) => cells.find((c) => c.likelihood === l && c.impact === i)?.count ?? 0;
  const band = (s: number) => (s >= 15 ? "bg-crit-bg text-crit" : s >= 10 ? "bg-[#fde7d6] text-[#9a3b00]" : s >= 5 ? "bg-warn-bg text-warn" : "bg-ok-bg text-ok");
  return (
    <div className="flex gap-2">
      <div className="flex items-center"><span className="-rotate-90 whitespace-nowrap text-[11px] font-semibold text-muted-foreground">Likelihood →</span></div>
      <div>
        <div className="grid grid-cols-5 gap-1">
          {[5, 4, 3, 2, 1].flatMap((l) =>
            [1, 2, 3, 4, 5].map((i) => {
              const n = get(l, i);
              return (
                <div key={`${l}-${i}`} className={cn("grid h-12 w-12 place-items-center rounded text-sm font-bold", band(l * i), !n && "opacity-40")}>
                  {n || ""}
                </div>
              );
            }),
          )}
        </div>
        <p className="mt-1 text-center text-[11px] font-semibold text-muted-foreground">Impact →</p>
      </div>
    </div>
  );
}

type CheckKind = "capital" | "kri" | "placement";
type RiskRow = RiskOverviewQuery["risks"][number];
// M07 maintenance dialogs (risks, KRI definitions, placements).
type Editing =
  | { kind: "risk"; risk?: RiskRow }
  | { kind: "kri"; risk: RiskRow; kri?: RiskRow["kris"][number] }
  | { kind: "placement"; placement?: RiskOverviewQuery["reinsurancePlacements"][number] };
type Check = { kind: CheckKind; mode: CheckMode; id: string; title: string; description: ReactNode };

/** Who recorded a figure and who confirmed or returned it (MC-R6), for the tables. */
function FigureTrail({ f }: { f: { recordedBy?: { fullName: string } | null; recordedAt: string; confirmedBy?: { fullName: string } | null; confirmedAt?: string | null; rejectedBy?: { fullName: string } | null } }) {
  return (
    <span className="block text-xs text-muted-foreground">
      Recorded by {f.recordedBy?.fullName ?? "—"}, {fmtDateTime(f.recordedAt)}
      {f.confirmedBy && <> · confirmed by {f.confirmedBy.fullName}, {fmtDateTime(f.confirmedAt)}</>}
      {f.rejectedBy && <> · returned by {f.rejectedBy.fullName}</>}
    </span>
  );
}

const draftNote = (n: number, noun: string) => (n ? `incl. ${n} draft ${noun}${n === 1 ? "" : "s"} awaiting confirmation` : undefined);

export default function RiskPage() {
  const [entityId, setEntityId] = useState<string | null>(null);
  const { data, loading, error, refetch } = useQuery(RiskOverviewDocument, { variables: { entityId } });
  useHashScroll(!!data);
  const [check, setCheck] = useState<Check | null>(null);
  // MC13 makers and M07 maintainers: administrators and executives (RISK_EDITORS on the server).
  const { hasRole } = useAuth();
  const canRecord = hasRole("SUPER_ADMIN", "COMPANY_SECRETARY", "EXECUTIVE");
  const [recording, setRecording] = useState<"kri" | "capital" | null>(null);
  const recorded = () => { setRecording(null); refetch(); };
  const [editing, setEditing] = useState<Editing | null>(null);
  const edited = () => { setEditing(null); refetch(); };
  const [showClosed, setShowClosed] = useState(false);
  const activeRisks = data?.risks.filter((r) => r.status !== "CLOSED") ?? [];
  const closedCount = (data?.risks.length ?? 0) - activeRisks.length;
  const registerRisks = showClosed ? (data?.risks ?? []) : activeRisks;
  const entityOptions = data?.entities.map((e) => ({ id: e.id, label: e.name })) ?? [];
  const done = () => { setCheck(null); refetch(); };
  const [confirmCap, confirmCapState] = useMutation(ConfirmCapitalPositionDocument, { onCompleted: done });
  const [rejectCap, rejectCapState] = useMutation(RejectCapitalPositionDocument, { onCompleted: done });
  const [confirmKri, confirmKriState] = useMutation(ConfirmKriReadingDocument, { onCompleted: done });
  const [rejectKri, rejectKriState] = useMutation(RejectKriReadingDocument, { onCompleted: done });
  const [propose, proposeState] = useMutation(ProposePlacementApprovalDocument, { onCompleted: done });
  const [approve, approveState] = useMutation(ApprovePlacementDocument, { onCompleted: done });
  const [rejectApproval, rejectApprovalState] = useMutation(RejectPlacementApprovalDocument, { onCompleted: done });
  const states = [confirmCapState, rejectCapState, confirmKriState, rejectKriState, proposeState, approveState, rejectApprovalState];
  const busy = states.some((x) => x.loading);
  const checkError = states.find((x) => x.error)?.error;

  function submitCheck(text: string) {
    if (!check) return;
    const { kind, mode, id } = check;
    if (kind === "capital") void (mode === "confirm" ? confirmCap({ variables: { id } }) : rejectCap({ variables: { id, reason: text } }));
    if (kind === "kri") void (mode === "confirm" ? confirmKri({ variables: { id } }) : rejectKri({ variables: { id, reason: text } }));
    if (kind === "placement") {
      if (mode === "propose") void propose({ variables: { id, resolutionReference: text } });
      else void (mode === "confirm" ? approve({ variables: { id } }) : rejectApproval({ variables: { id, reason: text } }));
    }
  }
  function openCheck(next: Check) {
    states.forEach((x) => x.reset());
    setCheck(next);
  }

  // Latest position per entity (positions arrive newest first). MC13: drafts are counted
  // (they are the latest figures the board has) but the tiles say how many are drafts.
  const latestByEntity = new Map<string, NonNullable<typeof data>["capitalPositions"][number]>();
  for (const c of data?.capitalPositions ?? []) if (!latestByEntity.has(c.entity.id)) latestByEntity.set(c.entity.id, c);
  const below = [...latestByEntity.values()].filter((c) => !c.compliant);
  const belowMinimum = below.length;
  const critical = activeRisks.filter((r) => r.rating === "CRITICAL" || r.rating === "HIGH").length;
  const red = activeRisks.flatMap((r) => r.kris).filter((k) => k.latestRag === "RED");
  const redKris = red.length;
  const capToCheck = data?.capitalPositions.filter((c) => c.canConfirm || c.canReject) ?? [];
  const kriToCheck = activeRisks.flatMap((r) => r.kris.flatMap((k) => k.readings.filter((x) => x.canConfirm || x.canReject).map((x) => ({ k, x, r }))));
  const placementsToCheck = data?.reinsurancePlacements.filter((t) => t.canApprove || t.canRejectApproval) ?? [];

  return (
    <>
      <PageHeader kicker="Oversight" title="Risk, capital & reinsurance"
        actions={
          <Select value={entityId ?? ALL_ENTITIES} onValueChange={(v) => setEntityId(v === ALL_ENTITIES ? null : v)}>
            <SelectTrigger className="w-64" aria-label="Entity"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value={ALL_ENTITIES}>All entities</SelectItem>
              {data?.entities.map((e) => <SelectItem key={e.id} value={e.id}>{e.name}</SelectItem>)}
            </SelectContent>
          </Select>
        } />
      <ErrorNote error={error} />
      {loading && !data ? <Spinner /> : (
        <>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <StatTile label="Entities below capital minimum" value={belowMinimum}
              hint={draftNote(below.filter((c) => !c.confirmed).length, "figure")
                ?? `Latest period, ${latestByEntity.size} reporting ${latestByEntity.size === 1 ? "entity" : "entities"}`}
              tone={belowMinimum ? "alert" : "default"} />
            <StatTile label="High / critical risks" value={critical} tone={critical ? "alert" : "default"} />
            <StatTile label="Red KRIs" value={redKris} hint={draftNote(red.filter((k) => k.latestConfirmed === false).length, "reading")}
              tone={redKris ? "alert" : "default"} />
            <StatTile label="Active placements" value={data?.reinsurancePlacements.length ?? 0} />
          </div>

          {(capToCheck.length > 0 || kriToCheck.length > 0 || placementsToCheck.length > 0) && (
            <SectionCard id="checks" title="Awaiting your check" subtitle="Figures recorded by another executive, and placements awaiting board approval" className="mt-6">
              <ul className="divide-y text-sm">
                {capToCheck.map((c) => (
                  <li key={c.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                    <div>
                      <p className="font-semibold">Capital position · {c.entity.shortName || c.entity.name} · {fmtDateShort(c.periodEnd)}</p>
                      <p className="text-xs text-muted-foreground">{fmtMoney(c.availableCapital, c.currency)} available against {fmtMoney(c.requiredCapital, c.currency)} required ({fmtPct(c.ratioPercent, 0)})</p>
                      <FigureTrail f={c} />
                    </div>
                    <CheckButtons canConfirm={c.canConfirm} canReject={c.canReject}
                      onConfirm={() => openCheck({ kind: "capital", mode: "confirm", id: c.id, title: "Confirm capital position", description: capitalSummary(c) })}
                      onReject={() => openCheck({ kind: "capital", mode: "reject", id: c.id, title: "Return capital position", description: capitalSummary(c) })} />
                  </li>
                ))}
                {kriToCheck.map(({ k, x, r }) => (
                  <li key={x.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                    <div>
                      <p className="font-semibold">KRI reading · {r.code} {k.name} · {fmtDateShort(x.periodEnd)}</p>
                      <p className="flex items-center gap-1 text-xs text-muted-foreground">Value {x.value}{k.unit} <StatusBadge value={x.rag} /></p>
                      <FigureTrail f={x} />
                    </div>
                    <CheckButtons canConfirm={x.canConfirm} canReject={x.canReject}
                      onConfirm={() => openCheck({ kind: "kri", mode: "confirm", id: x.id, title: "Confirm KRI reading", description: `${k.name}: ${x.value}${k.unit} for the period ending ${fmtDateShort(x.periodEnd)}, recorded by ${x.recordedBy?.fullName ?? "—"}.` })}
                      onReject={() => openCheck({ kind: "kri", mode: "reject", id: x.id, title: "Return KRI reading", description: `${k.name}: ${x.value}${k.unit} for the period ending ${fmtDateShort(x.periodEnd)}.` })} />
                  </li>
                ))}
                {placementsToCheck.map((t) => (
                  <li key={t.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                    <div>
                      <p className="font-semibold">Board approval · {t.name} · {t.client}</p>
                      <p className="text-xs text-muted-foreground">Resolution {t.approvingResolutionReference} · proposed by {t.approvalProposedBy?.fullName ?? "—"}, {fmtDateTime(t.approvalProposedAt)}</p>
                    </div>
                    <CheckButtons canConfirm={t.canApprove} canReject={t.canRejectApproval} confirmLabel="Mark board-approved"
                      onConfirm={() => openCheck({ kind: "placement", mode: "confirm", id: t.id, title: `Mark ${t.name} board-approved`, description: `Recorded against resolution ${t.approvingResolutionReference}. The portal checks that it has passed.` })}
                      onReject={() => openCheck({ kind: "placement", mode: "reject", id: t.id, title: `Return ${t.name}`, description: `Proposed against resolution ${t.approvingResolutionReference}.` })} />
                  </li>
                ))}
              </ul>
            </SectionCard>
          )}

          <div className="mt-6 grid gap-6 lg:grid-cols-3">
            <SectionCard title="Residual risk heat map"><Heatmap cells={data?.riskHeatmap ?? []} /></SectionCard>
            <SectionCard id="capital" title="Capital position" subtitle="Available capital against each entity's regulatory requirement" className="lg:col-span-2"
              action={canRecord && <Button size="sm" variant="outline" onClick={() => setRecording("capital")}>Record position</Button>}>
              {data?.capitalPositions.length ? (
                <Table>
                  <TableHeader><TableRow><TableHead>Period</TableHead><TableHead>Entity</TableHead><TableHead className="num">Available</TableHead><TableHead className="num">Required</TableHead><TableHead className="num">Ratio</TableHead><TableHead /></TableRow></TableHeader>
                  <TableBody>
                    {data.capitalPositions.map((c) => (
                      <TableRow key={c.id}>
                        <TableCell>{fmtDateShort(c.periodEnd)}</TableCell>
                        <TableCell>{c.entity.shortName || c.entity.name}<span className="block text-xs text-muted-foreground">{c.measure}</span>{!c.confirmed && <FigureTrail f={c} />}</TableCell>
                        <TableCell className="num">{fmtMoney(c.availableCapital, c.currency, true)}</TableCell>
                        <TableCell className="num">{fmtMoney(c.requiredCapital, c.currency, true)}</TableCell>
                        <TableCell className="num font-semibold">{fmtPct(c.ratioPercent, 0)}</TableCell>
                        <TableCell>
                          <div className="flex flex-col items-start gap-1">
                            <StatusBadge value={c.compliant ? "GREEN" : "RED"} label={c.compliant ? "Compliant" : `Below ${fmtPct(c.minimumRatioPercent, 0)}`} />
                            <DraftBadge status={c.confirmationStatus} reason={c.rejectionReason} />
                          </div>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              ) : <EmptyState>No capital positions recorded.</EmptyState>}
            </SectionCard>
          </div>

          <SectionCard id="register" title="Risk register" className="mt-6"
            action={
              <div className="flex flex-wrap gap-2">
                {closedCount > 0 && (
                  <Button size="sm" variant="ghost" aria-pressed={showClosed} onClick={() => setShowClosed(!showClosed)}>
                    {showClosed ? "Hide closed" : `Show closed (${closedCount})`}
                  </Button>
                )}
                {canRecord && activeRisks.some((r) => r.kris.length > 0) && <Button size="sm" variant="outline" onClick={() => setRecording("kri")}>Record KRI reading</Button>}
                {canRecord && <Button size="sm" onClick={() => setEditing({ kind: "risk" })}>New risk</Button>}
              </div>
            }>
            {registerRisks.length ? (
              <Table>
                <TableHeader><TableRow><TableHead>Code</TableHead><TableHead>Risk</TableHead><TableHead>Category</TableHead><TableHead className="num">Inherent</TableHead><TableHead className="num">Residual</TableHead><TableHead>Rating</TableHead><TableHead>Treatment</TableHead><TableHead>KRIs</TableHead><TableHead>Owner</TableHead>{canRecord && <TableHead><span className="sr-only">Actions</span></TableHead>}</TableRow></TableHeader>
                <TableBody>
                  {registerRisks.map((r) => (
                    <TableRow key={r.id} className={cn(r.status === "CLOSED" && "opacity-60")}>
                      <TableCell className="font-semibold">{r.code}</TableCell>
                      <TableCell>
                        {r.title}
                        <span className="block text-xs text-muted-foreground">{r.entity.shortName || r.entity.name}</span>
                        {r.status !== "OPEN" && <StatusBadge value={r.status} />}
                      </TableCell>
                      <TableCell className="text-xs">{humanize(r.category)}</TableCell>
                      <TableCell className="num">{r.inherentScore}</TableCell>
                      <TableCell className="num font-semibold">{r.residualScore}</TableCell>
                      <TableCell><StatusBadge value={r.rating} /></TableCell>
                      <TableCell className="text-xs">{humanize(r.treatment)}</TableCell>
                      <TableCell className="text-xs">
                        {r.kris.map((k) => (
                          <div key={k.id} className="flex flex-wrap items-center gap-1">
                            {k.name}: <strong>{k.readings[0]?.value}{k.readings[0] && k.unit}</strong> <StatusBadge value={k.latestRag} />
                            <DraftBadge status={k.readings[0]?.confirmationStatus} reason={k.readings[0]?.rejectionReason} />
                            {canRecord && (
                              <Button size="xs" variant="link" className="min-w-6 px-1.5" aria-label={`Edit indicator ${k.name}`}
                                onClick={() => setEditing({ kind: "kri", risk: r, kri: k })}>Edit</Button>
                            )}
                          </div>
                        ))}
                        {canRecord && (
                          <Button size="xs" variant="link" className="-ml-1.5 min-w-6 px-1.5" aria-label={`Add indicator to ${r.code}`}
                            onClick={() => setEditing({ kind: "kri", risk: r })}>Add indicator</Button>
                        )}
                      </TableCell>
                      <TableCell className="text-xs">{r.owner?.fullName}</TableCell>
                      {canRecord && (
                        <TableCell>
                          <Button size="sm" variant="outline" aria-label={`Edit risk ${r.code}`} onClick={() => setEditing({ kind: "risk", risk: r })}>Edit</Button>
                        </TableCell>
                      )}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            ) : <EmptyState>No risks recorded.</EmptyState>}
          </SectionCard>

          <SectionCard id="reinsurance" title="Reinsurance placements" subtitle="Arranged for clients by the reinsurance broker" className="mt-6"
            action={canRecord && <Button size="sm" onClick={() => setEditing({ kind: "placement" })}>New placement</Button>}>
            {data?.reinsurancePlacements.length ? (
              <Table>
                <TableHeader><TableRow><TableHead>Placement</TableHead><TableHead>Client</TableHead><TableHead>Type</TableHead><TableHead>Line</TableHead><TableHead className="num">Retention</TableHead><TableHead className="num">Limit</TableHead><TableHead>Lead / rating</TableHead><TableHead className="num">Placed</TableHead><TableHead>Expiry</TableHead><TableHead>Status</TableHead>{canRecord && <TableHead><span className="sr-only">Actions</span></TableHead>}</TableRow></TableHeader>
                <TableBody>
                  {data.reinsurancePlacements.map((t) => (
                    <TableRow key={t.id}>
                      <TableCell className="font-semibold">{t.name}<span className="block text-xs font-normal text-muted-foreground">{t.entity.shortName || t.entity.name}</span></TableCell>
                      <TableCell className="text-xs">{t.client}</TableCell>
                      <TableCell className="text-xs">{humanize(t.placementType)}</TableCell>
                      <TableCell className="text-xs">{t.lineOfBusiness}</TableCell>
                      <TableCell className="num">{fmtMoney(t.retention, t.currency, true)}</TableCell>
                      <TableCell className="num">{fmtMoney(t.limit, t.currency, true)}</TableCell>
                      <TableCell className="text-xs">{t.leadReinsurer}<br />{t.leadSecurityRating}</TableCell>
                      <TableCell className="num">{fmtPct(t.placedPercent, 0)}</TableCell>
                      <TableCell className={cn("whitespace-nowrap text-xs", t.daysToExpiry < 60 && "font-semibold text-brand")}>{fmtDateShort(t.expiryDate)}<br />{t.daysToExpiry} days</TableCell>
                      <TableCell>
                        <StatusBadge value={t.status} />
                        <ApprovalNote status={t.boardApprovalStatus} reference={t.approvingResolutionReference} reason={t.approvalRejectionReason} />
                        {t.canProposeApproval && (
                          <Button size="sm" variant="outline" className="mt-1"
                            onClick={() => openCheck({ kind: "placement", mode: "propose", id: t.id, title: `Propose board approval of ${t.name}`, description: "Give the reference of the passed resolution (M06) that approved this placement. The company secretary then records the approval." })}>
                            <Icon name="send" className="h-4 w-4" />Propose approval
                          </Button>
                        )}
                      </TableCell>
                      {canRecord && (
                        <TableCell>
                          <Button size="sm" variant="outline" aria-label={`Edit placement ${t.name}`} onClick={() => setEditing({ kind: "placement", placement: t })}>Edit</Button>
                        </TableCell>
                      )}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            ) : <EmptyState>No active placements.</EmptyState>}
          </SectionCard>
        </>
      )}
      {recording === "kri" && (
        <RecordKriDialog onClose={() => setRecording(null)} onDone={recorded}
          kris={activeRisks.flatMap((r) => r.kris.map((k) => ({ id: k.id, label: `${r.code} · ${k.name}${k.unit ? ` (${k.unit})` : ""}` })))} />
      )}
      {recording === "capital" && (
        <RecordCapitalDialog onClose={() => setRecording(null)} onDone={recorded}
          entities={entityOptions} />
      )}
      {editing?.kind === "risk" && (
        <RiskDialog risk={editing.risk} entities={entityOptions} defaultEntityId={entityId} onClose={() => setEditing(null)} onDone={edited} />
      )}
      {editing?.kind === "kri" && <KriDialog risk={editing.risk} kri={editing.kri} onClose={() => setEditing(null)} onDone={edited} />}
      {editing?.kind === "placement" && (
        <PlacementDialog placement={editing.placement} entities={entityOptions} defaultEntityId={entityId} onClose={() => setEditing(null)} onDone={edited} />
      )}
      {check && (
        <CheckDialog key={`${check.kind}-${check.mode}-${check.id}`} mode={check.mode} title={check.title} description={check.description}
          busy={busy} error={checkError} onClose={() => setCheck(null)} onSubmit={submitCheck}
          confirmLabel={check.kind === "placement" && check.mode === "confirm" ? "Mark board-approved" : undefined} />
      )}
    </>
  );
}

function capitalSummary(c: { entity: { name: string; shortName?: string | null }; periodEnd: string; measure: string; currency: string; availableCapital: string; requiredCapital: string; ratioPercent: string; recordedBy?: { fullName: string } | null }) {
  return (
    <>
      {c.entity.shortName || c.entity.name}, period ending {fmtDateShort(c.periodEnd)} ({c.measure}):{" "}
      {fmtMoney(c.availableCapital, c.currency)} available against {fmtMoney(c.requiredCapital, c.currency)} required, ratio {fmtPct(c.ratioPercent, 0)}.
      Recorded by {c.recordedBy?.fullName ?? "—"}.
    </>
  );
}
