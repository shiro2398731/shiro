"""Representation grammar and layer ownership (2026-12-10)."""
from __future__ import annotations

import copy
from dataclasses import dataclass
from enum import Enum

from .state import InfoState, RepresentationKind


class Owner(str, Enum):
    WORKSPACE = "workspace"
    LONG_TERM = "long_term"
    META = "meta"
    EXIT = "exit"


class OwnershipError(Exception):
    pass


class InvalidRepresentation(Exception):
    pass


@dataclass(frozen=True)
class GrammarIssue:
    code: str
    field: str
    message: str


def validate(state: InfoState) -> list[GrammarIssue]:
    issues: list[GrammarIssue] = []
    kind = state.kind
    if not state.handle:
        issues.append(GrammarIssue("missing_handle", "handle",
                                   "representation needs a handle"))
    if state.version < 1:
        issues.append(GrammarIssue("bad_version", "version",
                                   "version must be >= 1"))
    if kind == RepresentationKind.ATOM:
        if state.content is None:
            issues.append(GrammarIssue("empty_atom", "content",
                                       "atom needs content"))
        if state.refs:
            issues.append(GrammarIssue("atom_refs", "refs",
                                       "atom must not carry refs"))
    elif kind == RepresentationKind.SEQUENCE:
        if not state.refs and not isinstance(state.content, (list, tuple)):
            issues.append(GrammarIssue("bad_sequence", "content",
                                       "sequence needs refs or a sequence content"))
    elif kind == RepresentationKind.RELATION:
        if len(state.refs) < 2:
            issues.append(GrammarIssue("thin_relation", "refs",
                                       "relation needs at least two refs"))
        if not isinstance(state.content, (str, dict)):
            issues.append(GrammarIssue("bad_relation", "content",
                                       "relation content must be str or dict"))
    elif kind == RepresentationKind.TRACE:
        if not state.provenance:
            issues.append(GrammarIssue("trace_source", "provenance",
                                       "trace needs provenance"))
    elif kind == RepresentationKind.GOAL:
        if state.content is None:
            issues.append(GrammarIssue("empty_goal", "content",
                                       "goal needs a target/content"))
    elif kind == RepresentationKind.MARKER:
        if state.refs:
            issues.append(GrammarIssue("marker_refs", "refs",
                                       "marker must not carry refs"))
    return issues


class StateStore:
    """Single owner per handle; no layer silently overwrites another's state."""

    def __init__(self):
        self._items: dict[str, tuple[Owner, InfoState]] = {}

    def register(self, state: InfoState, owner: Owner) -> str:
        issues = validate(state)
        if issues:
            raise InvalidRepresentation(issues[0].code)
        key = state.handle
        if key in self._items:
            raise OwnershipError("handle already registered")
        state.version = 1
        self._items[key] = (owner, copy.deepcopy(state))
        return key

    def read(self, handle: str) -> InfoState:
        row = self._items.get(str(handle))
        if row is None:
            raise KeyError(handle)
        return copy.deepcopy(row[1])

    def write(self, handle: str, state: InfoState, actor: Owner) -> InfoState:
        row = self._items.get(str(handle))
        if row is None:
            raise KeyError(handle)
        owner, current = row
        if actor != owner:
            raise OwnershipError(f"actor={actor.value} owner={owner.value}")
        if not current.mutable:
            raise OwnershipError("state is immutable")
        state.handle = str(handle)
        state.version = int(current.version) + 1
        self._items[str(handle)] = (owner, copy.deepcopy(state))
        return copy.deepcopy(state)

    def owner_of(self, handle: str) -> Owner:
        row = self._items.get(str(handle))
        if row is None:
            raise KeyError(handle)
        return row[0]

    def snapshot(self) -> dict:
        return {k: copy.deepcopy(v[1]) for k, v in self._items.items()}

    def restore(self, snapshot: dict) -> None:
        self._items = {str(k): (Owner.LONG_TERM, copy.deepcopy(v))
                       for k, v in snapshot.items()}

    def __len__(self) -> int:
        return len(self._items)
