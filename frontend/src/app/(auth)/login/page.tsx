"use client";

import { useMutation } from "@apollo/client/react";
import { useRouter } from "next/navigation";
import { QRCodeSVG } from "qrcode.react";
import { useState, type CSSProperties, type FormEvent } from "react";
import "animate.css";

import { BoardroomArt, BrandMarkOutline } from "@/components/BoardroomArt";
import { Logo } from "@/components/Logo";
import { ErrorNote, Field } from "@/components/common";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { BeginMfaEnrolmentDocument, CompletePasswordChangeDocument, LoginDocument, VerifyMfaDocument } from "@/features/auth/data/__generated__/mutations.generated";
import { useAuth } from "@/lib/auth/AuthProvider";
import { cn } from "@/lib/utils";
import { Icon } from "@/components/icons/Icon";

/** animate.css entrance props: class names plus a staggered delay/duration (ms). animate.css honours prefers-reduced-motion. */
function anim(name: string, delay = 0, duration = 800, className?: string): { className: string; style: CSSProperties } {
  return {
    className: cn("animate__animated", `animate__${name}`, className),
    style: { animationDelay: `${delay}ms`, animationDuration: `${duration}ms` },
  };
}

type Step =
  | { kind: "password" }
  | { kind: "mfa"; token: string }
  | { kind: "enrol"; token: string; uri?: string; secret?: string }
  | { kind: "change-password"; token: string };

/** Result of a sign-in step: either a full session or the next restricted step. */
type StepResult = {
  accessToken?: string | null;
  refreshToken?: string | null;
  passwordChangeRequired?: boolean;
  passwordChangeToken?: string | null;
};

