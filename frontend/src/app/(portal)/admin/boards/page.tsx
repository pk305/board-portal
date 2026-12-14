"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState, type FormEvent } from "react";

import { EmptyState, ErrorNote, Field, PageHeader, SectionCard, Spinner } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import { ApprovalStatusBadge, ReasonDialog } from "@/features/approvals/components";
import {
  AppointMemberDocument, ChangeMembershipDocument, CreateBoardDocument, CreateEntityDocument, EndMembershipDocument,
} from "@/features/boards/data/__generated__/mutations.generated";
import {
  AppointableUsersDocument, BoardDirectoryDocument, type BoardDirectoryQuery,
} from "@/features/boards/data/__generated__/queries.generated";
import { useAuth } from "@/lib/auth/AuthProvider";
import { fmtDateShort } from "@/lib/format";

type Entity = BoardDirectoryQuery["entities"][number];
type Board = Entity["boards"][number];
type Seat = Board["members"][number];
type Option = { code: string; label: string };

const POSITIONS: Option[] = [
  { code: "CHAIR", label: "Chair" },
  { code: "VICE_CHAIR", label: "Vice chair" },
  { code: "MEMBER", label: "Member" },
  { code: "SECRETARY", label: "Secretary" },
];
const positionLabel = (code: string) => POSITIONS.find((p) => p.code === code)?.label ?? code;

const MC3_NOTE = "The change takes effect only when the chair of this board or the Group Company Secretary approves it (MC3).";

type SeatDialog =
  | { kind: "appoint"; board: Board }
  | { kind: "change"; board: Board; seat: Seat }
  | { kind: "retire"; board: Board; seat: Seat };

/**
 * Entities, boards and seats (M02). Access follows seats: a user sees the boards they sit on;
 * auditors and the Group Company Secretary see every board. Seat changes are MC3 requests.
 */
export default function BoardsPage() {
  const { hasRole } = useAuth();
  const isAdmin = hasRole("SUPER_ADMIN", "COMPANY_SECRETARY");
  const { data, loading, error, refetch } = useQuery(BoardDirectoryDocument);
  const [creating, setCreating] = useState<"entity" | "board" | null>(null);
  const [seatDialog, setSeatDialog] = useState<SeatDialog | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const entities = data?.entities ?? [];
  const submitted = (what: string) => { setSeatDialog(null); setNotice(`${what} sent for approval.`); refetch(); };

  return (
    <>
      <PageHeader title="Boards & committees"
        actions={isAdmin && (
          <div className="flex gap-2">
            <Button variant="outline" onClick={() => setCreating("entity")}>New entity</Button>
            <Button variant="outline" disabled={!entities.length} onClick={() => setCreating("board")}>New board or committee</Button>
          </div>
        )}>
        <p className="text-sm text-muted-foreground">Group entities, their boards and committees, and who holds each seat</p>
      </PageHeader>
      <ErrorNote error={error} />
      {notice && <p role="status" className="mb-4 text-sm text-muted-foreground">{notice}</p>}
      {loading && !data ? <Spinner /> : entities.length === 0 ? <EmptyState>No entities recorded.</EmptyState> : (
        <div className="space-y-6">
          {entities.map((e) => (
            <SectionCard key={e.id} title={e.name}
              subtitle={[e.entityTypeLabel, e.regulator && `Regulator: ${e.regulator}`, e.licenceExpiry && `Licence expires ${fmtDateShort(e.licenceExpiry)}`].filter(Boolean).join(" · ")}>
              {e.boards.length === 0 ? (
                <p className="text-sm text-muted-foreground">No boards you can see. Board details are shown to people who hold a seat.</p>
              ) : (
                <div className="space-y-6">
                  {e.boards.map((b) => <BoardBlock key={b.id} board={b} onAction={(d) => { setNotice(null); setSeatDialog(d); }} />)}
                </div>
              )}
            </SectionCard>
          ))}
        </div>
      )}

      {creating === "entity" && (
        <CreateEntityDialog types={data?.entityTypes ?? []} entities={entities} onClose={() => setCreating(null)}
          onDone={() => { setCreating(null); setNotice("Entity created."); refetch(); }} />
      )}
      {creating === "board" && (
        <CreateBoardDialog kinds={data?.committeeKinds ?? []} entities={entities} onClose={() => setCreating(null)}
          onDone={() => {
            setCreating(null);
            setNotice("Board created. It appears here once someone holds a seat on it, or for the Group Company Secretary.");
            refetch();
          }} />
      )}
      {seatDialog?.kind === "appoint" && <AppointDialog board={seatDialog.board} onClose={() => setSeatDialog(null)} onDone={() => submitted("Appointment")} />}
      {seatDialog?.kind === "change" && <ChangeSeatDialog seat={seatDialog.seat} board={seatDialog.board} onClose={() => setSeatDialog(null)} onDone={() => submitted("Seat change")} />}
      {seatDialog?.kind === "retire" && <RetireDialog seat={seatDialog.seat} board={seatDialog.board} onClose={() => setSeatDialog(null)} onDone={() => submitted("Retirement")} />}
    </>
  );
}

