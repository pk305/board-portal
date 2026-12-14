"""Audit every GraphQL mutation (S2) without leaking secrets or anonymous answers.

- Variables are redacted recursively: any key, at any depth, whose name looks
  like a credential (password, code, token, secret, otp ...) is replaced by "***";
  so is any variable bound to such an argument or input field in the document
  (clients choose variable names, e.g. `login(password: $p)`).
- castVote (secret ballot, M06) and submitEvaluation (anonymous evaluations,
  M09-R1) are not logged here at all; their services log them. Root field
  names are read from the parsed document, not the client-chosen operation name.
"""
import re

from graphql import ArgumentNode, ObjectFieldNode, OperationDefinitionNode, VariableNode, Visitor, visit
from strawberry.extensions import SchemaExtension

from .services import log_event

REDACTED = "***"

# Matched case-insensitively against camelCase / snake_case key names.
_SENSITIVE_KEY = re.compile(r"pass(word)?|secret|token|code|otp|answer|response|credential|signature|pin$", re.I)

# Root mutation fields this extension never logs at all - not the actor, not the
# variables, not even that the operation ran. Their services write their own,
# deliberately minimal, audit records:
#   castVote          secret ballot (M06): VOTE_CAST with no actor, only receipt
#   submitEvaluation  anonymous evaluations (M09-R1): answers never logged
# An operation containing any of these is skipped as a whole.
NOT_LOGGED = {"castVote", "submitEvaluation"}


def redact(value):
    """Return a copy of `value` with sensitive keys masked at every depth."""
    if isinstance(value, dict):
        return {k: (REDACTED if _SENSITIVE_KEY.search(str(k)) else redact(v)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(v) for v in value]
    return value


class _SensitiveVariableFinder(Visitor):
    """Variables bound to a sensitive argument / input field, whatever the client named them."""

    def __init__(self):
        super().__init__()
        self.names: set[str] = set()

    def _check(self, node):
        if _SENSITIVE_KEY.search(node.name.value):
            visit(node.value, _AllVariables(self.names))

    def enter_argument(self, node: ArgumentNode, *_):
        self._check(node)

    def enter_object_field(self, node: ObjectFieldNode, *_):
        self._check(node)


class _AllVariables(Visitor):
    def __init__(self, names: set[str]):
        super().__init__()
        self.names = names

    def enter_variable(self, node: VariableNode, *_):
        self.names.add(node.name.value)


def redact_variables(document, variables: dict) -> dict:
    """Redact by key name at any depth, and every variable bound to a sensitive argument."""
    bound = set()
    if document is not None:
        finder = _SensitiveVariableFinder()
        visit(document, finder)
        bound = finder.names
    return {k: (REDACTED if k in bound else v) for k, v in redact(variables).items()}


def root_fields(execution_context) -> list[str]:
    doc = getattr(execution_context, "graphql_document", None)
    if doc is None:
        return []
    name = execution_context.operation_name
    for definition in doc.definitions:
        if isinstance(definition, OperationDefinitionNode) and (name is None or (definition.name and definition.name.value == name)):
            return [getattr(sel, "name", None).value for sel in definition.selection_set.selections if getattr(sel, "name", None)]
    return []


class AuditMutationsExtension(SchemaExtension):
    """Logs every GraphQL mutation (root fields, redacted variables, outcome)."""

    def on_execute(self):
        yield
        ctx = self.execution_context
        op = ctx.operation_type
        if op is None or op.value != "mutation":
            return
        request = ctx.context.request
        user = getattr(request, "user", None)
        fields = root_fields(ctx)
        if NOT_LOGGED.intersection(fields):
            return
        withheld = not fields  # document unavailable: do not guess what the variables are
        variables = {"withheld": True} if withheld else redact_variables(getattr(ctx, "graphql_document", None), ctx.variables or {})
        errors = [str(e.message) for e in (ctx.result.errors or [])] if ctx.result else []
        log_event(
            "GRAPHQL_MUTATION",
            actor=user,
            metadata={"operation": ctx.operation_name, "fields": fields, "variables": variables, "errors": errors[:5]},
        )
 