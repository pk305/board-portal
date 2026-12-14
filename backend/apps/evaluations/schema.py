import random
from datetime import datetime

import strawberry
import strawberry_django
from django.db import transaction
from django.db.models import Avg, Count, Exists, OuterRef, Q
from django.utils import timezone
from strawberry import auto
from strawberry.types import Info

from apps.audit.services import log_event
from apps.core.errors import PermissionDenied, ValidationFailed
from apps.core.permissions import IsAuthenticated, get_user
from apps.core.request_cache import memo
from apps.core.types import check_choice
from apps.entities.access import (
    assert_can_manage_board,
    can_manage_board,
    managed_board_ids,
    visible_board_ids,
    voting_members,
)

from .models import EvaluationAnswer, EvaluationCycle, EvaluationQuestion, EvaluationSubmission


@strawberry_django.type(EvaluationQuestion)
class EvaluationQuestionType:
    id: auto
    section: auto
    text: auto
    kind: auto
    order: auto


def _submission_count(cycle: EvaluationCycle) -> int:
    n = getattr(cycle, "submission_count", None)
    return cycle.submissions.count() if n is None else n


@strawberry_django.type(EvaluationCycle)
class EvaluationCycleType:
    id: auto
    title: auto
    kind: auto
    year: auto
    anonymous: auto
    status: auto
    opens_at: auto
    closes_at: auto
    created_at: auto

    @strawberry_django.field
    def questions(self, root: EvaluationCycle) -> list[EvaluationQuestionType]:
        return list(root.questions.order_by("order", "id"))

    @strawberry_django.field(only=["board_id"])
    def board_id(self, root: EvaluationCycle) -> strawberry.ID:
        return strawberry.ID(str(root.board_id))

    @strawberry_django.field
    def board_name(self, root: EvaluationCycle) -> str:
        return root.board.name

    @strawberry_django.field
    def can_manage(self, root: EvaluationCycle, info: Info) -> bool:
        return can_manage_board(info.context.request.user, root.board_id)

    # The list query annotates these counts (no query per cycle); single cycles fall back to a query.
    @strawberry_django.field
    def response_count(self, root: EvaluationCycle) -> int:
        return _submission_count(root)

    @strawberry_django.field
    def submitted_by_me(self, root: EvaluationCycle, info: Info) -> bool:
        mine = getattr(root, "submitted_by_me", None)
        return root.submissions.filter(user=info.context.request.user).exists() if mine is None else mine

    @strawberry_django.field
    def completion_percent(self, root: EvaluationCycle) -> float:
        total = memo(("voting_members", root.board_id), lambda: voting_members(root.board).count())
        return round(_submission_count(root) * 100 / total, 1) if total else 0.0


@strawberry.type
class QuestionResult:
    question_id: strawberry.ID
    section: str
    text: str
    average: float | None
    responses: int
    comments: list[str]


@strawberry.input
class AnswerInput:
    question_id: strawberry.ID
    rating: int | None = None
    text: str = ""


@strawberry.input
class QuestionInput:
    section: str
    text: str
    kind: str = "RATING"


MIN_ANONYMOUS_RESPONSES = 3
ALLOWED_TRANSITIONS = {EvaluationCycle.Status.DRAFT: EvaluationCycle.Status.OPEN,
                       EvaluationCycle.Status.OPEN: EvaluationCycle.Status.CLOSED}


def _get_cycle(cycle_id) -> EvaluationCycle:
    cycle = EvaluationCycle.objects.select_related("board").filter(pk=cycle_id).first()
    if cycle is None:
        raise ValidationFailed("Evaluation not found.")
    return cycle


def _validate_questions(questions: list[QuestionInput]):
    for q in questions:
        check_choice(q.kind, EvaluationQuestion.Kind, "question kind")
        if not q.text.strip() or not q.section.strip():
            raise ValidationFailed("Each question needs a section and text.")


