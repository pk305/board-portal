"use client";

import { useQuery } from "@apollo/client/react";
import Link from "next/link";

import { EmptyState, ErrorNote, PageHeader, SectionCard, Spinner, StatusBadge } from "@/components/common";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ApprovalStatusBadge } from "@/features/approvals/components";
import { ApprovalInboxDocument } from "@/features/approvals/data/__generated__/queries.generated";
import { fmtDateTime } from "@/lib/format";

const days = (n: number) => (n === 1 ? "1 working day" : `${n} working days`);

export default function ApprovalsPage() {
  const { data, loading, error } = useQuery(ApprovalInboxDocument, { fetchPolicy: "cache-and-network" });
  const inbox = data?.approvalInbox ?? [];
  const mine = data?.myApprovalRequests ?? [];

  return (
    <>
      <PageHeader kicker="Maker-checker" title="Approvals">
        Sensitive changes take effect only when a different person approves them. Items waiting more than the set number
        of working days are flagged to the Group Company Secretary.
      </PageHeader>
      <ErrorNote error={error} />
      {loading && !data ? <Spinner /> : (
        <Tabs defaultValue="inbox">
          <TabsList className="mb-4 border bg-background">
            <TabsTrigger value="inbox">Waiting for me ({inbox.length})</TabsTrigger>
            <TabsTrigger value="mine">Submitted by me</TabsTrigger>
          </TabsList>
          <TabsContent value="inbox">
            <SectionCard title="Waiting for my decision">
              {inbox.length === 0 ? <EmptyState>Nothing is waiting for you.</EmptyState> : (
                <Table>
                  <TableHeader><TableRow><TableHead>Item</TableHead><TableHead>Submitted by</TableHead><TableHead>Waiting</TableHead><TableHead /></TableRow></TableHeader>
                  <TableBody>
                    {inbox.map((i) => (
                      <TableRow key={i.key}>
                        <TableCell>
                          <Link href={i.link} className="font-semibold text-brand hover:underline">{i.title}</Link>
                          <span className="block text-xs text-muted-foreground">{i.kind}{i.boardName && ` · ${i.boardName}`}</span>
                        </TableCell>
                        <TableCell className="text-sm">{i.makerName ?? "—"}</TableCell>
                        <TableCell className="text-xs">
                          {days(i.ageWorkingDays)}
                          <span className="block text-muted-foreground">since {fmtDateTime(i.waitingSince)}</span>
                        </TableCell>
                        <TableCell>{i.escalated && <StatusBadge value="OVERDUE" label="Escalated" />}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </SectionCard>
          </TabsContent>
          <TabsContent value="mine">
            <SectionCard title="Requests I submitted">
              {mine.length === 0 ? <EmptyState>You have not submitted anything for approval.</EmptyState> : (
                <Table>
                  <TableHeader><TableRow><TableHead>Request</TableHead><TableHead>Submitted</TableHead><TableHead>Status</TableHead><TableHead>Decision</TableHead></TableRow></TableHeader>
                  <TableBody>
                    {mine.map((r) => (
                      <TableRow key={r.id}>
                        <TableCell>
                          <Link href={`/approvals/${r.id}`} className="font-semibold text-brand hover:underline">{r.actionTitle}</Link>
                          <span className="block text-xs text-muted-foreground">{r.targetLabel}{r.version > 1 && ` · version ${r.version}`}</span>
                        </TableCell>
                        <TableCell className="text-xs">
                          {fmtDateTime(r.submittedAt)}
                          {r.status === "PENDING" && <span className="block text-muted-foreground">{days(r.ageWorkingDays)}</span>}
                        </TableCell>
                        <TableCell>
                          <ApprovalStatusBadge status={r.status} label={r.statusLabel} />
                          {r.status === "PENDING" && r.escalatedAt && <span className="ms-1"><StatusBadge value="OVERDUE" label="Escalated" /></span>}
                        </TableCell>
                        <TableCell className="max-w-64 text-xs">
                          {r.checker && <span className="block">{r.checker.fullName}, {fmtDateTime(r.decidedAt)}</span>}
                          {r.decisionReason && <span className="block text-muted-foreground">{r.decisionReason}</span>}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </SectionCard>
          </TabsContent>
        </Tabs>
      )}
    </>
  );
}
