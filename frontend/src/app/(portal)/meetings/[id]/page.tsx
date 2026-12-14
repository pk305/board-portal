"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { use, useState } from "react";

import { DocumentViewer } from "@/components/DocumentViewer";
import { EmptyState, ErrorNote, Field, PageHeader, SectionCard, Spinner, StatusBadge } from "@/components/common";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import {
  PublishPackDocument, RsvpDocument, SaveMinutesDocument, SetMinutesStatusDocument, SubmitMinutesForApprovalDocument,
  UpdateMeetingStatusDocument,
} from "@/features/meetings/data/__generated__/mutations.generated";
import { ApprovalStatusBadge, ReasonDialog } from "@/features/approvals/components";
import { MeetingDetailDocument, type MeetingDetailQuery } from "@/features/meetings/data/__generated__/queries.generated";
import { getAccessToken } from "@/lib/auth/session";
import { useRuntimeConfig } from "@/lib/runtime-config/client";
import { fmtDate, fmtTime, humanize } from "@/lib/format";

import { AgendaItemControls, AgendaItemDialog, type EditableItem } from "./AgendaEditor";
import { AttendanceRecorder } from "./AttendanceRecorder";
import { NewActionItem } from "./NewActionItem";
import { UploadPaper } from "./UploadPaper";
import { Icon, type IconName } from "@/components/icons/Icon";

type Tab = "agenda" | "attendance" | "minutes" | "actions";
type Meeting = MeetingDetailQuery["meeting"];

// Workflow W2: the status changes a chair or secretary makes by hand (publication and
// minutes approval have their own steps). The server sends only the ones allowed now.
const MEETING_STEP_LABEL: Record<string, { label: string; icon: IconName }> = {
  SCHEDULED: { label: "Confirm date", icon: "calendar_month" },
  IN_PROGRESS: { label: "Open meeting", icon: "group" },
  CONCLUDED: { label: "Close meeting", icon: "check_circle" },
};