def _replace_questions(cycle: EvaluationCycle, questions: list[QuestionInput]):
    cycle.questions.all().delete()
    EvaluationQuestion.objects.bulk_create([
        EvaluationQuestion(cycle=cycle, order=i, section=q.section.strip(), text=q.text.strip(), kind=q.kind)
        for i, q in enumerate(questions)
    ])


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def evaluation_cycles(self, info: Info, board_id: strawberry.ID | None = None) -> list[EvaluationCycleType]:
        user = get_user(info)
        # Drafts are visible only to the chair and secretary of the board.
        qs = EvaluationCycle.objects.filter(board_id__in=visible_board_ids(user)).filter(
            ~Q(status=EvaluationCycle.Status.DRAFT) | Q(board_id__in=managed_board_ids(user)))
        if board_id:
            qs = qs.filter(board_id=board_id)
        return list(qs.select_related("board").annotate(
            submission_count=Count("submissions", distinct=True),
            submitted_by_me=Exists(EvaluationSubmission.objects.filter(cycle=OuterRef("pk"), user=user)),
        ).order_by("-year", "-created_at"))

    @strawberry.field(permission_classes=[IsAuthenticated])
    def evaluation_results(self, info: Info, cycle_id: strawberry.ID) -> list[QuestionResult]:
        user = get_user(info)
        cycle = _get_cycle(cycle_id)
        # M09-R3: chair and secretary of the board only (no role-based bypass).
        if not can_manage_board(user, cycle.board_id):
            raise PermissionDenied("Results are available to the chair and secretary of the board.")
        # M09 workflow step 3: results are reviewed after closing.
        if cycle.status != EvaluationCycle.Status.CLOSED:
            raise ValidationFailed("Results are available once the evaluation is closed.")
        if cycle.anonymous and cycle.submissions.count() < MIN_ANONYMOUS_RESPONSES:
            raise ValidationFailed("At least 3 responses are needed to protect anonymity.")
        out = []
        # Ordered by the random UUID key, so comment order says nothing about who wrote them.
        comments_by_question: dict = {}
        for qid, text in (EvaluationAnswer.objects.filter(question__cycle=cycle).exclude(text="")
                          .order_by("id").values_list("question_id", "text")):
            comments_by_question.setdefault(qid, []).append(text)
        for q in cycle.questions.order_by("order", "id").annotate(avg=Avg("answers__rating"), n=Count("answers")):
            comments = comments_by_question.get(q.id, [])
            out.append(QuestionResult(question_id=strawberry.ID(str(q.id)), section=q.section, text=q.text,
                                      average=round(q.avg, 2) if q.avg else None, responses=q.n, comments=comments))
        return out


