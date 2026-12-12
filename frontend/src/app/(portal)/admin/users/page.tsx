"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState, type FormEvent } from "react";

import { ErrorNote, Field, PageHeader, SectionCard, Spinner, StatusBadge } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Alert, AlertDescription } from "@/components/ui/alert";
import {
  ChangeUserRoleDocument,
  CreateUserDocument,
  ResetUserMfaDocument,
  ResetUserPasswordDocument,
  SetUserActiveDocument,
  UnlockUserDocument,
} from "@/features/admin/data/__generated__/mutations.generated";
import { UsersDocument } from "@/features/admin/data/__generated__/queries.generated";
import { MyBoardsDocument } from "@/features/meetings/data/__generated__/queries.generated";
import { useAuth } from "@/lib/auth/AuthProvider";
import { fmtDateTime, humanize } from "@/lib/format";

const ROLES = ["DIRECTOR", "CHAIR", "COMPANY_SECRETARY", "EXECUTIVE", "AUDITOR", "OBSERVER", "SUPER_ADMIN"];

export default function AdminUsersPage() {
  const users = useQuery(UsersDocument, { variables: { activeOnly: false } });
  const boards = useQuery(MyBoardsDocument);
  const { me, hasRole } = useAuth();
  const isSuperAdmin = hasRole("SUPER_ADMIN");
  // One-time password: shown once, here, then gone (M01-R7). Never stored in the browser.
  const [issued, setIssued] = useState<{ name: string; password: string } | null>(null);
  const refetch = { onCompleted: () => users.refetch() };
  const [setActive, activeState] = useMutation(SetUserActiveDocument);
  const [changeRole, roleState] = useMutation(ChangeUserRoleDocument, refetch);
  const [unlock, unlockState] = useMutation(UnlockUserDocument, refetch);
  const [resetMfa, mfaState] = useMutation(ResetUserMfaDocument, refetch);
  const [resetPassword, resetState] = useMutation(ResetUserPasswordDocument, {
    onCompleted: (d) => {
      setIssued({ name: d.resetUserPassword.user.fullName, password: d.resetUserPassword.oneTimePassword });
      users.refetch();
    },
  });
  const [create, createState] = useMutation(CreateUserDocument, {
    onCompleted: (d) => {
      setIssued({ name: d.createUser.user.fullName, password: d.createUser.oneTimePassword });
      users.refetch();
      setForm(blank);
    },
  });
  const actionError = activeState.error ?? roleState.error ?? unlockState.error ?? mfaState.error ?? resetState.error;
  const blank = { email: "", firstName: "", lastName: "", role: "DIRECTOR", directorType: "INED", title: "" };
  const [form, setForm] = useState(blank);

  function submit(e: FormEvent) {
    e.preventDefault();
    create({ variables: { data: form } });
  }

  return (
    <>
      <PageHeader kicker="Administration" title="Users, boards & access">
        Access reviews: deactivate leavers immediately — all sessions are revoked.
      </PageHeader>
      <div className="grid gap-6 lg:grid-cols-3">
        <SectionCard title="Portal users" className="lg:col-span-2">
          <ErrorNote error={users.error ?? actionError} />
          {issued && (
            <Alert className="mb-4">
              <AlertDescription className="block space-y-2 text-foreground">
                <p>
                  One-time password for <strong>{issued.name}</strong>. Give it to them by a separate secure channel; it is
                  shown only now and must be changed at their next sign-in.
                </p>
                <p className="select-all rounded bg-panel px-2 py-1 font-mono text-sm">{issued.password}</p>
                <Button size="xs" variant="outline" onClick={() => setIssued(null)}>Done - hide it</Button>
              </AlertDescription>
            </Alert>
          )}
          {users.loading && !users.data ? <Spinner /> : (
            <Table>
              <TableHeader><TableRow><TableHead>Name</TableHead><TableHead>Role</TableHead><TableHead>MFA</TableHead><TableHead>Last sign-in</TableHead><TableHead>Status</TableHead><TableHead>Actions</TableHead></TableRow></TableHeader>
              <TableBody>
                {users.data?.users.map((u) => (
                  <TableRow key={u.id}>
                    <TableCell className="font-semibold">{u.fullName}<span className="block text-xs font-normal text-muted-foreground">{u.email}</span></TableCell>
                    <TableCell className="text-xs">
                      {u.id === me?.id || (u.role === "SUPER_ADMIN" && !isSuperAdmin) ? humanize(u.role) : (
                        <Select value={u.role} onValueChange={(v) => {
                          const privileged = v === "SUPER_ADMIN" || v === "COMPANY_SECRETARY";
                          if (!privileged || window.confirm(`Grant ${humanize(v)} to ${u.fullName}? This is a privileged role.`)) {
                            changeRole({ variables: { userId: u.id, role: v } });
                          }
                        }}>
                          <SelectTrigger size="sm" className="h-7 text-xs" aria-label={`Role of ${u.fullName}`}><SelectValue /></SelectTrigger>
                          <SelectContent>
                            {ROLES.filter((r) => r !== "SUPER_ADMIN" || isSuperAdmin).map((r) => <SelectItem key={r} value={r}>{humanize(r)}</SelectItem>)}
                          </SelectContent>
                        </Select>
                      )}
                      {u.directorType !== "NA" && ` · ${u.directorType}`}
                    </TableCell>
                    <TableCell><StatusBadge value={u.mfaEnabled ? "GREEN" : "AMBER"} label={u.mfaEnabled ? "On" : "Not set"} /></TableCell>
                    <TableCell className="text-xs">{fmtDateTime(u.lastLogin)}</TableCell>
                    <TableCell>
                      <StatusBadge value={u.isActive ? "APPROVED" : "CANCELLED"} label={u.isActive ? "Active" : "Disabled"} />
                      {u.isLocked && <span className="ms-1"><StatusBadge value="RED" label="Locked" /></span>}
                      {u.mustChangePassword && <span className="ms-1"><StatusBadge value="AMBER" label="Must change password" /></span>}
                    </TableCell>
                    <TableCell>
                      {u.id !== me?.id && (u.role !== "SUPER_ADMIN" || isSuperAdmin) && (
                        <div className="flex flex-col items-start gap-1">
                          <Button variant="link" size="xs" className="h-auto p-0 font-semibold text-brand" onClick={() => setActive({ variables: { userId: u.id, active: !u.isActive } })}>{u.isActive ? "Deactivate" : "Reactivate"}</Button>
                          <Button variant="link" size="xs" className="h-auto p-0 text-brand" onClick={() => {
                            if (window.confirm(`Issue a one-time password for ${u.fullName}? Their current password and sessions stop working.`)) resetPassword({ variables: { userId: u.id } });
                          }}>Reset password</Button>
                          {u.mfaEnabled && (
                            <Button variant="link" size="xs" className="h-auto p-0 text-brand" onClick={() => {
                              if (window.confirm(`Reset two-step verification for ${u.fullName}? They will enrol again at next sign-in.`)) resetMfa({ variables: { userId: u.id } });
                            }}>Reset MFA</Button>
                          )}
                          {u.isLocked && (
                            <Button variant="link" size="xs" className="h-auto p-0 text-brand" onClick={() => unlock({ variables: { userId: u.id } })}>Unlock</Button>
                          )}
                        </div>
                      )}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </SectionCard>

        <div className="space-y-6">
          <SectionCard title="Invite a user">
            <form onSubmit={submit} className="space-y-3">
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
              <ErrorNote error={createState.error} />
              <Button type="submit" className="w-full" disabled={createState.loading}>Create &amp; issue one-time password</Button>
            </form>
          </SectionCard>

          <SectionCard title="Boards & committees">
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
    </>
  );
}