export default function MeetingDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { apiUrl } = useRuntimeConfig();
  const [tab, setTab] = useState<Tab>("agenda");
  const [viewing, setViewing] = useState<{ id: string; versionId?: string | null; title: string; allowDownload: boolean } | null>(null);
  const { data, loading, error, refetch } = useQuery(MeetingDetailDocument, { variables: { id } });
  const [rsvp] = useMutation(RsvpDocument, { onCompleted: () => refetch() });
  const [setStatus, statusState] = useMutation(UpdateMeetingStatusDocument, { onCompleted: () => refetch() });
  const [editing, setEditing] = useState<{ item?: EditableItem; parentId?: string | null } | null>(null);

  if (loading && !data) return <Spinner />;
  if (error) return <ErrorNote error={error} />;
  const m = data!.meeting;
  const canManage = m.canManage;

  async function downloadIcs() {
    const res = await fetch(`${apiUrl}/api/meetings/${m.id}/calendar.ics`, { headers: { Authorization: `Bearer ${getAccessToken()}` } });
    const url = URL.createObjectURL(await res.blob());
    Object.assign(document.createElement("a"), { href: url, download: `${m.title}.ics` }).click();
    URL.revokeObjectURL(url);
  }

  return (
    <>
      <PageHeader
        kicker={m.board.name}
        title={m.title}
        actions={
          <>
            <Button variant="outline" onClick={downloadIcs}><Icon name="calendar_add_on" className="h-4 w-4" />Add to calendar</Button>
            {m.nextStatuses.filter((s) => MEETING_STEP_LABEL[s]).map((s) => (
              <Button key={s} variant="outline" disabled={statusState.loading} onClick={() => setStatus({ variables: { id: m.id, status: s } }).catch(() => {})}>
                <Icon name={MEETING_STEP_LABEL[s].icon} className="h-4 w-4" />{MEETING_STEP_LABEL[s].label}
              </Button>
            ))}
            {m.nextStatuses.includes("CANCELLED") && (
              <CancelMeetingButton busy={statusState.loading} onConfirm={() => setStatus({ variables: { id: m.id, status: "CANCELLED" } }).catch(() => {})} />
            )}
            {m.canPublishPack && <PublishPackButton meeting={m} onDone={() => refetch()} />}
          </>
        }
      >
        <span className="flex flex-wrap items-center gap-4">
          <span>{fmtDate(m.startsAt)}, {fmtTime(m.startsAt)}–{fmtTime(m.endsAt)}</span>
          {m.location && <span className="flex items-center gap-1"><Icon name="location_on" className="h-3.5 w-3.5" />{m.location}</span>}
          {m.virtualLink && <a href={m.virtualLink} target="_blank" rel="noreferrer" className="flex items-center gap-1 text-brand"><Icon name="videocam" className="h-3.5 w-3.5" />Join online</a>}
          <StatusBadge value={m.status} />
          <StatusBadge value={m.classification} />
        </span>
      </PageHeader>
      <ErrorNote error={statusState.error} />
      {canManage && m.latePublicationReason && (
        <p className="mb-4 flex items-center gap-1.5 text-sm text-muted-foreground">
          <Icon name="info" className="h-4 w-4" />Pack published late: {m.latePublicationReason}
        </p>
      )}

      <div className="mb-6 flex flex-wrap items-center gap-3 rounded-lg border bg-panel px-4 py-3 text-sm">
        <span className="font-semibold">Will you attend?</span>
        <ToggleGroup type="single" variant="choice" size="sm" spacing={2} aria-label="Will you attend?" value={m.myRsvp ?? ""}
          onValueChange={(v) => v && rsvp({ variables: { meetingId: m.id, response: v as "ACCEPTED" | "TENTATIVE" | "DECLINED", mode: "IN_PERSON", note: "" } })}>
          {(["ACCEPTED", "TENTATIVE", "DECLINED"] as const).map((r) => (
            <ToggleGroupItem key={r} value={r}>{r === "ACCEPTED" ? "Yes" : r === "TENTATIVE" ? "Maybe" : "Send apologies"}</ToggleGroupItem>
          ))}
        </ToggleGroup>
      </div>

      <Tabs value={tab} onValueChange={(v) => setTab(v as Tab)} className="gap-4">
      <TabsList variant="line" className="w-full justify-start border-b">
        {(["agenda", "attendance", "minutes", "actions"] as Tab[]).map((t) => (
          <TabsTrigger key={t} value={t} className="flex-none px-4 font-semibold capitalize text-muted-foreground after:bg-brand data-[state=active]:text-ink">
            {t === "actions" ? "Action items" : t}
          </TabsTrigger>
        ))}
      </TabsList>

      <TabsContent value="agenda">
        <div className="space-y-3">
          {m.canEditAgenda && (
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-xs text-muted-foreground">The agenda can be changed until the board pack is published; the chair approves it with the pack.</p>
              <Button size="sm" variant="outline" onClick={() => setEditing({})}>Add agenda item</Button>
            </div>
          )}
          {canManage && !m.canEditAgenda && m.agenda.length > 0 && (
            <p className="text-xs text-muted-foreground">The agenda is fixed: it was approved with the board pack.</p>
          )}
          {m.agenda.length === 0 && <EmptyState>No agenda yet.</EmptyState>}
          {m.agenda.map((item) => (
            <SectionCard key={item.id}>
              <div className="flex items-start gap-4">
                <span className="w-8 shrink-0 text-lg font-extrabold text-brand">{item.number}</span>
                <div className="min-w-0 flex-1">
                  {m.canEditAgenda && (
                    <div className="float-right ml-2">
                      <AgendaItemControls meetingId={m.id} item={item} siblings={m.agenda} onChanged={() => refetch()}
                        onEdit={() => setEditing({ item })} onAddChild={() => setEditing({ parentId: item.id })} />
                    </div>
                  )}
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="font-bold">{item.title}</h3>
                    <StatusBadge value={item.itemType} label={humanize(item.itemType)} />
                    {item.isConfidential && <StatusBadge value="RESTRICTED" label="Confidential" />}
                  </div>
                  <p className="text-xs text-muted-foreground">{item.durationMinutes} min{item.presenter ? ` · ${item.presenter.fullName}` : ""}</p>
                  {item.description && <p className="mt-2 text-sm">{item.description}</p>}
                  <ul className="mt-3 space-y-1">
                    {item.documents.map((d) => (
                      <li key={d.id}>
                        <Button variant="link" onClick={() => setViewing({ id: d.id, versionId: d.currentVersion?.id, title: d.title, allowDownload: d.canDownload })}
                          className="h-auto p-0 font-normal text-foreground has-[>svg]:px-0">
                          <Icon name="description" className="h-4 w-4 text-muted-foreground" />{d.title}
                          {d.readByMe ? <Icon name="check_circle" className="h-3.5 w-3.5 text-ok" /> : <span className="h-2 w-2 rounded-full bg-brand" title="Unread" />}
                        </Button>
                      </li>
                    ))}
                  </ul>
                  {item.children.length > 0 && (
                    <ul className="mt-3 space-y-2 border-l pl-4">
                      {item.children.map((c) => (
                        <li key={c.id} className="flex flex-wrap items-start justify-between gap-2 text-sm">
                          <span>
                            <span className="mr-2 font-bold text-brand">{c.number}</span>{c.title}
                            {c.isConfidential && <StatusBadge value="RESTRICTED" label="Confidential" />}
                            <span className="block text-xs text-muted-foreground">
                              {humanize(c.itemType)} · {c.durationMinutes} min{c.presenter ? ` · ${c.presenter.fullName}` : ""}
                            </span>
                          </span>
                          {m.canEditAgenda && (
                            <AgendaItemControls meetingId={m.id} item={c} siblings={item.children} onChanged={() => refetch()}
                              onEdit={() => setEditing({ item: c, parentId: item.id })} />
                          )}
                        </li>
                      ))}
                    </ul>
                  )}
                  {canManage && <UploadPaper meetingId={m.id} agendaItemId={item.id} onDone={() => refetch()} />}
                </div>
              </div>
            </SectionCard>
          ))}
        </div>
      </TabsContent>

      <TabsContent value="attendance">
        {m.canRecordAttendance ? <AttendanceRecorder key={m.attendance.map((a) => `${a.user.id}:${a.attended}`).join()} meeting={m} onDone={() => refetch()} /> : (
        <SectionCard title={`Quorum ${m.board.quorumPercent}% · ${m.quorumConfirmed ? "confirmed" : "not yet confirmed"}`}>
          <Table>
            <TableHeader><TableRow><TableHead>Member</TableHead><TableHead>RSVP</TableHead><TableHead>Mode</TableHead><TableHead>Attended</TableHead><TableHead>Apology</TableHead></TableRow></TableHeader>
            <TableBody>
              {m.attendance.map((a) => (
                <TableRow key={a.id}>
                  <TableCell>{a.user.fullName}<span className="block text-xs text-muted-foreground">{a.user.title}</span></TableCell>
                  <TableCell><StatusBadge value={a.rsvp} /></TableCell>
                  <TableCell>{humanize(a.mode)}</TableCell>
                  <TableCell>{a.attended === null ? "—" : a.attended ? "Yes" : "No"}</TableCell>
                  <TableCell className="text-xs">{a.apologyNote}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          {canManage && (m.status === "DRAFT" || m.status === "SCHEDULED" || m.status === "PACK_PUBLISHED") && (
            <p className="mt-3 text-xs text-muted-foreground">Attendance is recorded once the meeting is open.</p>
          )}
        </SectionCard>
        )}
      </TabsContent>

      <TabsContent value="minutes">
        <MinutesPanel key={`${m.minutes?.version ?? 0}-${m.minutes?.status ?? ""}`} meetingId={m.id} minutes={m.minutes} canManage={canManage} onSaved={() => refetch()} />
      </TabsContent>

      <TabsContent value="actions">
        {canManage && m.status !== "CANCELLED" && <NewActionItem meeting={m} onDone={() => refetch()} />}
        {m.actionItems.length === 0 && <EmptyState>No actions recorded for this meeting.</EmptyState>}
        <Table>
          <TableHeader><TableRow><TableHead>Action</TableHead><TableHead>Owner</TableHead><TableHead>Due</TableHead><TableHead>Status</TableHead></TableRow></TableHeader>
          <TableBody>
            {m.actionItems.map((a) => (
              <TableRow key={a.id}><TableCell>{a.title}</TableCell><TableCell>{a.owner.fullName}</TableCell><TableCell>{fmtDate(a.dueDate)}</TableCell><TableCell><StatusBadge value={a.status} /></TableCell></TableRow>
            ))}
          </TableBody>
        </Table>
      </TabsContent>
      </Tabs>

      {editing && (
        <AgendaItemDialog meeting={m} item={editing.item} parentId={editing.parentId} onClose={() => setEditing(null)}
          onDone={() => { setEditing(null); refetch(); }} />
      )}
      {viewing && <DocumentViewer documentId={viewing.id} versionId={viewing.versionId} title={viewing.title} allowDownload={viewing.allowDownload} onClose={() => { setViewing(null); refetch(); }} />}
    </>
  );
}

function CancelMeetingButton({ busy, onConfirm }: { busy: boolean; onConfirm: () => void }) {
  return (
    <AlertDialog>
      <AlertDialogTrigger asChild>
        <Button variant="outline" disabled={busy}><Icon name="close" className="h-4 w-4" />Cancel meeting</Button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Cancel this meeting?</AlertDialogTitle>
          <AlertDialogDescription>Members are notified. The meeting keeps its record and papers, but can no longer be changed.</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Keep meeting</AlertDialogCancel>
          <AlertDialogAction onClick={onConfirm}>Cancel meeting</AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

/** Objective O2 / decision WD2: inside the notice period a pack is blocked, or needs a recorded reason. */
function PublishPackButton({ meeting: m, onDone }: { meeting: Meeting; onDone: () => void }) {
  const [asking, setAsking] = useState(false);
  const [reason, setReason] = useState("");
  const [publish, { loading, error, reset }] = useMutation(PublishPackDocument, { onCompleted: () => { setAsking(false); onDone(); } });
  const blocked = m.packPublicationLate && m.latePackPolicy === "BLOCK";

  if (blocked) {
    return (
      <Button variant="brand" disabled title="The meeting is inside the board pack notice period; late publication is not allowed.">
        <Icon name="send" className="h-4 w-4" />Publish board pack
      </Button>
    );
  }
  if (!m.packPublicationLate) {
    return (
      <>
        <Button variant="brand" disabled={loading} onClick={() => publish({ variables: { meetingId: m.id } }).catch(() => {})}>
          <Icon name="send" className="h-4 w-4" />Publish board pack
        </Button>
        {error && <Dialog open onOpenChange={() => reset()}><DialogContent aria-describedby={undefined}><DialogHeader><DialogTitle>Pack not published</DialogTitle></DialogHeader><ErrorNote error={error} /></DialogContent></Dialog>}
      </>
    );
  }
  return (
    <>
      <Button variant="brand" onClick={() => setAsking(true)}><Icon name="send" className="h-4 w-4" />Publish board pack</Button>
      <Dialog open={asking} onOpenChange={(o) => { if (!loading) { setAsking(o); reset(); } }}>
        <DialogContent>
          <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); publish({ variables: { meetingId: m.id, reason } }).catch(() => {}); }}>
            <DialogHeader>
              <DialogTitle className="text-lg font-extrabold">Publish the pack late</DialogTitle>
              <DialogDescription>Board packs should reach members well before the meeting. Record why this pack is being published late; the reason is kept in the audit trail.</DialogDescription>
            </DialogHeader>
            <Field label="Reason for late publication">
              <Textarea required value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g. Regulator's letter received after the notice date" />
            </Field>
            <ErrorNote error={error} />
            <DialogFooter>
              <Button type="button" variant="outline" disabled={loading} onClick={() => setAsking(false)}>Cancel</Button>
              <Button type="submit" variant="brand" disabled={loading || !reason.trim()}>{loading ? "Publishing…" : "Publish board pack"}</Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </>
  );
}

// Workflow W6. The server lists only the steps this user may take now.
function minutesStepLabel(from: string, to: string): string {
  if (to === "CHAIR_REVIEW") return "Send to chair";
  if (to === "CIRCULATED") return "Circulate to members";
  if (to === "APPROVED") return "Approve & lock";
  return from === "CIRCULATED" ? "Return for corrections" : "Return to draft";
}

function MinutesPanel({ meetingId, minutes, canManage, onSaved }: {
  meetingId: string;
  minutes: Meeting["minutes"];
  canManage: boolean;
  onSaved: () => void;
}) {
  const [content, setContent] = useState(minutes?.content ?? "");
  const [save, saveState] = useMutation(SaveMinutesDocument, { onCompleted: onSaved });
  const [setStatus, statusState] = useMutation(SetMinutesStatusDocument, { onCompleted: onSaved });
  const [routeOpen, setRouteOpen] = useState(false);
  const [submitForApproval, submitState] = useMutation(SubmitMinutesForApprovalDocument, {
    onCompleted: () => { setRouteOpen(false); onSaved(); },
  });
  const pending = minutes?.pendingApproval;
  const editable = minutes ? minutes.canEdit : canManage;

  if (!canManage) {
    return minutes
      ? <SectionCard title={`Minutes · v${minutes.version}`} action={<StatusBadge value={minutes.status} />}><div className="whitespace-pre-wrap text-sm">{minutes.content}</div></SectionCard>
      : <EmptyState>Minutes have not been circulated yet.</EmptyState>;
  }
  const people = [
    minutes?.draftedBy && `Drafted by ${minutes.draftedBy.fullName}`,
    minutes?.approvedBy && minutes.approvedAt && `Approved by ${minutes.approvedBy.fullName}, ${fmtDate(minutes.approvedAt)}`,
  ].filter(Boolean).join(" · ");
  return (
    <SectionCard title={minutes ? `Minutes · v${minutes.version}` : "Minutes"} subtitle={people || undefined} action={minutes && <StatusBadge value={minutes.status} />}>
      <Textarea aria-label="Minutes" className="h-80 font-mono text-xs" disabled={!editable} value={content} onChange={(e) => setContent(e.target.value)}
        placeholder="1. OPENING&#10;The Chair called the meeting to order at 09:00 and confirmed a quorum was present…" />
      <ErrorNote error={saveState.error ?? statusState.error} />
      {pending ? (
        <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          <ApprovalStatusBadge status="PENDING" />
          <span>
            Sent for approval by {pending.makerName} on {fmtDate(pending.submittedAt)}.{" "}
            <a className="underline" href={`/approvals/${pending.id}`}>View request</a>
          </span>
        </div>
      ) : minutes?.needsEscalatedApproval ? (
        <div className="mt-3 space-y-2 text-xs text-muted-foreground">
          <p>
            No current chair can approve these minutes, because the chair drafted or edited them or the board has no chair.
            Send them to the Group Company Secretary (or the Group CEO) for approval.
          </p>
          <Button size="sm" variant="outline" onClick={() => setRouteOpen(true)}>Send for approval</Button>
        </div>
      ) : minutes?.status === "CIRCULATED" && !minutes.nextStatuses.includes("APPROVED") && (
        <p className="mt-3 text-xs text-muted-foreground">The board chair approves the minutes once the meeting has closed; whoever drafted them cannot approve them.</p>
      )}
      <ReasonDialog
        open={routeOpen}
        title="Send minutes for approval"
        description="The Group Company Secretary, or the Group CEO, approves the minutes on the board's behalf (MC5, MC-R7)."
        busy={submitState.loading}
        error={submitState.error}
        onOpenChange={setRouteOpen}
        onSubmit={(reason) => submitForApproval({ variables: { meetingId, reason } }).catch(() => {})}
      />
      {(editable || (minutes?.nextStatuses.length ?? 0) > 0) && (
        <div className="mt-3 flex flex-wrap gap-2">
          {editable && <Button disabled={saveState.loading} onClick={() => save({ variables: { meetingId, content } }).catch(() => {})}>Save draft</Button>}
          {minutes?.nextStatuses.map((s) => (
            <Button key={s} variant={s === "APPROVED" ? "brand" : "outline"} disabled={statusState.loading}
              onClick={() => setStatus({ variables: { meetingId, status: s } }).catch(() => {})}>
              {s === "APPROVED" && <Icon name="lock" className="h-4 w-4" />}{minutesStepLabel(minutes.status, s)}
            </Button>
          ))}
        </div>
      )}
    </SectionCard>
  );
}
