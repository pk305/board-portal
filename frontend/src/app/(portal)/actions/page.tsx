"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import Link from "next/link";
import { useState } from "react";

import { EmptyState, ErrorNote, PageHeader, Spinner, StatusBadge } from "@/components/common";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { UpdateActionItemDocument } from "@/features/actions/data/__generated__/mutations.generated";
import { ActionItemsDocument } from "@/features/actions/data/__generated__/queries.generated";
import { fmtDate } from "@/lib/format";

export default function ActionsPage() {
  const [includeDone, setIncludeDone] = useState(false);
  const { data, loading, error } = useQuery(ActionItemsDocument, { variables: { includeDone } });
  const [update, updateState] = useMutation(UpdateActionItemDocument);

  return (
    <>
      <PageHeader kicker="Follow-up" title="My action items"
        actions={<Label className="flex items-center gap-2 text-sm font-normal"><Checkbox checked={includeDone} onCheckedChange={(v) => setIncludeDone(v === true)} />Show completed</Label>} />
      <ErrorNote error={error ?? updateState.error} />
      {loading && !data ? <Spinner /> : data?.myActionItems.length ? (
        <Table>
          <TableHeader><TableRow><TableHead>Action</TableHead><TableHead>Due</TableHead><TableHead>Status</TableHead><TableHead>Update</TableHead></TableRow></TableHeader>
          <TableBody>
            {data.myActionItems.map((a) => (
              <TableRow key={a.id}>
                <TableCell className="font-semibold">{a.title}<Link href={`/meetings/${a.meetingId}`} className="block text-xs font-normal text-brand">From meeting</Link></TableCell>
                <TableCell className="whitespace-nowrap">{fmtDate(a.dueDate)}</TableCell>
                <TableCell>
                  <Select value={a.status} onValueChange={(status) => update({ variables: { id: a.id, status } })}>
                    <SelectTrigger size="sm" aria-label="Status"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      {["OPEN", "IN_PROGRESS", "DONE"].map((s) => <SelectItem key={s} value={s}>{s}</SelectItem>)}
                      {a.status === "OVERDUE" && <SelectItem value="OVERDUE">OVERDUE</SelectItem>}
                    </SelectContent>
                  </Select>
                  <div className="mt-1"><StatusBadge value={a.status} /></div>
                </TableCell>
                <TableCell>
                  <Input className="h-8" defaultValue={a.updateNote} placeholder="Progress note…" aria-label="Progress note"
                    onBlur={(e) => e.target.value !== a.updateNote && update({ variables: { id: a.id, note: e.target.value } })} />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : <EmptyState>No action items assigned to you.</EmptyState>}
    </>
  );
}
