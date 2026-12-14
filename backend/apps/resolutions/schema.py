from datetime import datetime

import strawberry
import strawberry_django
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from strawberry import auto
from strawberry.types import Info

from apps.accounts.types import UserType
from apps.approvals import services as approvals
from apps.approvals.pending import PendingApproval, pending_approval_for
from apps.audit.services import log_event
from apps.core.errors import PermissionDenied, ValidationFailed
from apps.core.permissions import IsAuthenticated, get_user
from apps.core.types import check_choice
from apps.documents.access import visible_documents
from apps.documents.models import Document
from apps.documents.types import DocumentType
from apps.entities.access import (
    assert_board_access,
    assert_can_manage_board,
    can_manage_board,
    managed_board_ids,
    visible_board_ids,
)

from . import services
from .approval_actions import OPEN_VOTING, WITHDRAW
from .models import Resolution, Vote


@strawberry.type
class TallyType:
    eligible: int
    votes_for: int
    against: int
    abstain: int
    not_voted: int
    percent_for: float
    passed: bool
    quorum_blocked: bool


@strawberry_django.type(Vote)
class VoteType:
    id: auto
    choice: auto
    receipt_hash: auto

    # M06-R8: in a secret ballot the comment and time cast could identify the voter.
    @strawberry_django.field
    def comment(self, root: Vote) -> str | None:
        return None if root.resolution.secret_ballot else root.comment

    @strawberry_django.field
    def cast_at(self, root: Vote) -> datetime | None:
        return None if root.resolution.secret_ballot else root.cast_at

    @strawberry_django.field
    def voter(self, root: Vote) -> UserType | None:
        return None if root.resolution.secret_ballot else root.voter


@strawberry_django.type(Resolution)
class ResolutionType:
    id: auto
    reference: auto
    title: auto
    body: auto
    category: auto
    resolution_type: auto
    method: auto
    status: auto
    secret_ballot: auto
    opens_at: auto
    closes_at: auto
    closed_at: auto
    outcome_note: auto
    created_at: auto

    @strawberry_django.field(only=["board_id"])
    def board_id(self, root: Resolution) -> strawberry.ID:
        return strawberry.ID(str(root.board_id))

    @strawberry_django.field
    def board_name(self, root: Resolution) -> str:
        return root.board.name

    @strawberry_django.field
    def meeting_id(self, root: Resolution) -> strawberry.ID | None:
        return strawberry.ID(str(root.meeting_id)) if root.meeting_id else None

    @strawberry_django.field
    def meeting_quorum_confirmed(self, root: Resolution) -> bool | None:
        return root.meeting.quorum_confirmed if root.meeting_id else None

    @strawberry_django.field
    def lapses_at(self, root: Resolution) -> datetime | None:
        """WD3: when an open circular resolution lapses."""
        return services.circular_deadline(root) if root.status == Resolution.Status.OPEN else None

    @strawberry_django.field
    def supporting_documents(self, root: Resolution, info: Info) -> list[DocumentType]:
        # Same need-to-know filter as the papers list (recused or unpublished papers stay hidden).
        return list(visible_documents(info.context.request.user).filter(resolutions=root).select_related("current_version"))

    @strawberry_django.field
    def can_manage(self, root: Resolution, info: Info) -> bool:
        return can_manage_board(info.context.request.user, root.board_id)

    @strawberry_django.field
    def drafted_by_me(self, root: Resolution, info: Info) -> bool:
        return root.created_by_id is not None and root.created_by_id == info.context.request.user.pk

    @strawberry_django.field(description="Why the current user can neither open voting nor submit the opening "
                                         "for approval; null when they can (the drafter submits, MC9).")
    def open_blocked_reason(self, root: Resolution, info: Info) -> str | None:
        return services.open_blocked_reason(root, info.context.request.user)

    @strawberry_django.field(description="MC9: opening or withdrawing by this user needs a checker (they drafted it).")
    def needs_approval(self, root: Resolution, info: Info) -> bool:
        return services.is_drafter(root, info.context.request.user)

    @strawberry_django.field(description="An MC9 request (open voting or withdraw) awaiting a checker; managers only.")
    def pending_approval(self, root: Resolution, info: Info) -> PendingApproval | None:
        if not can_manage_board(info.context.request.user, root.board_id):
            return None
        return pending_approval_for(root)

    @strawberry_django.field(description="Why the current user cannot close voting; null when they can.")
    def close_blocked_reason(self, root: Resolution, info: Info) -> str | None:
        return services.close_blocked_reason(root, info.context.request.user)

    @strawberry_django.field(description="Why the current user cannot withdraw; null when they can.")
    def withdraw_blocked_reason(self, root: Resolution, info: Info) -> str | None:
        return services.withdraw_blocked_reason(root, info.context.request.user)

    @strawberry_django.field
    def my_vote(self, root: Resolution, info: Info) -> VoteType | None:
        return root.votes.filter(voter=info.context.request.user).first()

    @strawberry_django.field
    def can_vote(self, root: Resolution, info: Info) -> bool:
        user = info.context.request.user
        return (root.status == Resolution.Status.OPEN
                and services.is_eligible(root, user)
                and not root.votes.filter(voter=user).exists())

    @strawberry_django.field
    def tally(self, root: Resolution, info: Info) -> TallyType | None:
        # Live tallies only for chair/secretary while open; everyone after close.
        if root.status == Resolution.Status.OPEN and not can_manage_board(info.context.request.user, root.board_id):
            return None
        return TallyType(**services.tally(root).__dict__)

    @strawberry_django.field
    def votes(self, root: Resolution, info: Info) -> list[VoteType]:
        if root.status == Resolution.Status.OPEN and not can_manage_board(info.context.request.user, root.board_id):
            return []
        qs = root.votes.select_related("voter", "resolution")
        # Secret ballot: order by receipt hash so the list order does not reveal the voting order.
        return list(qs.order_by("receipt_hash") if root.secret_ballot else qs.order_by("cast_at"))