@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def create_evaluation(self, info: Info, board_id: strawberry.ID, title: str, year: int, questions: list[QuestionInput],
                          kind: str = "BOARD", anonymous: bool = True, closes_at: datetime | None = None) -> EvaluationCycleType:
        user = get_user(info)
        assert_can_manage_board(user, board_id)
        check_choice(kind, EvaluationCycle.Kind, "kind")
        if not title.strip():
            raise ValidationFailed("A title is required.")
        _validate_questions(questions)
        with transaction.atomic():
            cycle = EvaluationCycle.objects.create(board_id=board_id, title=title.strip(), year=year, kind=kind,
                                                   anonymous=anonymous, closes_at=closes_at, created_by=user)
            _replace_questions(cycle, questions)
            log_event("EVALUATION_CREATED", actor=user, obj=cycle)
        return cycle

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def update_evaluation(self, info: Info, cycle_id: strawberry.ID, title: str | None = None,
                          kind: str | None = None, anonymous: bool | None = None,
                          closes_at: datetime | None = None,
                          questions: list[QuestionInput] | None = None) -> EvaluationCycleType:
        """Edit a DRAFT cycle; ``questions`` (when given) replaces the whole questionnaire."""
        user = get_user(info)
        cycle = _get_cycle(cycle_id)
        assert_can_manage_board(user, cycle.board_id)
        if cycle.status != EvaluationCycle.Status.DRAFT:
            raise ValidationFailed("Only draft evaluations can be edited.")
        check_choice(kind, EvaluationCycle.Kind, "kind")
        if questions is not None:
            _validate_questions(questions)
        with transaction.atomic():
            if title is not None:
                if not title.strip():
                    raise ValidationFailed("A title is required.")
                cycle.title = title.strip()
            if kind is not None:
                cycle.kind = kind
            if anonymous is not None:
                cycle.anonymous = anonymous
            if closes_at is not None:
                cycle.closes_at = closes_at
            cycle.save()
            if questions is not None:
                _replace_questions(cycle, questions)
            log_event("EVALUATION_UPDATED", actor=user, obj=cycle)
        return cycle

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def set_evaluation_status(self, info: Info, cycle_id: strawberry.ID, status: str) -> EvaluationCycleType:
        user = get_user(info)
        cycle = _get_cycle(cycle_id)
        assert_can_manage_board(user, cycle.board_id)
        check_choice(status, EvaluationCycle.Status, "status")
        # DRAFT -> OPEN -> CLOSED only; a closed cycle is never reopened.
        if ALLOWED_TRANSITIONS.get(cycle.status) != status:
            raise ValidationFailed(f"An evaluation cannot move from {cycle.status.lower()} to {status.lower()}.")
        now = timezone.now()
        if status == EvaluationCycle.Status.OPEN:
            if not cycle.questions.exists():
                raise ValidationFailed("Add at least one question before opening the evaluation.")
            if cycle.closes_at and cycle.closes_at <= now:
                raise ValidationFailed("The closing date must be in the future.")
            cycle.opens_at = now
        else:
            cycle.closes_at = now if not cycle.closes_at or cycle.closes_at > now else cycle.closes_at
        cycle.status = status
        cycle.save()
        log_event(f"EVALUATION_{status}", actor=user, obj=cycle)
        return cycle

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def submit_evaluation(self, info: Info, cycle_id: strawberry.ID, answers: list[AnswerInput]) -> EvaluationCycleType:
        user = get_user(info)
        cycle = _get_cycle(cycle_id)
        if cycle.status != EvaluationCycle.Status.OPEN:
            raise ValidationFailed("This evaluation is not open.")
        if cycle.closes_at and cycle.closes_at < timezone.now():
            raise ValidationFailed("The closing date for this evaluation has passed.")
        if not voting_members(cycle.board).filter(user=user).exists():
            raise PermissionDenied("Only members of this board can complete its evaluation.")
        kinds = {str(q.id): q.kind for q in cycle.questions.all()}
        rows = {}
        for a in answers:
            qid = str(a.question_id)
            if qid not in kinds or qid in rows:
                continue
            text = (a.text or "").strip()
            if kinds[qid] == EvaluationQuestion.Kind.RATING:
                if a.rating is not None and not 1 <= a.rating <= 5:
                    raise ValidationFailed("Ratings must be between 1 and 5.")
            elif a.rating is not None:
                raise ValidationFailed("Free-text questions do not take a rating.")
            if a.rating is None and not text:
                continue
            rows[qid] = EvaluationAnswer(question_id=a.question_id, rating=a.rating, text=text,
                                         respondent=None if cycle.anonymous else user)
        answer_rows = list(rows.values())
        # M09-R1: random keys and shuffled insertion, so nothing ties these answers together.
        random.shuffle(answer_rows)
        with transaction.atomic():
            _, created = EvaluationSubmission.objects.get_or_create(cycle=cycle, user=user)
            if not created:
                raise ValidationFailed("You have already submitted this evaluation.")
            EvaluationAnswer.objects.bulk_create(answer_rows)
        log_event("EVALUATION_SUBMITTED", actor=user, obj=cycle)
        return cycle