export default function LoginPage() {
  const router = useRouter();
  const { completeSignIn } = useAuth();
  const [step, setStep] = useState<Step>({ kind: "password" });
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [mismatch, setMismatch] = useState(false);

  const [login, loginState] = useMutation(LoginDocument);
  const [verify, verifyState] = useMutation(VerifyMfaDocument);
  const [beginEnrol] = useMutation(BeginMfaEnrolmentDocument);
  const [completeChange, changeState] = useMutation(CompletePasswordChangeDocument);

  /** Full session -> dashboard; one-time password -> forced change (M01-R7). */
  async function finish(r: StepResult | null | undefined) {
    if (!r) return;
    if (r.accessToken && r.refreshToken) {
      await completeSignIn(r.accessToken, r.refreshToken);
      router.replace("/dashboard");
    } else if (r.passwordChangeRequired && r.passwordChangeToken) {
      setStep({ kind: "change-password", token: r.passwordChangeToken });
    }
  }

  async function onPassword(e: FormEvent) {
    e.preventDefault();
    const { data } = await login({ variables: { email, password } }).catch(() => ({ data: null }));
    const r = data?.login;
    if (!r) return;
    if (r.mfaRequired && r.mfaToken) {
      setStep({ kind: "mfa", token: r.mfaToken });
    } else if (r.mfaEnrolmentRequired && r.mfaToken) {
      const enrol = await beginEnrol({ variables: { mfaToken: r.mfaToken } });
      const d = enrol.data?.beginMfaEnrolmentWithChallenge;
      setStep({ kind: "enrol", token: r.mfaToken, uri: d?.otpauthUri, secret: d?.secret });
    } else {
      await finish(r);
    }
  }

  async function onCode(e: FormEvent) {
    e.preventDefault();
    if (step.kind !== "mfa" && step.kind !== "enrol") return;
    const { data } = await verify({ variables: { mfaToken: step.token, code } }).catch(() => ({ data: null }));
    await finish(data?.verifyMfa);
  }

  async function onNewPassword(e: FormEvent) {
    e.preventDefault();
    if (step.kind !== "change-password") return;
    if (newPassword !== confirmPassword) {
      setMismatch(true);
      return;
    }
    setMismatch(false);
    const { data } = await completeChange({ variables: { token: step.token, newPassword } }).catch(() => ({ data: null }));
    await finish(data?.completePasswordChange);
  }

  return (
    <main className="grid min-h-screen lg:grid-cols-2">
      <section aria-label="Acentria Group board portal"
        className="relative order-last flex flex-col overflow-hidden bg-ink-soft px-[clamp(28px,3vw,40px)] pt-10 pb-8 text-white lg:order-none">
        <div aria-hidden="true" {...anim("fadeIn", 0, 1600, "pointer-events-none absolute top-[38%] left-1/2 size-[720px] -translate-1/2 bg-[radial-gradient(closest-side,rgba(209,31,62,.2),rgba(209,31,62,0))]")} />
        <div {...anim("fadeInRight", 200, 1400, "pointer-events-none absolute top-[12%] -right-[38%] h-[116%]")}>
          <BrandMarkOutline className="h-full w-auto opacity-[.14]" />
        </div>

        <div {...anim("fadeInDown", 100, 800, "relative z-10 self-start")}>
          <Logo variant="light" className="h-[46px] w-auto" />
        </div>
        <div className="relative z-10 grid flex-1 place-items-center py-6 lg:min-h-[280px]">
          <div {...anim("zoomIn", 250, 900, "w-full max-w-[440px] lg:max-w-[560px]")}>
            <BoardroomArt className="h-auto w-full" />
          </div>
        </div>
        <div {...anim("fadeInUp", 450, 800, "relative z-10 max-w-[440px]")}>
          <p className="font-sans text-xs font-normal uppercase tracking-[0.16em] text-brand-bright">Board portal</p>
          <h1 className="mt-2.5 font-sans text-2xl leading-[1.12] font-normal tracking-[-0.02em] text-balance sm:text-[clamp(28px,2.6vw,38px)]">
            Secure governance for the group&apos;s boards and committees.
          </h1>
          <div className="mt-[22px] h-[3px] w-16 bg-brand" />
        </div>
        <p {...anim("fadeIn", 700, 800, "relative z-10 mt-10 text-[13px] text-[#8c8c8c]")}>Restricted system. Access is logged and monitored.</p>
      </section>

      <section className="flex items-center justify-center p-8">
        <div className="w-full max-w-sm">
          <Logo className="mb-8 h-12 w-auto lg:hidden" />
          {step.kind === "password" && (
            <form onSubmit={onPassword} {...anim("fadeInUp", 150, 700, "space-y-4")}>
              <h2 className="text-xl font-extrabold">Sign in</h2>
              <Field label="Email">
                <Input type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} />
              </Field>
              <Field label="Password">
                <Input type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
              </Field>
              {loginState.error && (
                <div key={loginState.error.message} {...anim("headShake", 0, 700)}><ErrorNote error={loginState.error} /></div>
              )}
              <Button type="submit" className="w-full" disabled={loginState.loading}>
                {loginState.loading ? "Signing in…" : "Continue"}
              </Button>
            </form>
          )}

          {step.kind === "change-password" && (
            <form onSubmit={onNewPassword} {...anim("fadeInRight", 0, 500, "space-y-4")}>
              <h2 className="flex items-center gap-2 text-xl font-extrabold">
                <Icon name="verified_user" className="h-5 w-5 text-brand" /> Choose a new password
              </h2>
              <p className="text-sm text-muted-foreground">
                You signed in with a one-time password. Choose your own password to continue (at least 12 characters, not
                a common password and not similar to your name or email).
              </p>
              <Field label="New password">
                <Input type="password" autoComplete="new-password" minLength={12} required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
              </Field>
              <Field label="Confirm new password">
                <Input type="password" autoComplete="new-password" minLength={12} required value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} />
              </Field>
              {mismatch && <ErrorNote error={{ message: "The passwords do not match." }} />}
              {changeState.error && (
                <div key={changeState.error.message} {...anim("headShake", 0, 700)}><ErrorNote error={changeState.error} /></div>
              )}
              <Button type="submit" className="w-full" disabled={changeState.loading}>Set password and continue</Button>
              <Button type="button" variant="outline" className="w-full" onClick={() => setStep({ kind: "password" })}>Back</Button>
            </form>
          )}

          {(step.kind === "mfa" || step.kind === "enrol") && (
            <form onSubmit={onCode} {...anim("fadeInRight", 0, 500, "space-y-4")}>
              <h2 className="flex items-center gap-2 text-xl font-extrabold">
                <Icon name="verified_user" className="h-5 w-5 text-brand" /> Two-step verification
              </h2>
              {step.kind === "enrol" && step.uri && (
                <Alert>
                  <AlertDescription className="block space-y-3 text-foreground">
                    <p>Multi-factor authentication is required. Scan this code with Microsoft Authenticator, Google Authenticator or similar.</p>
                    <div className="flex justify-center bg-white p-3">
                      <QRCodeSVG value={step.uri} size={168} />
                    </div>
                    <p className="break-all text-xs text-muted-foreground">Manual key: {step.secret}</p>
                  </AlertDescription>
                </Alert>
              )}
              <Field label="6-digit code">
                <Input
                  className="h-11 text-center text-lg tracking-[0.4em] md:text-lg"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  pattern="[0-9]{6}"
                  maxLength={6}
                  required
                  value={code}
                  onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
                />
              </Field>
              {verifyState.error && (
                <div key={verifyState.error.message} {...anim("headShake", 0, 700)}><ErrorNote error={verifyState.error} /></div>
              )}
              <Button type="submit" className="w-full" disabled={verifyState.loading}>Verify</Button>
              <Button type="button" variant="outline" className="w-full" onClick={() => setStep({ kind: "password" })}>Back</Button>
            </form>
          )}
        </div>
      </section>
    </main>
  );
}