@strawberry.input
class ResolutionInput:
    board_id: strawberry.ID
    reference: str
    title: str
    body: str
    category: str = "GENERAL"
    resolution_type: str = "ORDINARY"
    method: str = "ELECTRONIC"
    secret_ballot: bool = False
    closes_at: datetime | None = None
    meeting_id: strawberry.ID | None = None
    agenda_item_id: strawberry.ID | None = None
    supporting_document_ids: list[strawberry.ID] | None = None


def _get(id) -> Resolution:
    r = Resolution.objects.select_related("board").filter(pk=id).first()
    if r is None:
        raise ValidationFailed("Resolution not found.")
    return r


def _validate_links(board_id, meeting_id, item_id):
    from apps.meetings.models import AgendaItem, Meeting

    meeting = None
    if meeting_id:
        meeting = Meeting.objects.filter(pk=meeting_id, board_id=board_id).first()
        if meeting is None:
            raise ValidationFailed("The meeting must belong to the same board.")
    if item_id:
        item = AgendaItem.objects.filter(pk=item_id).first()
        if item is None or (meeting is None or item.meeting_id != meeting.pk):
            raise ValidationFailed("The agenda item must belong to the linked meeting.")
    return meeting


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def resolutions(self, info: Info, board_id: strawberry.ID | None = None, status: str | None = None) -> list[ResolutionType]:
        user = get_user(info)
        qs = Resolution.objects.filter(board_id__in=visible_board_ids(user)).filter(
            ~Q(status=Resolution.Status.DRAFT) | Q(board_id__in=managed_board_ids(user))
        )
        if board_id:
            qs = qs.filter(board_id=board_id)
        if status:
            qs = qs.filter(status=status)
        return list(qs.select_related("board")[:300])

    @strawberry.field(permission_classes=[IsAuthenticated])
    def resolution(self, info: Info, id: strawberry.ID) -> ResolutionType:
        user = get_user(info)
        r = Resolution.objects.select_related("board").filter(pk=id).first()
        if r is None:
            raise PermissionDenied("Resolution not found or access restricted.")
        assert_board_access(user, r.board_id)
        # M06-R7: drafts are visible only to the chair and secretary.
        if r.status == Resolution.Status.DRAFT and not can_manage_board(user, r.board_id):
            raise PermissionDenied("Resolution not found or access restricted.")
        return r

    @strawberry.field(permission_classes=[IsAuthenticated])
    def pending_votes(self, info: Info) -> list[ResolutionType]:
        """Open resolutions awaiting my vote."""
        user = get_user(info)
        qs = Resolution.objects.filter(status=Resolution.Status.OPEN, board_id__in=visible_board_ids(user)).exclude(votes__voter=user)
        return [r for r in qs.select_related("board") if services.is_eligible(r, user)]


