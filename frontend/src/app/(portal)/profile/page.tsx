"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState, type FormEvent } from "react";

import { ErrorNote, Field, PageHeader, SectionCard, StatusBadge } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { SetEmailNotificationsDocument } from "@/features/notifications/data/__generated__/mutations.generated";
import { NotificationPreferencesDocument } from "@/features/notifications/data/__generated__/queries.generated";
import { SystemSettingsDocument } from "@/features/settings/data/__generated__/queries.generated";
import { ChangePasswordDocument, LogoutEverywhereDocument } from "@/features/profile/data/__generated__/mutations.generated";
import { useAuth } from "@/lib/auth/AuthProvider";
import { fmtDateTime, humanize } from "@/lib/format";

export default function ProfilePage() {
  const { me, signOut } = useAuth();
  const policy = useQuery(SystemSettingsDocument);
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [change, changeState] = useMutation(ChangePasswordDocument, { onCompleted: () => signOut() });
  const [logoutAll] = useMutation(LogoutEverywhereDocument, { onCompleted: () => signOut() });
  const prefs = useQuery(NotificationPreferencesDocument);
  const [setEmail, setEmailState] = useMutation(SetEmailNotificationsDocument, {
    refetchQueries: [NotificationPreferencesDocument],
  });
  const emailOn = prefs.data?.notificationPreferences.emailEnabled ?? true;

  function submit(e: FormEvent) {
    e.preventDefault();
    change({ variables: { current, next } });
  }

  return (
    <>
      <PageHeader kicker="My account" title={me?.fullName ?? ""}>{me?.email} · {humanize(me?.role)}</PageHeader>
      <div className="grid gap-6 lg:grid-cols-2">
        <SectionCard title="Security">
          <dl className="space-y-3 text-sm">
            <div className="flex justify-between"><dt>Two-step verification</dt><dd>{me?.mfaEnabled ? <StatusBadge value="GREEN" label="Enabled" /> : <StatusBadge value="AMBER" label="Not set up" />}</dd></div>
            <div className="flex justify-between"><dt>Session timeout</dt><dd>{policy.data?.systemSettings.sessionIdleTimeoutMinutes ?? 30} minutes of inactivity</dd></div>
          </dl>
          <Button variant="outline" className="mt-4" onClick={() => logoutAll()}>Sign out of all devices</Button>
        </SectionCard>
        <SectionCard title="Notifications & privacy">
          <div className="flex items-center justify-between gap-4 text-sm">
            <label htmlFor="email-notifications">
              <span className="font-semibold">Email notifications</span>
              <span className="block text-xs text-muted-foreground">
                Emails only ask you to sign in; they never contain board content. In-app notifications always stay on.
              </span>
            </label>
            <Switch id="email-notifications" checked={emailOn} disabled={prefs.loading || setEmailState.loading}
              onCheckedChange={(v) => setEmail({ variables: { enabled: v } })} />
          </div>
          <ErrorNote error={prefs.error ?? setEmailState.error} />
          <p className="mt-4 text-xs text-muted-foreground">
            Privacy notice accepted: {me?.privacyNoticeAcceptedAt ? fmtDateTime(me.privacyNoticeAcceptedAt) : "not yet"}
          </p>
        </SectionCard>
        <SectionCard title="Change password">
          <form onSubmit={submit} className="space-y-3">
            <Field label="Current password"><Input type="password" autoComplete="current-password" required value={current} onChange={(e) => setCurrent(e.target.value)} /></Field>
            <Field label="New password (min. 12 characters)"><Input type="password" autoComplete="new-password" minLength={12} required value={next} onChange={(e) => setNext(e.target.value)} /></Field>
            <ErrorNote error={changeState.error} />
            <Button type="submit" disabled={changeState.loading}>Update password</Button>
          </form>
        </SectionCard>
      </div>
    </>
  );
}
