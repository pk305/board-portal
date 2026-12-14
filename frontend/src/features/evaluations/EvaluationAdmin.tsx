"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState, type FormEvent } from "react";

import { EmptyState, ErrorNote, Field } from "@/components/common";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import {
  CreateEvaluationDocument, SetEvaluationStatusDocument, UpdateEvaluationDocument,
} from "@/features/evaluations/data/__generated__/mutations.generated";
import { EvaluationResultsDocument, type EvaluationsQuery } from "@/features/evaluations/data/__generated__/queries.generated";

type Cycle = EvaluationsQuery["evaluationCycles"][number];
type Question = { section: string; text: string; kind: string };

export const MIN_ANONYMOUS_RESPONSES = 3;
const KINDS = [
  ["BOARD", "Board effectiveness"], ["COMMITTEE", "Committee effectiveness"], ["CHAIR", "Chair evaluation"],
  ["PEER", "Director peer review"], ["SKILLS", "Skills matrix self-assessment"],
] as const;
const STARTER: Question[] = [
  { section: "Composition", text: "The board has the right mix of skills and experience.", kind: "RATING" },
  { section: "Strategy", text: "The board spends enough time on strategy.", kind: "RATING" },
  { section: "Risk oversight", text: "The board understands the group's principal risks.", kind: "RATING" },
  { section: "Dynamics", text: "Every director can speak openly at meetings.", kind: "RATING" },
  { section: "Overall", text: "What one change would most improve the board?", kind: "TEXT" },
];

/** ISO string → `datetime-local` value in the browser's zone. */
const toLocal = (iso?: string | null) => {
  if (!iso) return "";
  const d = new Date(iso);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
};

/**
 * Create a cycle or edit a draft (M09). Questions can change only while the cycle is a draft;
 * once open, answers are collected and the cycle closes itself at the closing date.
 */
