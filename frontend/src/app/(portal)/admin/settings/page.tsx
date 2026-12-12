"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState, type FormEvent, type ReactNode } from "react";

import { ErrorNote, PageHeader, SectionCard, Spinner, StatusBadge } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { UpdateSystemSettingsDocument } from "@/features/settings/data/__generated__/mutations.generated";
import { SystemSettingsDocument } from "@/features/settings/data/__generated__/queries.generated";
import { useAuth } from "@/lib/auth/AuthProvider";
import { fmtDateTime } from "@/lib/format";

type Form = {
  sessionIdleTimeoutMinutes: number;
  loginMaxFailedAttempts: number;
  loginLockoutMinutes: number;
  mfaRequired: boolean;
  packNoticeDays: number;
  latePackPolicy: string;
  inMeetingVoteRequiresQuorum: boolean;
  circularResolutionMaxDays: number;
  electronicVotesAllowed: boolean;
  circularResolutionsAllowed: boolean;
  checkerEscalationWorkingDays: number;
};

const FORM_KEYS: (keyof Form)[] = [
  "sessionIdleTimeoutMinutes", "loginMaxFailedAttempts", "loginLockoutMinutes", "mfaRequired", "packNoticeDays",
  "latePackPolicy", "inMeetingVoteRequiresQuorum", "circularResolutionMaxDays", "electronicVotesAllowed",
  "circularResolutionsAllowed", "checkerEscalationWorkingDays",
];

const pick = (src: Form): Form => Object.fromEntries(FORM_KEYS.map((k) => [k, src[k]])) as Form;

/** One setting: label and help on the left, its control right-aligned on the same row. */
function SettingRow({ id, label, help, children }: { id?: string; label: string; help: ReactNode; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-3 py-4 first:pt-0 last:pb-0 sm:flex-row sm:items-center sm:justify-between sm:gap-6">
      <div className="min-w-0">
        {id ? <label htmlFor={id} className="text-sm font-semibold">{label}</label> : <p className="text-sm font-semibold">{label}</p>}
        <p className="mt-0.5 text-xs text-muted-foreground">{help}</p>
      </div>
      <div className="flex shrink-0 items-center gap-2 sm:justify-end">{children}</div>
    </div>
  );
}

function NumberSetting({ id, value, unit, min, max, disabled, onChange }: { id: string; value: number; unit: string; min: number; max: number; disabled: boolean; onChange: (v: number) => void }) {
  return (
    <>
      <Input id={id} type="number" inputMode="numeric" required min={min} max={max} disabled={disabled} value={Number.isNaN(value) ? "" : value}
        onChange={(e) => onChange(e.target.valueAsNumber)} className="w-24 text-right tabular-nums" />
      <span className="w-24 whitespace-nowrap text-sm text-muted-foreground">{unit}</span>
    </>
  );
}

