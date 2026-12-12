from django.db.models import Q, QuerySet

from apps.core.errors import PermissionDenied
from apps.core.permissions import Role
from apps.entities.access import current_memberships, managed_board_ids, visible_board_ids

from .models import Document


def visible_documents(user) -> QuerySet:
    """Need-to-know filter for board papers.

    - must belong to a board the user currently sits on (or be group-wide)
    - meeting papers are hidden until the pack is published, except to chair/secretary
    - papers on confidential agenda items are only for voting members and board managers (M03-R6)
    - a presenter always sees the papers they uploaded to an item they present (W3 step 1)
    - papers on agenda items where the user is recused (conflict of interest) are hidden
    """
    qs = Document.objects.alive()
    if not user or not user.is_authenticated:
        return qs.none()
    if user.role == Role.AUDITOR:
        # "Auditor: read all papers" (document 02 M04); unpublished packs stay with the secretariat.
        return qs.filter(Q(meeting__isnull=True) | Q(meeting__pack_published_at__isnull=False))
    managed = managed_board_ids(user)
    # Same rule as apps.meetings.services.visible_agenda_items, as a cross-meeting queryset filter.
    voting_boards = current_memberships(user).filter(is_voting=True).exclude(
        position__in=("SECRETARY", "INVITEE")).values("board_id")
    member_rule = (
        (Q(board__isnull=True) | Q(board_id__in=visible_board_ids(user)))
        & (Q(meeting__isnull=True) | Q(meeting__pack_published_at__isnull=False) | Q(board_id__in=managed))
        & (Q(agenda_item__isnull=True) | Q(agenda_item__is_confidential=False)
           | Q(board_id__in=managed) | Q(board_id__in=voting_boards))
    )
    own_presented_paper = Q(author=user, agenda_item__presenter=user)
    return qs.filter(member_rule | own_presented_paper).exclude(agenda_item__recused_users=user).distinct()


def get_document_for(user, document_id) -> Document:
    doc = visible_documents(user).filter(pk=document_id).first()
    if not doc:
        raise PermissionDenied("Document not found or access restricted.")
    return doc