function BoardBlock({ board: b, onAction }: { board: Board; onAction: (d: SeatDialog) => void }) {
  return (
    <div>
      <div className="mb-2 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="font-semibold">{b.name}{!b.isActive && <span className="ml-2 text-xs font-normal text-muted-foreground">(inactive)</span>}</h3>
          <p className="text-xs text-muted-foreground">
            {[b.kindLabel, b.parentBoard && `Committee of ${b.parentBoard.name}`, `Quorum ${b.quorumPercent}%`].filter(Boolean).join(" · ")}
          </p>
          {b.mandate && <p className="mt-1 max-w-3xl text-xs text-muted-foreground">{b.mandate}</p>}
        </div>
        {b.canProposeMemberChanges && (
          <Button size="sm" variant="outline" onClick={() => onAction({ kind: "appoint", board: b })}>
            Appoint member
          </Button>
        )}
      </div>
      {b.members.length ? (
        <Table>
          <TableHeader>
            <TableRow><TableHead>Member</TableHead><TableHead>Position</TableHead><TableHead>Vote</TableHead><TableHead>Term</TableHead><TableHead /></TableRow>
          </TableHeader>
          <TableBody>
            {b.members.map((m) => (
              <TableRow key={m.id}>
                <TableCell>{m.user.fullName}<span className="block text-xs text-muted-foreground">{m.user.email}</span></TableCell>
                <TableCell>{positionLabel(m.position)}</TableCell>
                <TableCell>{m.isVoting ? "Voting" : "Non-voting"}</TableCell>
                <TableCell className="whitespace-nowrap text-xs">
                  {fmtDateShort(m.startDate)} – {m.endDate ? fmtDateShort(m.endDate) : "open"}
                  {m.appointmentReference && <span className="block text-muted-foreground">{m.appointmentReference}</span>}
                </TableCell>
                <TableCell className="text-right">
                  {m.pendingApprovals.length > 0 ? (
                    <PendingList items={m.pendingApprovals} />
                  ) : b.canProposeMemberChanges && (
                    <div className="flex justify-end gap-1">
                      <Button size="sm" variant="ghost" onClick={() => onAction({ kind: "change", board: b, seat: m })}>Change seat</Button>
                      <Button size="sm" variant="ghost" onClick={() => onAction({ kind: "retire", board: b, seat: m })}>Retire</Button>
                    </div>
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      ) : <p className="text-sm text-muted-foreground">No current members.</p>}
      {b.pendingAppointments.length > 0 && (
        <div className="mt-2">
          <p className="mb-1 text-xs font-bold uppercase text-muted-foreground">Appointments awaiting approval</p>
          <PendingList items={b.pendingAppointments} />
        </div>
      )}
    </div>
  );
}

function PendingList({ items }: { items: Board["pendingAppointments"] }) {
  return (
    <ul className="space-y-1 text-xs text-muted-foreground">
      {items.map((p) => (
        <li key={p.id} className="flex flex-wrap items-center justify-end gap-2 text-left">
          <ApprovalStatusBadge status="PENDING" />
          <span>{p.summary || p.actionTitle} · {p.makerName}, {fmtDateShort(p.submittedAt)}</span>
          <a className="underline" href={`/approvals/${p.id}`}>View</a>
        </li>
      ))}
    </ul>
  );
}

function PositionSelect({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  return (
    <Select value={value} onValueChange={onChange}>
      <SelectTrigger aria-label="Position"><SelectValue /></SelectTrigger>
      <SelectContent>{POSITIONS.map((p) => <SelectItem key={p.code} value={p.code}>{p.label}</SelectItem>)}</SelectContent>
    </Select>
  );
}

function VotingSwitch({ checked, onChange }: { checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <label className="flex items-center gap-2 text-sm">
      <Switch checked={checked} onCheckedChange={onChange} />Voting member
    </label>
  );
}

function AppointDialog({ board, onClose, onDone }: { board: Board; onClose: () => void; onDone: () => void }) {
  const users = useQuery(AppointableUsersDocument);
  const seated = new Set(board.members.map((m) => m.user.id));
  const candidates = (users.data?.users ?? []).filter((u) => !seated.has(u.id));
  const [form, setForm] = useState({ userId: "", position: "MEMBER", isVoting: true, startDate: "", appointmentReference: "" });
  const [appoint, state] = useMutation(AppointMemberDocument, { onCompleted: onDone });
  return (
    <ReasonDialog open title={`Appoint a member to ${board.name}`} description={MC3_NOTE} busy={state.loading}
      error={state.error ?? users.error} canSubmit={!!form.userId} onOpenChange={(o) => !o && onClose()}
      onSubmit={(reason) => appoint({
        variables: { boardId: board.id, reason, ...form, startDate: form.startDate || null },
      }).catch(() => {})}
      extra={(
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Person" className="sm:col-span-2">
            <Select value={form.userId} onValueChange={(v) => setForm({ ...form, userId: v })}>
              <SelectTrigger aria-label="Person"><SelectValue placeholder={users.loading ? "Loading…" : "Choose a person"} /></SelectTrigger>
              <SelectContent>{candidates.map((u) => <SelectItem key={u.id} value={u.id}>{u.fullName} ({u.email})</SelectItem>)}</SelectContent>
            </Select>
          </Field>
          <Field label="Position"><PositionSelect value={form.position} onChange={(v) => setForm({ ...form, position: v })} /></Field>
          <Field label="Starts on"><Input type="date" value={form.startDate} onChange={(e) => setForm({ ...form, startDate: e.target.value })} /></Field>
          <Field label="Appointment reference" className="sm:col-span-2">
            <Input placeholder="Resolution or regulator approval reference" value={form.appointmentReference}
              onChange={(e) => setForm({ ...form, appointmentReference: e.target.value })} />
          </Field>
          <VotingSwitch checked={form.isVoting} onChange={(v) => setForm({ ...form, isVoting: v })} />
        </div>
      )} />
  );
}

function ChangeSeatDialog({ board, seat, onClose, onDone }: { board: Board; seat: Seat; onClose: () => void; onDone: () => void }) {
  const [form, setForm] = useState({ position: seat.position as string, isVoting: seat.isVoting, effectiveDate: "" });
  const [change, state] = useMutation(ChangeMembershipDocument, { onCompleted: onDone });
  const changed = form.position !== seat.position || form.isVoting !== seat.isVoting;
  return (
    <ReasonDialog open title={`Change ${seat.user.fullName}'s seat on ${board.name}`} description={MC3_NOTE} busy={state.loading}
      error={state.error} canSubmit={changed} onOpenChange={(o) => !o && onClose()}
      onSubmit={(reason) => change({
        variables: { membershipId: seat.id, reason, position: form.position, isVoting: form.isVoting, effectiveDate: form.effectiveDate || null },
      }).catch(() => {})}
      extra={(
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Position"><PositionSelect value={form.position} onChange={(v) => setForm({ ...form, position: v })} /></Field>
          <Field label="Effective from"><Input type="date" value={form.effectiveDate} onChange={(e) => setForm({ ...form, effectiveDate: e.target.value })} /></Field>
          <VotingSwitch checked={form.isVoting} onChange={(v) => setForm({ ...form, isVoting: v })} />
        </div>
      )} />
  );
}

function RetireDialog({ board, seat, onClose, onDone }: { board: Board; seat: Seat; onClose: () => void; onDone: () => void }) {
  const [endDate, setEndDate] = useState("");
  const [retire, state] = useMutation(EndMembershipDocument, { onCompleted: onDone });
  return (
    <ReasonDialog open title={`Retire ${seat.user.fullName} from ${board.name}`} description={MC3_NOTE} busy={state.loading}
      error={state.error} onOpenChange={(o) => !o && onClose()}
      onSubmit={(reason) => retire({ variables: { membershipId: seat.id, reason, endDate: endDate || null } }).catch(() => {})}
      extra={<Field label="Term ends on (blank: today)"><Input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} /></Field>} />
  );
}

function CreateEntityDialog({ types, entities, onClose, onDone }: { types: Option[]; entities: Entity[]; onClose: () => void; onDone: () => void }) {
  const NONE = "__none";
  const [form, setForm] = useState({
    name: "", shortName: "", entityType: types[0]?.code ?? "", registrationNumber: "", country: "KE",
    reportingCurrency: "KES", regulator: "", licenceNumber: "", licenceExpiry: "", parentId: NONE,
  });
  const [create, state] = useMutation(CreateEntityDocument, { onCompleted: onDone });
  const set = (k: keyof typeof form) => (e: { target: { value: string } }) => setForm({ ...form, [k]: e.target.value });
  function submit(e: FormEvent) {
    e.preventDefault();
    const { parentId, licenceExpiry, ...rest } = form;
    void create({ variables: { data: { ...rest, parentId: parentId === NONE ? null : parentId, licenceExpiry: licenceExpiry || null } } }).catch(() => {});
  }
  return (
    <Dialog open onOpenChange={(o) => !o && !state.loading && onClose()}>
      <DialogContent>
        <form onSubmit={submit} className="space-y-4">
          <DialogHeader>
            <DialogTitle>New entity</DialogTitle>
            <DialogDescription>A company in the group. Entity types are maintained in System settings.</DialogDescription>
          </DialogHeader>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Legal name" className="sm:col-span-2"><Input required value={form.name} onChange={set("name")} /></Field>
            <Field label="Short name"><Input value={form.shortName} onChange={set("shortName")} /></Field>
            <Field label="Type">
              <Select value={form.entityType} onValueChange={(v) => setForm({ ...form, entityType: v })}>
                <SelectTrigger aria-label="Type"><SelectValue placeholder="Choose a type" /></SelectTrigger>
                <SelectContent>{types.map((t) => <SelectItem key={t.code} value={t.code}>{t.label}</SelectItem>)}</SelectContent>
              </Select>
            </Field>
            <Field label="Parent entity">
              <Select value={form.parentId} onValueChange={(v) => setForm({ ...form, parentId: v })}>
                <SelectTrigger aria-label="Parent entity"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value={NONE}>None</SelectItem>
                  {entities.map((x) => <SelectItem key={x.id} value={x.id}>{x.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </Field>
            <Field label="Registration number"><Input value={form.registrationNumber} onChange={set("registrationNumber")} /></Field>
            <Field label="Country (ISO 3166-1)"><Input required maxLength={2} value={form.country} onChange={set("country")} /></Field>
            <Field label="Reporting currency (ISO 4217)"><Input required maxLength={3} value={form.reportingCurrency} onChange={set("reportingCurrency")} /></Field>
            <Field label="Regulator"><Input placeholder="e.g. IRA Kenya" value={form.regulator} onChange={set("regulator")} /></Field>
            <Field label="Licence number"><Input value={form.licenceNumber} onChange={set("licenceNumber")} /></Field>
            <Field label="Licence expiry"><Input type="date" value={form.licenceExpiry} onChange={set("licenceExpiry")} /></Field>
          </div>
          <ErrorNote error={state.error} />
          <DialogFooter>
            <Button type="button" variant="outline" disabled={state.loading} onClick={onClose}>Cancel</Button>
            <Button type="submit" disabled={state.loading || !form.entityType}>Create entity</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function CreateBoardDialog({ kinds, entities, onClose, onDone }: { kinds: Option[]; entities: Entity[]; onClose: () => void; onDone: () => void }) {
  const NONE = "__none";
  const [form, setForm] = useState({
    entityId: entities[0]?.id ?? "", name: "", kind: kinds[0]?.code ?? "", parentBoardId: NONE, mandate: "", quorumPercent: 50,
  });
  const [create, state] = useMutation(CreateBoardDocument, { onCompleted: onDone });
  const parents = entities.find((x) => x.id === form.entityId)?.boards ?? [];
  function submit(e: FormEvent) {
    e.preventDefault();
    const { parentBoardId, ...rest } = form;
    void create({ variables: { data: { ...rest, parentBoardId: parentBoardId === NONE ? null : parentBoardId } } }).catch(() => {});
  }
  return (
    <Dialog open onOpenChange={(o) => !o && !state.loading && onClose()}>
      <DialogContent>
        <form onSubmit={submit} className="space-y-4">
          <DialogHeader>
            <DialogTitle>New board or committee</DialogTitle>
            <DialogDescription>Members are added afterwards by appointment, each checked under MC3.</DialogDescription>
          </DialogHeader>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Entity" className="sm:col-span-2">
              <Select value={form.entityId} onValueChange={(v) => setForm({ ...form, entityId: v, parentBoardId: NONE })}>
                <SelectTrigger aria-label="Entity"><SelectValue /></SelectTrigger>
                <SelectContent>{entities.map((x) => <SelectItem key={x.id} value={x.id}>{x.name}</SelectItem>)}</SelectContent>
              </Select>
            </Field>
            <Field label="Name" className="sm:col-span-2"><Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
            <Field label="Kind">
              <Select value={form.kind} onValueChange={(v) => setForm({ ...form, kind: v })}>
                <SelectTrigger aria-label="Kind"><SelectValue placeholder="Choose a kind" /></SelectTrigger>
                <SelectContent>{kinds.map((k) => <SelectItem key={k.code} value={k.code}>{k.label}</SelectItem>)}</SelectContent>
              </Select>
            </Field>
            <Field label="Committee of">
              <Select value={form.parentBoardId} onValueChange={(v) => setForm({ ...form, parentBoardId: v })}>
                <SelectTrigger aria-label="Committee of"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value={NONE}>None (a main board)</SelectItem>
                  {parents.map((b) => <SelectItem key={b.id} value={b.id}>{b.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </Field>
            <Field label="Quorum (%)">
              <Input required type="number" min={1} max={100} value={form.quorumPercent}
                onChange={(e) => setForm({ ...form, quorumPercent: e.target.valueAsNumber })} />
            </Field>
            <Field label="Mandate (terms of reference summary)" className="sm:col-span-2">
              <Textarea rows={3} value={form.mandate} onChange={(e) => setForm({ ...form, mandate: e.target.value })} />
            </Field>
          </div>
          <ErrorNote error={state.error} />
          <DialogFooter>
            <Button type="button" variant="outline" disabled={state.loading} onClick={onClose}>Cancel</Button>
            <Button type="submit" disabled={state.loading || !form.entityId || !form.kind}>Create</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