export function EvaluationEditor({ boards, cycle, onClose, onDone }: {
  boards: { id: string; name: string }[];
  cycle?: Cycle;
  onClose: () => void;
  onDone: () => void;
}) {
  const [form, setForm] = useState({
    boardId: cycle?.boardId ?? boards[0]?.id ?? "", title: cycle?.title ?? "", year: cycle?.year ?? new Date().getFullYear(),
    kind: (cycle?.kind as string | undefined) ?? "BOARD", anonymous: cycle?.anonymous ?? true, closesAt: toLocal(cycle?.closesAt),
  });
  const [questions, setQuestions] = useState<Question[]>(
    cycle ? [...cycle.questions].sort((a, b) => a.order - b.order).map((q) => ({ section: q.section, text: q.text, kind: q.kind })) : STARTER,
  );
  const [create, createState] = useMutation(CreateEvaluationDocument, { onCompleted: onDone });
  const [update, updateState] = useMutation(UpdateEvaluationDocument, { onCompleted: onDone });
  const busy = createState.loading || updateState.loading;
  const setQ = (i: number, patch: Partial<Question>) => setQuestions(questions.map((q, j) => (j === i ? { ...q, ...patch } : q)));
  const valid = questions.length > 0 && questions.every((q) => q.section.trim() && q.text.trim());

  function submit(e: FormEvent) {
    e.preventDefault();
    const closesAt = form.closesAt ? new Date(form.closesAt).toISOString() : null;
    const qs = questions.map((q) => ({ ...q, section: q.section.trim(), text: q.text.trim() }));
    if (cycle) {
      void update({ variables: { cycleId: cycle.id, title: form.title, kind: form.kind, anonymous: form.anonymous, closesAt, questions: qs } }).catch(() => {});
    } else {
      void create({ variables: { boardId: form.boardId, title: form.title, year: form.year, kind: form.kind, anonymous: form.anonymous, closesAt, questions: qs } }).catch(() => {});
    }
  }

  return (
    <Dialog open onOpenChange={(o) => !o && !busy && onClose()}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-3xl">
        <form onSubmit={submit} className="space-y-4">
          <DialogHeader>
            <DialogTitle>{cycle ? "Edit draft evaluation" : "New evaluation"}</DialogTitle>
            <DialogDescription>Saved as a draft; members see it when you open it. It closes itself at the closing date.</DialogDescription>
          </DialogHeader>
          <div className="grid gap-3 sm:grid-cols-4">
            {!cycle && (
              <Field label="Board" className="sm:col-span-2">
                <Select value={form.boardId} onValueChange={(v) => setForm({ ...form, boardId: v })}>
                  <SelectTrigger aria-label="Board"><SelectValue /></SelectTrigger>
                  <SelectContent>{boards.map((b) => <SelectItem key={b.id} value={b.id}>{b.name}</SelectItem>)}</SelectContent>
                </Select>
              </Field>
            )}
            <Field label="Title" className={cycle ? "sm:col-span-3" : "sm:col-span-2"}>
              <Input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
            </Field>
            {!cycle && (
              <Field label="Year"><Input required type="number" min={2000} max={2100} value={form.year} onChange={(e) => setForm({ ...form, year: e.target.valueAsNumber })} /></Field>
            )}
            <Field label="Kind" className="sm:col-span-2">
              <Select value={form.kind} onValueChange={(v) => setForm({ ...form, kind: v })}>
                <SelectTrigger aria-label="Kind"><SelectValue /></SelectTrigger>
                <SelectContent>{KINDS.map(([c, l]) => <SelectItem key={c} value={c}>{l}</SelectItem>)}</SelectContent>
              </Select>
            </Field>
            <Field label="Closes"><Input type="datetime-local" value={form.closesAt} onChange={(e) => setForm({ ...form, closesAt: e.target.value })} /></Field>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <Switch checked={form.anonymous} onCheckedChange={(v) => setForm({ ...form, anonymous: v })} />
            Anonymous: answers are never linked to respondents; results need at least {MIN_ANONYMOUS_RESPONSES} responses
          </label>

          <fieldset className="space-y-2">
            <legend className="text-xs font-semibold">Questions</legend>
            {questions.map((q, i) => (
              <div key={i} className="grid gap-2 rounded-md border p-2 sm:grid-cols-12">
                <Input aria-label={`Question ${i + 1} section`} placeholder="Section" className="sm:col-span-3" value={q.section} onChange={(e) => setQ(i, { section: e.target.value })} />
                <Input aria-label={`Question ${i + 1} text`} placeholder="Question" className="sm:col-span-6" value={q.text} onChange={(e) => setQ(i, { text: e.target.value })} />
                <Select value={q.kind} onValueChange={(v) => setQ(i, { kind: v })}>
                  <SelectTrigger aria-label={`Question ${i + 1} kind`} className="sm:col-span-2"><SelectValue /></SelectTrigger>
                  <SelectContent><SelectItem value="RATING">Rating 1–5</SelectItem><SelectItem value="TEXT">Free text</SelectItem></SelectContent>
                </Select>
                <Button type="button" size="sm" variant="ghost" className="sm:col-span-1" aria-label={`Remove question ${i + 1}`}
                  onClick={() => setQuestions(questions.filter((_, j) => j !== i))}>Remove</Button>
              </div>
            ))}
            <Button type="button" size="sm" variant="outline"
              onClick={() => setQuestions([...questions, { section: questions.at(-1)?.section ?? "", text: "", kind: "RATING" }])}>
              Add question
            </Button>
          </fieldset>

          <ErrorNote error={createState.error ?? updateState.error} />
          <DialogFooter>
            <Button type="button" variant="outline" disabled={busy} onClick={onClose}>Cancel</Button>
            <Button type="submit" disabled={busy || !valid || !form.boardId}>Save draft</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

/** Draft → Open → Closed (M09). The server refuses any other move and never reopens a closed cycle. */
export function CycleStatusActions({ cycle, onEdit, onDone }: { cycle: Cycle; onEdit: () => void; onDone: () => void }) {
  const [setStatus, state] = useMutation(SetEvaluationStatusDocument, { onCompleted: onDone });
  const move = (status: "OPEN" | "CLOSED") => setStatus({ variables: { cycleId: cycle.id, status } }).catch(() => {});
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-2">
        {cycle.status === "DRAFT" && (
          <>
            <Button size="sm" variant="outline" onClick={onEdit}>Edit</Button>
            <Button size="sm" disabled={state.loading} onClick={() => move("OPEN")}>Open to members</Button>
          </>
        )}
        {cycle.status === "OPEN" && (
          <AlertDialog>
            <AlertDialogTrigger asChild><Button size="sm" variant="outline" disabled={state.loading}>Close now</Button></AlertDialogTrigger>
            <AlertDialogContent>
              <AlertDialogHeader>
                <AlertDialogTitle>Close “{cycle.title}” now?</AlertDialogTitle>
                <AlertDialogDescription>
                  {cycle.responseCount} response{cycle.responseCount === 1 ? "" : "s"} so far. A closed evaluation cannot be reopened.
                  {cycle.anonymous && cycle.responseCount < MIN_ANONYMOUS_RESPONSES && ` Results stay hidden: an anonymous evaluation needs at least ${MIN_ANONYMOUS_RESPONSES} responses.`}
                </AlertDialogDescription>
              </AlertDialogHeader>
              <AlertDialogFooter>
                <AlertDialogCancel>Keep open</AlertDialogCancel>
                <AlertDialogAction onClick={() => move("CLOSED")}>Close evaluation</AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
        )}
      </div>
      <ErrorNote error={state.error} />
    </div>
  );
}

/** Results for the chair and secretary once closed (M09); refused below the anonymity minimum. */
export function EvaluationResults({ cycleId }: { cycleId: string }) {
  const { data, loading, error } = useQuery(EvaluationResultsDocument, { variables: { cycleId } });
  if (loading) return <p className="text-sm text-muted-foreground">Loading results…</p>;
  if (error) return <ErrorNote error={error} />;
  const rows = data?.evaluationResults ?? [];
  if (!rows.length) return <EmptyState>No results.</EmptyState>;
  const sections = [...new Set(rows.map((r) => r.section))];
  return (
    <div className="space-y-4">
      {sections.map((s) => (
        <div key={s}>
          <p className="kicker mb-2">{s}</p>
          <ul className="space-y-3">
            {rows.filter((r) => r.section === s).map((r) => (
              <li key={r.questionId} className="text-sm">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <span>{r.text}</span>
                  {r.average !== null && r.average !== undefined && (
                    <span className="font-semibold tabular-nums">{r.average.toFixed(1)} / 5 <span className="font-normal text-muted-foreground">({r.responses})</span></span>
                  )}
                </div>
                {r.average !== null && r.average !== undefined && (
                  <div className="mt-1 h-2 rounded bg-panel" aria-hidden><div className="h-2 rounded bg-brand" style={{ width: `${(r.average / 5) * 100}%` }} /></div>
                )}
                {r.comments.length > 0 && (
                  <ul className="mt-2 space-y-1 border-l pl-3 text-xs text-muted-foreground">
                    {r.comments.map((c, i) => <li key={i}>“{c}”</li>)}
                  </ul>
                )}
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}
