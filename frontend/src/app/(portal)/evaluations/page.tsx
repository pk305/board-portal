"use client";

import { useMutation, useQuery } from "@apollo/client/react";
import { useState } from "react";

import { EmptyState, ErrorNote, PageHeader, SectionCard, Spinner, StatusBadge } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { SubmitEvaluationDocument } from "@/features/evaluations/data/__generated__/mutations.generated";
import { EvaluationBoardsDocument, EvaluationsDocument, type EvaluationsQuery } from "@/features/evaluations/data/__generated__/queries.generated";
import { CycleStatusActions, EvaluationEditor, EvaluationResults, MIN_ANONYMOUS_RESPONSES } from "@/features/evaluations/EvaluationAdmin";
import { fmtDateShort, humanize } from "@/lib/format";

export default function EvaluationsPage() {
  const { data, loading, error, refetch } = useQuery(EvaluationsDocument);
  const [submit, submitState] = useMutation(SubmitEvaluationDocument, { onCompleted: () => refetch() });
  const [answers, setAnswers] = useState<Record<string, { rating?: number; text?: string }>>({});
  const [openId, setOpenId] = useState<string | null>(null);
  const boards = useQuery(EvaluationBoardsDocument);
  const managed = (boards.data?.myBoards ?? []).filter((b) => b.canManage);
  const [editing, setEditing] = useState<{ cycle?: EvaluationsQuery["evaluationCycles"][number] } | null>(null);
  const [resultsFor, setResultsFor] = useState<string | null>(null);

  return (
    <>
      <PageHeader kicker="Effectiveness" title="Board evaluations"
        actions={managed.length > 0 && <Button onClick={() => setEditing({})}>New evaluation</Button>}>
        Annual board, committee and peer reviews. Anonymous cycles never link answers to respondents.
      </PageHeader>
      <ErrorNote error={error ?? submitState.error} />
      {loading && !data ? <Spinner /> : !data?.evaluationCycles.length ? <EmptyState>No evaluations open.</EmptyState> : (
        <div className="space-y-4">
          {data.evaluationCycles.map((c) => {
            const sections = [...new Set(c.questions.map((q) => q.section))];
            return (
              <SectionCard key={c.id} title={`${c.title} (${c.year})`}
                subtitle={[c.boardName, humanize(c.kind), c.closesAt && `Closes ${fmtDateShort(c.closesAt)}`].filter(Boolean).join(" · ")}
                action={<span className="flex items-center gap-2 text-xs">{c.anonymous && "Anonymous · "}{c.completionPercent}% complete <StatusBadge value={c.submittedByMe ? "SUBMITTED" : c.status} /></span>}>
                {c.canManage && (
                  <div className="mb-4 space-y-3 rounded-md border bg-panel p-3">
                    <p className="text-xs text-muted-foreground">
                      {c.responseCount} response{c.responseCount === 1 ? "" : "s"}
                      {c.status === "CLOSED" && c.anonymous && c.responseCount < MIN_ANONYMOUS_RESPONSES && ` · results withheld: fewer than ${MIN_ANONYMOUS_RESPONSES} responses`}
                    </p>
                    <CycleStatusActions cycle={c} onEdit={() => setEditing({ cycle: c })} onDone={() => refetch()} />
                    {c.status === "CLOSED" && (!c.anonymous || c.responseCount >= MIN_ANONYMOUS_RESPONSES) && (
                      resultsFor === c.id ? <EvaluationResults cycleId={c.id} />
                        : <Button size="sm" variant="outline" onClick={() => setResultsFor(c.id)}>View results</Button>
                    )}
                  </div>
                )}
                {c.status === "DRAFT" ? <p className="text-sm text-muted-foreground">Draft: not yet visible to members.</p>
                  : c.submittedByMe ? <p className="text-sm text-muted-foreground">Thank you — your response has been recorded.</p>
                  : c.status !== "OPEN" ? <p className="text-sm text-muted-foreground">This evaluation is {c.status.toLowerCase()}.</p>
                  : openId !== c.id ? <Button onClick={() => setOpenId(c.id)}>Start {humanize(c.kind)} evaluation</Button>
                  : (
                    <div className="space-y-6">
                      {sections.map((s, si) => (
                        <div key={s}>
                          <p className="kicker mb-2">{String(si + 1).padStart(2, "0")} · {s}</p>
                          <ul className="space-y-4">
                            {c.questions.filter((q) => q.section === s).map((q) => (
                              <li key={q.id}>
                                <p className="mb-2 text-sm">{q.text}</p>
                                {q.kind === "RATING" ? (
                                  <div className="flex items-center gap-3">
                                    <ToggleGroup type="single" variant="choice" spacing={1} aria-label={q.text}
                                      value={answers[q.id]?.rating ? String(answers[q.id].rating) : ""}
                                      onValueChange={(v) => v && setAnswers((a) => ({ ...a, [q.id]: { ...a[q.id], rating: Number(v) } }))}>
                                      {[1, 2, 3, 4, 5].map((n) => (
                                        <ToggleGroupItem key={n} value={String(n)} className="size-9 px-0 font-semibold">{n}</ToggleGroupItem>
                                      ))}
                                    </ToggleGroup>
                                    <span className="text-xs text-muted-foreground">1 = strongly disagree · 5 = strongly agree</span>
                                  </div>
                                ) : (
                                  <Textarea className="h-20" onChange={(e) => setAnswers((a) => ({ ...a, [q.id]: { text: e.target.value } }))} />
                                )}
                              </li>
                            ))}
                          </ul>
                        </div>
                      ))}
                      <Button variant="brand" disabled={submitState.loading}
                        onClick={() => submit({ variables: { cycleId: c.id, answers: Object.entries(answers).map(([questionId, v]) => ({ questionId, rating: v.rating ?? null, text: v.text ?? "" })) } })}>
                        Submit evaluation
                      </Button>
                    </div>
                  )}
              </SectionCard>
            );
          })}
        </div>
      )}
      {editing && (
        <EvaluationEditor boards={managed} cycle={editing.cycle} onClose={() => setEditing(null)} onDone={() => { setEditing(null); refetch(); }} />
      )}
    </>
  );
}
