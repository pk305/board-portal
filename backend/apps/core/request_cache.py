"""Per-request memo for permission lookups made once per row (no N+1 on list screens).

List screens ask the same question for every row, e.g. "may this user manage
board X?" for each paper, or "does this user hold designation Y?" for each item
in the approvals inbox. Each answer is one SQL query, so a list of 300 papers
cost 300 identical queries (found by apps/core/tests/test_performance.py).

`ReadOnlyRequestCache` (a GraphQL schema extension) opens a cache for the
duration of a query operation only. Mutations get no cache, so a mutation that
changes a seat or designation and then checks it always sees the database.
Outside a GraphQL query (Celery, management commands, direct calls in tests)
`memo` simply calls the function.
"""
from __future__ import annotations

from contextvars import ContextVar
from typing import Callable, Hashable, TypeVar

from strawberry.types.graphql import OperationType
from strawberry.extensions import SchemaExtension

T = TypeVar("T")

_cache: ContextVar[dict | None] = ContextVar("portal_request_cache", default=None)


def memo_active() -> bool:
    """True inside a GraphQL query operation (where `memo` caches)."""
    return _cache.get() is not None


def memo(key: Hashable, compute: Callable[[], T]) -> T:
    cache = _cache.get()
    if cache is None:
        return compute()
    if key not in cache:
        cache[key] = compute()
    return cache[key]


class ReadOnlyRequestCache(SchemaExtension):
    def on_execute(self):
        if self.execution_context.operation_type != OperationType.QUERY:
            yield
            return
        token = _cache.set({})
        try:
            yield
        finally:
            _cache.reset(token)
