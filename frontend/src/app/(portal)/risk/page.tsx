"use client";

import { useQuery } from "@apollo/client/react";
import { useState } from "react";

import { EmptyState, ErrorNote, PageHeader, SectionCard, Spinner, StatTile, StatusBadge } from "@/components/common";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { RiskOverviewDocument } from "@/features/risk/data/__generated__/queries.generated";
import { useHashScroll } from "@/hooks/use-hash-scroll";
import { fmtDateShort, fmtMoney, fmtPct, humanize } from "@/lib/format";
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

export default function RiskPage() {
  const [entityId, setEntityId] = useState<string | null>(null);
  const { data, loading, error } = useQuery(RiskOverviewDocument, { variables: { entityId } });
  useHashScroll(!!data);
  // Latest position per entity (positions arrive newest first).
  const latestByEntity = new Map<string, NonNullable<typeof data>["capitalPositions"][number]>();
  for (const c of data?.capitalPositions ?? []) if (!latestByEntity.has(c.entity.id)) latestByEntity.set(c.entity.id, c);
  const belowMinimum = [...latestByEntity.values()].filter((c) => !c.compliant).length;
  const critical = data?.risks.filter((r) => r.rating === "CRITICAL" || r.rating === "HIGH").length ?? 0;
  const redKris = data?.risks.flatMap((r) => r.kris).filter((k) => k.latestRag === "RED").length ?? 0;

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
              hint={`Latest period, ${latestByEntity.size} reporting ${latestByEntity.size === 1 ? "entity" : "entities"}`}
              tone={belowMinimum ? "alert" : "default"} />
            <StatTile label="High / critical risks" value={critical} tone={critical ? "alert" : "default"} />
            <StatTile label="Red KRIs" value={redKris} tone={redKris ? "alert" : "default"} />
            <StatTile label="Active placements" value={data?.reinsurancePlacements.length ?? 0} />
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-3">
            <SectionCard title="Residual risk heat map"><Heatmap cells={data?.riskHeatmap ?? []} /></SectionCard>
            <SectionCard id="capital" title="Capital position" subtitle="Available capital against each entity's regulatory requirement" className="lg:col-span-2">
              {data?.capitalPositions.length ? (
                <Table>
                  <TableHeader><TableRow><TableHead>Period</TableHead><TableHead>Entity</TableHead><TableHead className="num">Available</TableHead><TableHead className="num">Required</TableHead><TableHead className="num">Ratio</TableHead><TableHead /></TableRow></TableHeader>
                  <TableBody>
                    {data.capitalPositions.map((c) => (
                      <TableRow key={c.id}>
                        <TableCell>{fmtDateShort(c.periodEnd)}</TableCell>
                        <TableCell>{c.entity.shortName || c.entity.name}<span className="block text-xs text-muted-foreground">{c.measure}</span></TableCell>
                        <TableCell className="num">{fmtMoney(c.availableCapital, c.currency, true)}</TableCell>
                        <TableCell className="num">{fmtMoney(c.requiredCapital, c.currency, true)}</TableCell>
                        <TableCell className="num font-semibold">{fmtPct(c.ratioPercent, 0)}</TableCell>
                        <TableCell><StatusBadge value={c.compliant ? "GREEN" : "RED"} label={c.compliant ? "Compliant" : `Below ${fmtPct(c.minimumRatioPercent, 0)}`} /></TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              ) : <EmptyState>No capital positions recorded.</EmptyState>}
            </SectionCard>
          </div>

          <SectionCard id="register" title="Risk register" className="mt-6">
            <Table>
              <TableHeader><TableRow><TableHead>Code</TableHead><TableHead>Risk</TableHead><TableHead>Category</TableHead><TableHead className="num">Inherent</TableHead><TableHead className="num">Residual</TableHead><TableHead>Rating</TableHead><TableHead>Treatment</TableHead><TableHead>KRIs</TableHead><TableHead>Owner</TableHead></TableRow></TableHeader>
              <TableBody>
                {data?.risks.map((r) => (
                  <TableRow key={r.id}>
                    <TableCell className="font-semibold">{r.code}</TableCell>
                    <TableCell>{r.title}</TableCell>
                    <TableCell className="text-xs">{humanize(r.category)}</TableCell>
                    <TableCell className="num">{r.inherentScore}</TableCell>
                    <TableCell className="num font-semibold">{r.residualScore}</TableCell>
                    <TableCell><StatusBadge value={r.rating} /></TableCell>
                    <TableCell className="text-xs">{humanize(r.treatment)}</TableCell>
                    <TableCell className="text-xs">{r.kris.map((k) => (
                      <div key={k.id} className="flex items-center gap-1">{k.name}: <strong>{k.readings[0]?.value}{k.unit}</strong> <StatusBadge value={k.latestRag} /></div>
                    ))}</TableCell>
                    <TableCell className="text-xs">{r.owner?.fullName}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </SectionCard>

          <SectionCard id="reinsurance" title="Reinsurance placements" subtitle="Arranged for clients by the reinsurance broker" className="mt-6">
            {data?.reinsurancePlacements.length ? (
              <Table>
                <TableHeader><TableRow><TableHead>Placement</TableHead><TableHead>Client</TableHead><TableHead>Type</TableHead><TableHead>Line</TableHead><TableHead className="num">Retention</TableHead><TableHead className="num">Limit</TableHead><TableHead>Lead / rating</TableHead><TableHead className="num">Placed</TableHead><TableHead>Expiry</TableHead><TableHead>Status</TableHead></TableRow></TableHeader>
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
                      <TableCell><StatusBadge value={t.status} /></TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            ) : <EmptyState>No active placements.</EmptyState>}
          </SectionCard>
        </>
      )}
    </>
  );
}
