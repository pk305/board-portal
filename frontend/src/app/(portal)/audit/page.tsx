"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState } from "react";

import { ErrorNote, PageHeader, Spinner } from "@/components/common";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { RecheckAuditChainDocument } from "@/features/audit/data/__generated__/mutations.generated";
import { AuditLogsDocument } from "@/features/audit/data/__generated__/queries.generated";
import { useAuth } from "@/lib/auth/AuthProvider";
import { fmtDateTime } from "@/lib/format";
import { cn } from "@/lib/utils";
import { Icon } from "@/components/icons/Icon";

const PAGE = 50;

/** A yyyy-mm-dd date input as the start (or end) of that day in local time, as ISO. */
const dayBound = (day: string, end = false) => (day ? new Date(`${day}T${end ? "23:59:59.999" : "00:00:00"}`).toISOString() : null);

export default function AuditPage() {
  const [actor, setActor] = useState("");
  const [action, setAction] = useState("");
  const [objectType, setObjectType] = useState("");
  const [objectId, setObjectId] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [offset, setOffset] = useState(0);
  const { hasRole } = useAuth();
  const { data, loading, error } = useQuery(AuditLogsDocument, {
    variables: {
      actorEmail: actor || null, action: action || null, objectType: objectType || null, objectId: objectId.trim() || null,
      dateFrom: dayBound(dateFrom), dateTo: dayBound(dateTo, true), offset, limit: PAGE,
    },
  });
  const [recheck, recheckState] = useMutation(RecheckAuditChainDocument, { refetchQueries: [AuditLogsDocument] });
  const chain = recheckState.data?.recheckAuditChain ?? data?.auditChainStatus;
  /** Changing any filter goes back to the first page. */
  const filter = (setter: (v: string) => void) => (v: string) => { setter(v); setOffset(0); };
  const page = data?.auditLogs.pageInfo;

  return (
    <>
      <PageHeader kicker="Administration" title="Audit trail">Append-only, SHA-256 hash-chained record of every sign-in, view, vote and change.</PageHeader>
      {chain && (
        <Alert variant={chain.ok ? "default" : "destructive"} className={cn("mb-4 bg-panel", !chain.ok && "text-crit")}>
          {chain.ok ? <Icon name="verified_user" className="text-ok" /> : <Icon name="gpp_maybe" />}
          <AlertDescription className="flex flex-wrap items-center gap-2 text-current">
            {chain.ok ? "Integrity verified — the hash chain is unbroken." : `Integrity failure at record ${chain.firstBrokenId}. Escalate to the ISMS owner.`}
            <span className="ml-auto text-xs text-muted-foreground">
              {chain.recordsChecked.toLocaleString()} records checked {chain.scheduled ? "by the nightly job" : "on request"}, {fmtDateTime(chain.checkedAt)}
            </span>
            {hasRole("SUPER_ADMIN", "AUDITOR") && (
              <Button size="sm" variant="outline" disabled={recheckState.loading} onClick={() => recheck()}>
                {recheckState.loading ? "Checking…" : "Check now"}
              </Button>
            )}
          </AlertDescription>
        </Alert>
      )}
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <Input className="w-56" aria-label="Filter by user email" placeholder="User email" value={actor} onChange={(e) => filter(setActor)(e.target.value)} />
        <Input className="w-48" aria-label="Filter by action" placeholder="Action, e.g. VOTE_CAST" value={action} onChange={(e) => filter(setAction)(e.target.value.toUpperCase())} />
        <Input className="w-40" aria-label="Filter by object type" placeholder="Object type" value={objectType} onChange={(e) => filter(setObjectType)(e.target.value)} />
        <Input className="w-32" aria-label="Filter by object ID" placeholder="Object ID" value={objectId} onChange={(e) => filter(setObjectId)(e.target.value)} />
        <label className="grid gap-1 text-xs font-semibold text-muted-foreground">From
          <Input type="date" className="w-40" value={dateFrom} max={dateTo || undefined} onChange={(e) => filter(setDateFrom)(e.target.value)} />
        </label>
        <label className="grid gap-1 text-xs font-semibold text-muted-foreground">To
          <Input type="date" className="w-40" value={dateTo} min={dateFrom || undefined} onChange={(e) => filter(setDateTo)(e.target.value)} />
        </label>
      </div>
      <ErrorNote error={error ?? recheckState.error} />
      {loading && !data ? <Spinner /> : (
        <>
          <Table>
            <TableHeader><TableRow><TableHead>#</TableHead><TableHead>When</TableHead><TableHead>User</TableHead><TableHead>Action</TableHead><TableHead>Object</TableHead><TableHead>IP</TableHead><TableHead>Hash</TableHead></TableRow></TableHeader>
            <TableBody>
              {data?.auditLogs.items.map((l) => (
                <TableRow key={l.id}>
                  <TableCell className="num text-xs text-muted-foreground">{l.id}</TableCell>
                  <TableCell className="whitespace-nowrap text-xs">{fmtDateTime(l.at)}</TableCell>
                  <TableCell className="text-xs">{l.actorEmail || "system"}</TableCell>
                  <TableCell className="text-xs font-semibold">{l.action}</TableCell>
                  <TableCell className="text-xs">{l.objectType}{l.objectId && <span className="text-muted-foreground"> #{l.objectId}</span>} {l.objectRepr && <span className="text-muted-foreground">· {l.objectRepr}</span>}</TableCell>
                  <TableCell className="text-xs">{l.ipAddress}</TableCell>
                  <TableCell className="font-mono text-[10px] text-muted-foreground">{l.hash.slice(0, 12)}…</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          {page && (
            <div className="mt-3 flex items-center justify-between text-sm">
              <span className="text-muted-foreground">{page.offset + 1}–{Math.min(page.offset + PAGE, page.total)} of {page.total}</span>
              <div className="flex gap-2">
                <Button variant="outline" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))}>Previous</Button>
                <Button variant="outline" disabled={offset + PAGE >= page.total} onClick={() => setOffset(offset + PAGE)}>Next</Button>
              </div>
            </div>
          )}
        </>
      )}
    </>
  );
}