export default function SystemSettingsPage() {
  const { hasRole } = useAuth();
  const canEdit = hasRole("SUPER_ADMIN", "COMPANY_SECRETARY");
  const { data, loading, error } = useQuery(SystemSettingsDocument);
  const [save, saveState] = useMutation(UpdateSystemSettingsDocument, { refetchQueries: [SystemSettingsDocument] });
  const [form, setForm] = useState<Form | null>(null);
  const [saved, setSaved] = useState(false);

  const s = data?.systemSettings;
  const initial: Form | null = s ? pick(s) : null;

  // Reset the form whenever fresh settings arrive (React's "adjust state when a
  // prop changes" pattern, instead of a setState inside an effect).
  const [syncedFrom, setSyncedFrom] = useState<typeof s>(undefined);
  if (s && s !== syncedFrom) {
    setSyncedFrom(s);
    setForm(pick(s));
  }

  const dirty = !!form && !!initial && FORM_KEYS.some((k) => form[k] !== initial[k]);
  const set = <K extends keyof Form>(key: K, value: Form[K]) => { setSaved(false); setForm((f) => (f ? { ...f, [key]: value } : f)); };

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!form) return;
    await save({ variables: { data: form } });
    setSaved(true);
  }

  const actions = canEdit && form ? (
    <>
      <Button type="button" variant="outline" disabled={!dirty || saveState.loading} onClick={() => { setSaved(false); setForm(initial); }}>Discard</Button>
      <Button type="submit" form="system-settings" disabled={!dirty || saveState.loading}>{saveState.loading ? "Saving…" : "Save changes"}</Button>
    </>
  ) : undefined;

  return (
    <>
      <PageHeader kicker="Administration" title="System settings" actions={actions}>
        Portal-wide security policy. Changes apply to every user and are recorded in the audit trail.
        {s?.updatedByName && <> Last changed by {s.updatedByName}, {fmtDateTime(s.updatedAt)}.</>}
      </PageHeader>

      <ErrorNote error={error ?? saveState.error} />
      {saved && !dirty && <p role="status" className="mb-4 text-sm font-semibold text-ok">Settings saved.</p>}

      {loading && !form ? <Spinner /> : form && s && (
        <form id="system-settings" onSubmit={submit} className="grid gap-6 lg:grid-cols-2">
          <SectionCard title="Sessions & sign-in" subtitle="Idle sign-out and account lockout">
            <div className="divide-y">
              <SettingRow id="idle" label="Idle timeout" help="Sign users out after this long without activity. 5–240 minutes.">
                <NumberSetting id="idle" value={form.sessionIdleTimeoutMinutes} unit="minutes" min={5} max={240} disabled={!canEdit} onChange={(v) => set("sessionIdleTimeoutMinutes", v)} />
              </SettingRow>
              <SettingRow id="attempts" label="Failed sign-in limit" help="Lock the account after this many wrong passwords in a row. 3–20.">
                <NumberSetting id="attempts" value={form.loginMaxFailedAttempts} unit="attempts" min={3} max={20} disabled={!canEdit} onChange={(v) => set("loginMaxFailedAttempts", v)} />
              </SettingRow>
              <SettingRow id="lockout" label="Lockout duration" help="How long a locked account stays locked. 5–1440 minutes.">
                <NumberSetting id="lockout" value={form.loginLockoutMinutes} unit="minutes" min={5} max={1440} disabled={!canEdit} onChange={(v) => set("loginLockoutMinutes", v)} />
              </SettingRow>
            </div>
          </SectionCard>

          <SectionCard title="Two-step verification" subtitle="Authenticator app codes at sign-in">
            <div className="divide-y">
              <SettingRow
                id="mfa"
                label="Require for all users"
                help={s.mfaEnforcedByServer
                  ? "Enforced by the server configuration (MFA_REQUIRED) and cannot be switched off here."
                  : "Users without an authenticator are asked to set one up at their next sign-in."}
              >
                <Switch id="mfa" checked={s.mfaEnforcedByServer || form.mfaRequired} disabled={!canEdit || s.mfaEnforcedByServer}
                  onCheckedChange={(v) => set("mfaRequired", v)} />
              </SettingRow>
              <SettingRow label="Current status" help="What users experience at sign-in right now.">
                <StatusBadge value={s.effectiveMfaRequired ? "GREEN" : "AMBER"} label={s.effectiveMfaRequired ? "Required" : "Optional"} />
              </SettingRow>
            </div>
          </SectionCard>
          <SectionCard title="Board business rules" subtitle="Open decisions in documents 02 and 03; set them once their owners decide" className="lg:col-span-2">
            <div className="grid gap-x-10 lg:grid-cols-2">
              <div className="divide-y">
                <SettingRow id="notice" label="Board pack notice" help="Packs are published at least this many days before the meeting (objective O2).">
                  <NumberSetting id="notice" value={form.packNoticeDays} unit="days" min={1} max={30} disabled={!canEdit} onChange={(v) => set("packNoticeDays", v)} />
                </SettingRow>
                <SettingRow id="late" label="Late board pack" help="Decision WD2, owned by the Group Company Secretary.">
                  <Select value={form.latePackPolicy} disabled={!canEdit} onValueChange={(v) => set("latePackPolicy", v)}>
                    <SelectTrigger id="late" className="w-56"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="ALLOW_WITH_REASON">Allow with a recorded reason</SelectItem>
                      <SelectItem value="BLOCK">Block publication</SelectItem>
                    </SelectContent>
                  </Select>
                </SettingRow>
                <SettingRow id="escalate" label="Checker escalation" help="Items awaiting a checker longer than this go to the Group Company Secretary (D4, rule MC-R8).">
                  <NumberSetting id="escalate" value={form.checkerEscalationWorkingDays} unit="working days" min={1} max={30} disabled={!canEdit} onChange={(v) => set("checkerEscalationWorkingDays", v)} />
                </SettingRow>
              </div>
              <div className="divide-y border-t pt-4 lg:border-t-0 lg:pt-0">
                <SettingRow id="quorum" label="In-meeting votes need quorum" help="A resolution voted in a meeting passes only when quorum is confirmed (WD1, Group Legal).">
                  <Switch id="quorum" checked={form.inMeetingVoteRequiresQuorum} disabled={!canEdit} onCheckedChange={(v) => set("inMeetingVoteRequiresQuorum", v)} />
                </SettingRow>
                <SettingRow id="circular-days" label="Circular resolution lapse" help="A circular resolution still open after this lapses (WD3, Group Legal).">
                  <NumberSetting id="circular-days" value={form.circularResolutionMaxDays} unit="days" min={1} max={90} disabled={!canEdit} onChange={(v) => set("circularResolutionMaxDays", v)} />
                </SettingRow>
                <SettingRow id="evote" label="Electronic votes allowed" help="Must match the companies' articles of association (D3, Group Legal).">
                  <Switch id="evote" checked={form.electronicVotesAllowed} disabled={!canEdit} onCheckedChange={(v) => set("electronicVotesAllowed", v)} />
                </SettingRow>
                <SettingRow id="circular" label="Circular resolutions allowed" help="Must match the companies' articles of association (D3, Group Legal).">
                  <Switch id="circular" checked={form.circularResolutionsAllowed} disabled={!canEdit} onCheckedChange={(v) => set("circularResolutionsAllowed", v)} />
                </SettingRow>
              </div>
            </div>
          </SectionCard>
        </form>
      )}
    </>
  );
}