@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def create_resolution(self, info: Info, data: ResolutionInput) -> ResolutionType:
        user = get_user(info)
        assert_can_manage_board(user, data.board_id)
        check_choice(data.resolution_type, Resolution.ResolutionType, "resolution_type")
        check_choice(data.method, Resolution.Method, "method")
        check_choice(data.category, Resolution.Category, "category")
        reason = services.method_disabled_reason(data.method)
        if reason:
            raise ValidationFailed(reason)
        values = strawberry.asdict(data)
        values["reference"] = values["reference"].strip()
        if not values["reference"]:
            raise ValidationFailed("Give the resolution a reference, e.g. RES/BRD/2026/014.")
        if Resolution.objects.filter(reference__iexact=values["reference"]).exists():
            raise ValidationFailed(f"The reference {values['reference']} is already used by another resolution.")
        doc_ids = list(dict.fromkeys(values.pop("supporting_document_ids") or []))
        board_id, meeting_id, item_id = values.pop("board_id"), values.pop("meeting_id"), values.pop("agenda_item_id")
        meeting = _validate_links(board_id, meeting_id, item_id)
        if data.method == Resolution.Method.IN_MEETING and meeting is None:
            raise ValidationFailed("A resolution voted in a meeting must be linked to that meeting.")
        if doc_ids:
            # Supporting papers must be this board's papers (or group-wide library documents)
            # that the drafter can actually see.
            docs = visible_documents(user).filter(pk__in=doc_ids)
            ok = docs.filter(Q(board_id=board_id) | Q(board__isnull=True)).count()
            if ok != len(doc_ids):
                raise ValidationFailed("Supporting papers must belong to the same board (or the group library).")
        with transaction.atomic():
            r = Resolution.objects.create(board_id=board_id, meeting_id=meeting_id, agenda_item_id=item_id,
                                          created_by=user, **values)
            if doc_ids:
                r.supporting_documents.set(doc_ids)
            log_event("RESOLUTION_CREATED", actor=user, obj=r)
        return r

    @strawberry.mutation(permission_classes=[IsAuthenticated],
                         description="Open voting. MC9: a chair or secretary who did not draft the resolution opens it now; "
                                     "the drafter's call submits the opening for approval (reason required) and "
                                     "returns the resolution still in draft, with pendingApproval set.")
    def open_voting(self, info: Info, id: strawberry.ID, closes_at: datetime | None = None,
                    reason: str = "") -> ResolutionType:
        user = get_user(info)
        r = _get(id)
        assert_can_manage_board(user, r.board_id)
        if services.is_drafter(r, user):
            approvals.submit(user, OPEN_VOTING, r, {"closes_at": closes_at}, reason)
            return r
        return services.open_voting(r, user, closes_at)

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def cast_vote(self, info: Info, resolution_id: strawberry.ID, choice: str, comment: str = "") -> VoteType:
        user = get_user(info)
        check_choice(choice, Vote.Choice, "choice")
        with transaction.atomic():
            r = Resolution.objects.select_for_update().select_related("board").get(pk=resolution_id)
            if r.status != Resolution.Status.OPEN:
                raise ValidationFailed("Voting is not open.")
            now = timezone.now()
            deadline = services.circular_deadline(r)
            if (r.closes_at and r.closes_at < now) or (deadline and deadline < now):
                raise ValidationFailed("Voting has closed.")
            if not services.is_eligible(r, user):
                raise PermissionDenied("You are not eligible to vote on this resolution (non-voting or conflicted).")
            if r.votes.filter(voter=user).exists():
                raise ValidationFailed("You have already voted. Votes cannot be changed.")
            try:
                vote = Vote(resolution=r, voter=user, choice=choice, comment=comment)
                vote.save()
            except IntegrityError as exc:
                raise ValidationFailed("You have already voted. Votes cannot be changed.") from exc
            vote.receipt_hash = vote.make_receipt()
            vote.save(update_fields=["receipt_hash"])
        if r.secret_ballot:
            # M06-R8: the audit record must not name the voter. The receipt hash (which only
            # the voter holds) proves the vote was recorded without saying who cast it.
            log_event("VOTE_CAST", actor=None, obj=r, metadata={"receipt": vote.receipt_hash, "secret_ballot": True})
        else:
            log_event("VOTE_CAST", actor=user, obj=r, metadata={"receipt": vote.receipt_hash, "choice": choice})
        return vote

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def close_voting(self, info: Info, id: strawberry.ID, outcome_note: str = "") -> ResolutionType:
        user = get_user(info)
        r = _get(id)
        assert_can_manage_board(user, r.board_id)
        services.close(r, actor=user, outcome_note=outcome_note.strip())
        return r

    @strawberry.mutation(permission_classes=[IsAuthenticated],
                         description="Withdraw. MC9: the drafter's call submits the withdrawal for approval instead.")
    def withdraw_resolution(self, info: Info, id: strawberry.ID, reason: str) -> ResolutionType:
        user = get_user(info)
        r = _get(id)
        assert_can_manage_board(user, r.board_id)
        if services.is_drafter(r, user):
            if not reason.strip():
                raise ValidationFailed("A reason is required to withdraw a resolution.")
            approvals.submit(user, WITHDRAW, r, {}, reason)
            return r
        return services.withdraw(r, user, reason)
