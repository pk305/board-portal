"""MC6 / MC7 maker-checker actions (doc 02 M04-R9, M04-R11, "Maker-checker rules").

- MC6 dispose of a record past its retention date: the company secretary submits
  (board secretary, or a company secretary for group-wide records); Group Legal
  approves. Approval archives the record and records the disposal approval; the
  file and its history are kept (soft delete only, S5). Legal hold and retention
  are checked again when Group Legal approves.
- MC7 remove a legal hold: whoever manages the record's holds (board chair or
  secretary; administrators for group-wide records) submits; Group Legal approves.
  Placing a hold is not held for approval: it protects the record.

Nobody approves their own request, whatever designations they hold (MC-R1). With
no Group Legal designated, the engine routes to the Group Company Secretary, or
the Group CEO when the GCS is the maker (MC-R7).
"""
from django.utils import timezone

from apps.accounts.designations import Designation, users_with_designation
from apps.approvals.registry import ApprovalAction, register
from apps.audit.services import log_event

from . import services
from .models import Document


class _RecordAction(ApprovalAction):
    model = Document

    def eligible_checkers(self, req):
        return users_with_designation(Designation.GROUP_LEGAL)

    def target_label(self, target, payload):
        return f"{target.title} ({target.board.name})" if target.board_id else f"{target.title} (group library)"

    def board_for(self, target, payload):
        return target.board

    def _locked(self, req) -> Document:
        return Document.objects.select_for_update().get(pk=req.object_id)

    def _record_rows(self, doc):
        if doc is None:
            return []
        return [
            ("Record", doc.title, doc.title),
            ("Type", doc.get_doc_type_display(), doc.get_doc_type_display()),
            ("Classification", doc.get_classification_display(), doc.get_classification_display()),
            ("Board", doc.board.name if doc.board_id else "Group library", doc.board.name if doc.board_id else "Group library"),
        ]


@register
class DisposeRecord(_RecordAction):
    code = "MC6_DISPOSE_RECORD"
    rule = "MC6"
    title = "Dispose of a record past its retention date"
    effect_note = ("On approval the record is archived and the disposal approval is recorded against it. "
                   "Nothing is destroyed: the file and its history stay in the records store. "
                   "If the record is put under legal hold first, the approval is refused.")

    def can_submit(self, user, target) -> bool:
        return target is not None and services.can_submit_disposal(user, target)

    def validate(self, maker, target, payload):
        services.assert_disposable(target)
        return {"retention_until": target.retention_until.isoformat()}

    def snapshot(self, target) -> dict:
        # legal_hold is deliberately left out: a hold placed meanwhile makes the approval fail with that reason.
        return {"retention_until": target.retention_until, "disposal_approved": bool(target.disposal_approved_at)}

    def describe(self, req):
        doc = req.target
        return [
            *self._record_rows(doc),
            ("Retention date", req.before.get("retention_until"), req.payload.get("retention_until")),
            ("Disposal", "Retained", "Disposal approved; record archived"),
        ]

    def apply(self, req, checker):
        doc = self._locked(req)
        services.assert_disposable(doc)
        now = timezone.now()
        doc.disposal_approved_at, doc.disposal_approved_by, doc.deleted_at = now, checker, doc.deleted_at or now
        doc.save(update_fields=["disposal_approved_at", "disposal_approved_by", "deleted_at", "updated_at"])
        log_event("DOCUMENT_DISPOSAL_APPROVED", actor=checker, obj=doc, metadata={
            "retention_until": doc.retention_until.isoformat(), "maker": str(req.maker_id),
            "maker_email": req.maker.email, "approval_request": str(req.pk), "rule": "MC6"})
        return {"message": f"Disposal approved. {doc.title} has been archived."}


@register
class RemoveLegalHold(_RecordAction):
    code = "MC7_REMOVE_LEGAL_HOLD"
    rule = "MC7"
    title = "Remove a legal hold"
    effect_note = "On approval the legal hold is lifted: the record can again be archived or disposed of under its retention date."

    def can_submit(self, user, target) -> bool:
        return target is not None and services.can_manage_record(user, target)

    def validate(self, maker, target, payload):
        services.assert_hold_removable(target)
        return {"legal_hold": False}

    def snapshot(self, target) -> dict:
        return {"legal_hold": target.legal_hold}

    def describe(self, req):
        return [*self._record_rows(req.target), ("Legal hold", "On", "Off")]

    def apply(self, req, checker):
        doc = self._locked(req)
        services.assert_hold_removable(doc)
        doc.legal_hold = False
        doc.save(update_fields=["legal_hold", "updated_at"])
        log_event("LEGAL_HOLD_OFF", actor=checker, obj=doc, metadata={
            "maker": str(req.maker_id), "maker_email": req.maker.email, "approval_request": str(req.pk), "rule": "MC7"})
        return {"message": f"Legal hold removed from {doc.title}."}
