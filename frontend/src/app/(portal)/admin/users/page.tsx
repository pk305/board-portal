"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import Link from "next/link";
import { useState, type FormEvent } from "react";

import { ErrorNote, Field, PageHeader, SectionCard, Spinner, StatusBadge } from "@/components/common";
import { Icon } from "@/components/icons/Icon";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import {
  ChangeUserRoleDocument,
  CreateUserDocument,
  DeactivateUserDocument,
  EndDesignationDocument,
  GrantDesignationDocument,
  ReactivateUserDocument,
  ResetUserMfaDocument,
  ResetUserPasswordDocument,
  UnlockUserDocument,
} from "@/features/admin/data/__generated__/mutations.generated";
import { UsersDocument, type UsersQuery } from "@/features/admin/data/__generated__/queries.generated";
import { ReasonDialog } from "@/features/approvals/components";
import { MyBoardsDocument } from "@/features/meetings/data/__generated__/queries.generated";
import { useAuth } from "@/lib/auth/AuthProvider";
import { fmtDateTime, humanize } from "@/lib/format";

const ROLES = ["DIRECTOR", "CHAIR", "COMPANY_SECRETARY", "EXECUTIVE", "AUDITOR", "OBSERVER", "SUPER_ADMIN"];

type User = UsersQuery["users"][number];
type Pending =
  | { kind: "role"; user: User; role: string }
  | { kind: "deactivate" | "reactivate" | "password" | "mfa" | "unlock"; user: User }
  | { kind: "grant" | "end"; user: User; code: string };

const TITLES: Record<Pending["kind"], string> = {
  role: "Change role",
  deactivate: "Deactivate account",
  reactivate: "Reactivate account",
  password: "Reset password",
  mfa: "Reset two-step verification",
  unlock: "Unlock account",
  grant: "Grant a checker designation",
  end: "End a checker designation",
};

export default function AdminUsersPage() {
  const users = useQuery(UsersDocument, { variables: { activeOnly: false } });
  const boards = useQuery(MyBoardsDocument);
  const { me, hasRole } = useAuth();
  const isSuperAdmin = hasRole("SUPER_ADMIN");
  const options = users.data?.designationOptions ?? [];
  const labelOf = (code: string) => options.find((o) => o.value === code)?.label ?? humanize(code);

  const [pending, setPending] = useState<Pending | null>(null);
  const [submitted, setSubmitted] = useState<{ id: string; title: string; target: string } | null>(null);
  const done = (r?: { id: string; actionTitle: string; targetLabel: string }) => {
    setPending(null);
    if (r) setSubmitted({ id: r.id, title: r.actionTitle, target: r.targetLabel });
    users.refetch();
  };
  const [changeRole, roleState] = useMutation(ChangeUserRoleDocument, { onCompleted: (d) => done(d.changeUserRole) });
  const [deactivate, deactivateState] = useMutation(DeactivateUserDocument, { onCompleted: () => done() });
  const [reactivate, reactivateState] = useMutation(ReactivateUserDocument, { onCompleted: (d) => done(d.reactivateUser) });
  const [resetPassword, resetState] = useMutation(ResetUserPasswordDocument, { onCompleted: (d) => done(d.resetUserPassword) });
  const [resetMfa, mfaState] = useMutation(ResetUserMfaDocument, { onCompleted: (d) => done(d.resetUserMfa) });
  const [unlock, unlockState] = useMutation(UnlockUserDocument, { onCompleted: (d) => done(d.unlockUser) });
  const [grant, grantState] = useMutation(GrantDesignationDocument, { onCompleted: (d) => done(d.grantDesignation) });
  const [end, endState] = useMutation(EndDesignationDocument, { onCompleted: (d) => done(d.endDesignation) });
  const states = { role: roleState, deactivate: deactivateState, reactivate: reactivateState, password: resetState, mfa: mfaState, unlock: unlockState, grant: grantState, end: endState };

  const blank = { email: "", firstName: "", lastName: "", role: "DIRECTOR", directorType: "INED", title: "" };
  const [form, setForm] = useState(blank);
  const [createReason, setCreateReason] = useState("");
  const [create, createState] = useMutation(CreateUserDocument, {
    onCompleted: (d) => { done(d.createUser); setForm(blank); setCreateReason(""); },
  });

  function submitCreate(e: FormEvent) {
    e.preventDefault();
    create({ variables: { data: form, reason: createReason.trim() } });
  }

  function runPending(reason: string) {
    if (!pending) return;
    const userId = pending.user.id;
    switch (pending.kind) {
      case "role": return changeRole({ variables: { userId, role: pending.role, reason } });
      case "deactivate": return deactivate({ variables: { userId, reason } });
      case "reactivate": return reactivate({ variables: { userId, reason } });
      case "password": return resetPassword({ variables: { userId, reason } });
      case "mfa": return resetMfa({ variables: { userId, reason } });
      case "unlock": return unlock({ variables: { userId, reason } });
      case "grant": return grant({ variables: { userId, code: pending.code, reason } });
      case "end": return end({ variables: { userId, code: pending.code, reason } });
    }
  }

  const describe = (p: Pending) => {
    const name = p.user.fullName;
    switch (p.kind) {
      case "role": return `${name}: ${humanize(p.user.role)} to ${humanize(p.role)}.${p.role === "SUPER_ADMIN" || p.role === "COMPANY_SECRETARY" ? " This is a privileged role." : ""} A second administrator must approve it.`;
      case "deactivate": return `${name} is signed out everywhere at once. Removing access does not wait for approval; reactivating it does.`;
      case "password": return `On approval, the checker is shown a one-time password for ${name} once, to pass on in person or by phone. Their current password and sessions stop working.`;
      case "mfa": return `On approval, ${name} enrols an authenticator again at next sign-in.`;
      case "grant": case "end": return `${name}. Designations decide who checks maker-checker actions, so a second system administrator approves this.`;
      default: return `${name}. A second administrator must approve it.`;
    }
  };

  const link = "h-auto p-0 text-brand";

  return (
    <>
      <PageHeader kicker="Administration" title="Users, boards & access">
        Account changes are held for a second administrator&apos;s approval (maker-checker). Deactivating a leaver is
        immediate: all sessions are revoked.
      </PageHeader>
      <div className="grid gap-6 lg:grid-cols-3">
        <SectionCard title="Portal users" className="lg:col-span-2">
          <ErrorNote error={users.error} />
          {submitted && (
            <Alert className="mb-4">
              <Icon name="pending_actions" />
              <AlertDescription className="block text-foreground">
                Submitted for approval: <strong>{submitted.title}</strong> ({submitted.target}). Nothing changes until a
                second administrator approves it. <Link className="font-semibold text-brand hover:underline" href={`/approvals/${submitted.id}`}>View request</Link>
                <Button size="xs" variant="outline" className="ms-2" onClick={() => setSubmitted(null)}>Dismiss</Button>
              </AlertDescription>
            </Alert>
          )}
          {users.loading && !users.data ? <Spinner /> : (
            <Table>
              <TableHeader><TableRow><TableHead>Name</TableHead><TableHead>Role</TableHead><TableHead>Designations</TableHead><TableHead>MFA</TableHead><TableHead>Status</TableHead><TableHead>Actions</TableHead></TableRow></TableHeader>
              <TableBody>
                {users.data?.users.map((u) => {
                  const self = u.id === me?.id;
                  const mayAdminister = !self && (u.role !== "SUPER_ADMIN" || isSuperAdmin);
                  const ungranted = options.filter((o) => !u.designations.includes(o.value));
                  return (
                    <TableRow key={u.id} className="align-top">
                      <TableCell className="font-semibold">
                        {u.fullName}
                        <span className="block text-xs font-normal text-muted-foreground">{u.email}</span>
                        <span className="block text-xs font-normal text-muted-foreground">Last sign-in {fmtDateTime(u.lastLogin)}</span>
                      </TableCell>
                      <TableCell className="text-xs">
                        {!mayAdminister ? humanize(u.role) : (
                          <Select value={u.role} onValueChange={(v) => setPending({ kind: "role", user: u, role: v })}>
                            <SelectTrigger size="sm" className="h-7 text-xs" aria-label={`Role of ${u.fullName}`}><SelectValue /></SelectTrigger>
                            <SelectContent>
                              {ROLES.filter((r) => r !== "SUPER_ADMIN" || isSuperAdmin).map((r) => <SelectItem key={r} value={r}>{humanize(r)}</SelectItem>)}
                            </SelectContent>
                          </Select>
                        )}
                        {u.directorType !== "NA" && ` · ${u.directorType}`}
                      </TableCell>
                      <TableCell className="text-xs">
                        <ul className="space-y-1">
                          {u.designations.map((code) => (
                            <li key={code}>
                              {labelOf(code)}
                              {!self && <Button variant="link" size="xs" className={`${link} ms-1`} onClick={() => setPending({ kind: "end", user: u, code })}>End</Button>}
                            </li>
                          ))}
                        </ul>
                        {!self && u.isActive && ungranted.length > 0 && (
                          <Button variant="link" size="xs" className={link} onClick={() => setPending({ kind: "grant", user: u, code: ungranted[0].value })}>Grant…</Button>
                        )}
                      </TableCell>
                      <TableCell><StatusBadge value={u.mfaEnabled ? "GREEN" : "AMBER"} label={u.mfaEnabled ? "On" : "Not set"} /></TableCell>
                      <TableCell>
                        <div className="flex flex-wrap gap-1">
                          <StatusBadge value={u.isActive ? "APPROVED" : "CANCELLED"} label={u.isActive ? "Active" : "Disabled"} />
                          {u.isLocked && <StatusBadge value="RED" label="Locked" />}
                          {u.mustChangePassword && <StatusBadge value="AMBER" label="Must change password" />}
                        </div>
                        {u.pendingApprovals.map((p) => (
                          <Link key={p.id} href={`/approvals/${p.id}`} className="mt-1 block text-xs hover:underline" title={`${p.summary} · submitted by ${p.makerName}`}>
                            <StatusBadge value="PENDING" label="Awaiting approval" /> <span className="text-muted-foreground">{p.actionTitle}</span>
                          </Link>
                        ))}
                      </TableCell>
                      <TableCell>
                        {mayAdminister && (
                          <div className="flex flex-col items-start gap-1">
                            {u.isActive ? (
                              <Button variant="link" size="xs" className={`${link} font-semibold`} onClick={() => setPending({ kind: "deactivate", user: u })}>Deactivate</Button>
                            ) : (
                              <Button variant="link" size="xs" className={`${link} font-semibold`} onClick={() => setPending({ kind: "reactivate", user: u })}>Reactivate…</Button>
                            )}
                            <Button variant="link" size="xs" className={link} onClick={() => setPending({ kind: "password", user: u })}>Reset password…</Button>
                            {u.mfaEnabled && <Button variant="link" size="xs" className={link} onClick={() => setPending({ kind: "mfa", user: u })}>Reset MFA…</Button>}
                            {u.isLocked && <Button variant="link" size="xs" className={link} onClick={() => setPending({ kind: "unlock", user: u })}>Unlock…</Button>}
                          </div>
                        )}
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          )}
        </SectionCard>

        <div className="space-y-6">
          <SectionCard title="Invite a user" subtitle="A second administrator approves the new account and is shown its one-time password.">
            <form onSubmit={submitCreate} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <Field label="First name"><Input required value={form.firstName} onChange={(e) => setForm({ ...form, firstName: e.target.value })} /></Field>
                <Field label="Last name"><Input required value={form.lastName} onChange={(e) => setForm({ ...form, lastName: e.target.value })} /></Field>
              </div>
              <Field label="Email"><Input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
              <Field label="Job title"><Input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
              <div className="grid grid-cols-2 gap-3">
                <Field label="Role">
                  <Select value={form.role} onValueChange={(v) => setForm({ ...form, role: v })}>
                    <SelectTrigger className="w-full"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      {ROLES.filter((r) => r !== "SUPER_ADMIN" || isSuperAdmin).map((r) => <SelectItem key={r} value={r}>{humanize(r)}</SelectItem>)}
                    </SelectContent>
                  </Select>
                </Field>
                <Field label="Director type">
                  <Select value={form.directorType} onValueChange={(v) => setForm({ ...form, directorType: v })}>
                    <SelectTrigger className="w-full"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="INED">Independent NED</SelectItem><SelectItem value="NED">Non-executive</SelectItem><SelectItem value="ED">Executive</SelectItem><SelectItem value="NA">Not a director</SelectItem>
                    </SelectContent>
                  </Select>
                </Field>
              </div>
              <Field label="Reason (the checker sees this)">
                <Textarea required rows={2} value={createReason} onChange={(e) => setCreateReason(e.target.value)} />
              </Field>
              <ErrorNote error={createState.error} />
              <Button type="submit" className="w-full" disabled={createState.loading || !createReason.trim()}>Submit for approval</Button>
            </form>
          </SectionCard>

          <SectionCard title="Boards & committees" action={<a className="text-xs font-semibold underline" href="/admin/boards">Manage seats</a>}>
            <ul className="space-y-4 text-sm">
              {boards.data?.myBoards.map((b) => (
                <li key={b.id}>
                  <p className="font-semibold">{b.name}</p>
                  <p className="text-xs text-muted-foreground">{b.entity.name} · {humanize(b.kind)}</p>
                  <p className="mt-1 text-xs">{b.members.map((m) => `${m.user.fullName}${m.position !== "MEMBER" ? ` (${humanize(m.position)})` : ""}`).join(", ")}</p>
                </li>
              ))}
            </ul>
          </SectionCard>
        </div>
      </div>

      {pending && (
        <ReasonDialog
          key={`${pending.kind}-${pending.user.id}`}
          open
          onOpenChange={(o) => { if (!o) setPending(null); }}
          title={TITLES[pending.kind]}
          description={describe(pending)}
          submitLabel={pending.kind === "deactivate" ? "Deactivate now" : "Submit for approval"}
          reasonLabel={pending.kind === "deactivate" ? "Reason (recorded in the audit trail)" : "Reason (the checker sees this)"}
          busy={states[pending.kind].loading}
          error={states[pending.kind].error}
          extra={pending.kind === "grant" ? (
            <Field label="Designation">
              <Select value={pending.code} onValueChange={(v) => setPending({ ...pending, code: v })}>
                <SelectTrigger className="w-full"><SelectValue /></SelectTrigger>
                <SelectContent>
                  {options.filter((o) => !pending.user.designations.includes(o.value)).map((o) => <SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>)}
                </SelectContent>
              </Select>
            </Field>
          ) : pending.kind === "end" ? <p className="text-sm">End <strong>{labelOf(pending.code)}</strong>.</p> : null}
          onSubmit={runPending}
        />
      )}
    </>
  );
}
