#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PASS IT FORWARD v0.3 — evidence-linked flow reconstruction.

Python >= 3.10, standard library only.

The module records and compares flows. It does not judge participants or decide
whether a system, action, or outcome is good or bad.

Core boundaries:
* OBSERVATION != INTERPRETATION != HYPOTHESIS.
* DECLARATION != EXECUTION.
* caused_by contains explicit links; causality is never inferred.
* text comparisons are lexical heuristics, not semantic understanding.
* behavior records describe observable actions and neutral pattern labels only.
* economic summaries are gross categorized totals; no netting or currency conversion.
* no next event means UNKNOWN continuation, not a proven stop.
* missing evidence is reported; external sources are not authenticated automatically.
* no diagnosis, verdict, blame assignment, or automatic repair recommendation.
"""
from __future__ import annotations

import hashlib
import heapq
import json
import re
import unicodedata
from collections import defaultdict
from collections.abc import Mapping as ABCMapping
from dataclasses import dataclass, fields, is_dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from enum import Enum
from types import MappingProxyType
from typing import Iterable, Optional

__version__ = "0.3.0"
SCHEMA = "pass-it-forward.report.v2"


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class EpistemicStatus(str, Enum):
    OBSERVED = "OBSERVED"
    DOCUMENTED = "DOCUMENTED"
    INTERPRETATION = "INTERPRETATION"
    HYPOTHESIS = "HYPOTHESIS"
    UNKNOWN = "UNKNOWN"


class ObjectKind(str, Enum):
    INFO = "INFO"
    TASK = "TASK"
    DOCUMENT = "DOCUMENT"
    PRODUCT = "PRODUCT"
    WASTE = "WASTE"
    MONEY = "MONEY"
    RESOURCE = "RESOURCE"
    RESPONSIBILITY = "RESPONSIBILITY"
    LIVING_ORGANISM = "LIVING_ORGANISM"
    OTHER = "OTHER"


class EconomicKind(str, Enum):
    PROFIT = "PROFIT"
    COST = "COST"
    LOSS = "LOSS"


class ContinuationStatus(str, Enum):
    UNKNOWN = "UNKNOWN_CONTINUATION"
    TERMINAL_OBSERVED = "TERMINAL_OBSERVED"


class DeltaType(str, Enum):
    MATCH = "MATCH"
    STATUS_BEFORE_DELTA = "STATUS_BEFORE_DELTA"
    STATUS_AFTER_DELTA = "STATUS_AFTER_DELTA"
    CONTENT_DELTA = "CONTENT_DELTA"
    SIMPLIFIED_CANDIDATE = "SIMPLIFIED_CANDIDATE"
    EXPANDED_CANDIDATE = "EXPANDED_CANDIDATE"
    OMITTED = "OMITTED"
    MEANING_SHIFT_CANDIDATE = "MEANING_SHIFT_CANDIDATE"
    MISSING_DECLARED_MEANING = "MISSING_DECLARED_MEANING"
    MISSING_OBSERVED_MEANING = "MISSING_OBSERVED_MEANING"
    MISSING_DECLARED = "MISSING_DECLARED"
    MISSING_OBSERVED = "MISSING_OBSERVED"


class BehaviorPattern(str, Enum):
    STEP_OMITTED = "STEP_OMITTED"
    INFORMATION_NOT_FORWARDED = "INFORMATION_NOT_FORWARDED"
    COST_SHIFTED = "COST_SHIFTED"
    BENEFIT_CONCENTRATED = "BENEFIT_CONCENTRATED"
    FEEDBACK_NOT_ACTED_ON = "FEEDBACK_NOT_ACTED_ON"
    LOCAL_OPTIMIZATION = "LOCAL_OPTIMIZATION"
    DEPENDENCY_CREATED = "DEPENDENCY_CREATED"
    OTHER = "OTHER"


class ScopeKind(str, Enum):
    PARTICIPANT = "PARTICIPANT"
    OBJECT = "OBJECT"
    EVENT = "EVENT"


class ConstraintKind(str, Enum):
    PHYSICAL = "PHYSICAL"
    TECHNOLOGICAL = "TECHNOLOGICAL"
    FINANCIAL = "FINANCIAL"
    LEGAL = "LEGAL"
    ORGANIZATIONAL = "ORGANIZATIONAL"
    INFORMATIONAL = "INFORMATIONAL"
    TEMPORAL = "TEMPORAL"
    COORDINATION = "COORDINATION"
    OTHER = "OTHER"


class ConstraintStatus(str, Enum):
    SATISFIED = "SATISFIED"
    VIOLATED = "VIOLATED"
    UNKNOWN = "UNKNOWN"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _text(name: str, value: object, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be str")
    if not allow_empty and not value.strip():
        raise ValueError(f"{name} must not be empty")
    return value


def _optional_text(name: str, value: Optional[str]) -> Optional[str]:
    if value is not None:
        _text(name, value, allow_empty=True)
    return value


def _enum(name: str, value: object, enum_type: type[Enum]) -> None:
    if not isinstance(value, enum_type):
        raise TypeError(f"{name} must be {enum_type.__name__}")


def _refs(name: str, values: Iterable[str]) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        raise TypeError(f"{name} must be an iterable of IDs, not a string")
    try:
        result = tuple(values)
    except TypeError as exc:
        raise TypeError(f"{name} must be iterable") from exc

    for value in result:
        _text(name, value)
    if len(result) != len(set(result)):
        raise ValueError(f"{name} must not contain duplicate IDs")
    return result


def _utc_timestamp(name: str, value: str) -> str:
    _text(name, value)
    normalized = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(f"{name} must be an ISO-8601 timestamp") from exc

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{name} must include a timezone, e.g. +00:00 or Z")

    return (
        parsed.astimezone(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def normalize(text: str) -> str:
    """Case/Unicode/whitespace normalization only; punctuation is preserved."""
    if not isinstance(text, str):
        raise TypeError("text must be str")
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def _tokens(text: str) -> list[str]:
    return re.findall(r"\w+", normalize(text), flags=re.UNICODE)


def _is_subsequence(shorter: list[str], longer: list[str]) -> bool:
    if not shorter:
        return False
    pos = 0
    for token in longer:
        if token == shorter[pos]:
            pos += 1
            if pos == len(shorter):
                return True
    return False


def _jsonable(value):
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Decimal):
        return format(value, "f")
    if is_dataclass(value) and not isinstance(value, type):
        return {f.name: _jsonable(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, ABCMapping):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_jsonable(v) for v in value]
    return value


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class EvidenceRef:
    evidence_id: str
    source_type: str
    locator: str
    retrieved_at: Optional[str] = None
    content_hash: Optional[str] = None

    def __post_init__(self):
        _text("evidence_id", self.evidence_id)
        _text("source_type", self.source_type)
        _text("locator", self.locator)

        if self.retrieved_at is not None:
            object.__setattr__(
                self, "retrieved_at", _utc_timestamp("retrieved_at", self.retrieved_at)
            )

        if self.content_hash is not None:
            value = _text("content_hash", self.content_hash).lower()
            if value.startswith("sha256:"):
                value = value[7:]
            if not re.fullmatch(r"[0-9a-f]{64}", value):
                raise ValueError("content_hash must be a 64-character SHA-256 hex digest")
            object.__setattr__(self, "content_hash", f"sha256:{value}")

    def verifies(self, raw: bytes) -> bool:
        """Verify supplied bytes; does not fetch or authenticate the source."""
        if self.content_hash is None:
            return False
        return "sha256:" + hashlib.sha256(raw).hexdigest() == self.content_hash


@dataclass(frozen=True)
class Participant:
    participant_id: str
    name: str
    level: str = "unknown"
    kind: str = "person"
    parent_id: Optional[str] = None

    def __post_init__(self):
        for name in ("participant_id", "name", "level", "kind"):
            _text(name, getattr(self, name))
        if self.parent_id is not None:
            _text("parent_id", self.parent_id)


@dataclass(frozen=True)
class ParticipantRelation:
    relation_id: str
    source_id: str
    target_id: str
    relation_type: str
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self):
        for name in ("relation_id", "source_id", "target_id", "relation_type"):
            _text(name, getattr(self, name))
        object.__setattr__(self, "evidence_refs", _refs("evidence_refs", self.evidence_refs))


@dataclass(frozen=True)
class FlowObject:
    object_id: str
    kind: ObjectKind
    description: str

    def __post_init__(self):
        _text("object_id", self.object_id)
        _text("description", self.description)
        _enum("kind", self.kind, ObjectKind)


@dataclass(frozen=True)
class Record:
    """One declared or observed snapshot. Empty content is permitted."""
    content: str
    status_before: str
    status_after: str
    meaning: Optional[str] = None
    timestamp: Optional[str] = None
    evidence_refs: tuple[str, ...] = ()
    epistemic_status: EpistemicStatus = EpistemicStatus.OBSERVED

    def __post_init__(self):
        _text("content", self.content, allow_empty=True)
        _text("status_before", self.status_before)
        _text("status_after", self.status_after)
        _optional_text("meaning", self.meaning)
        _enum("epistemic_status", self.epistemic_status, EpistemicStatus)

        # Store interpretations separately instead of hiding them in a Record.
        if self.epistemic_status is EpistemicStatus.INTERPRETATION:
            raise ValueError("use Interpretation for interpretive claims")

        if self.timestamp is not None:
            object.__setattr__(
                self, "timestamp", _utc_timestamp("record.timestamp", self.timestamp)
            )
        object.__setattr__(self, "evidence_refs", _refs("evidence_refs", self.evidence_refs))


@dataclass(frozen=True)
class FlowEvent:
    event_id: str
    object_id: str
    source_id: str
    receiver_id: str
    level: str
    timestamp: str
    declared: Optional[Record] = None
    observed: Optional[Record] = None
    action_taken: Optional[str] = None
    feedback: Optional[str] = None
    caused_by: tuple[str, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    continuation_status: ContinuationStatus = ContinuationStatus.UNKNOWN

    def __post_init__(self):
        for name in (
            "event_id", "object_id", "source_id", "receiver_id", "level"
        ):
            _text(name, getattr(self, name))

        object.__setattr__(self, "timestamp", _utc_timestamp("timestamp", self.timestamp))

        if self.declared is not None and not isinstance(self.declared, Record):
            raise TypeError("declared must be Record or None")
        if self.observed is not None and not isinstance(self.observed, Record):
            raise TypeError("observed must be Record or None")
        if self.declared is None and self.observed is None:
            raise ValueError("event requires a declared or observed record")
        if self.declared is not None and self.declared.epistemic_status is not EpistemicStatus.DOCUMENTED:
            raise ValueError("declared record must use EpistemicStatus.DOCUMENTED")
        _enum("continuation_status", self.continuation_status, ContinuationStatus)

        _optional_text("action_taken", self.action_taken)
        _optional_text("feedback", self.feedback)
        object.__setattr__(self, "caused_by", _refs("caused_by", self.caused_by))
        object.__setattr__(self, "evidence_refs", _refs("evidence_refs", self.evidence_refs))


@dataclass(frozen=True)
class Interpretation:
    interpretation_id: str
    event_id: str
    interpreter_id: str
    source_content: str
    interpreted_content: str
    frame: str
    evidence_refs: tuple[str, ...]
    epistemic_status: EpistemicStatus = EpistemicStatus.INTERPRETATION

    def __post_init__(self):
        for name in ("interpretation_id", "event_id", "interpreter_id", "frame"):
            _text(name, getattr(self, name))
        _text("source_content", self.source_content, allow_empty=True)
        _text("interpreted_content", self.interpreted_content, allow_empty=True)
        _enum("epistemic_status", self.epistemic_status, EpistemicStatus)

        if self.epistemic_status not in (
            EpistemicStatus.INTERPRETATION, EpistemicStatus.HYPOTHESIS
        ):
            raise ValueError("Interpretation must be INTERPRETATION or HYPOTHESIS")

        refs = _refs("evidence_refs", self.evidence_refs)
        if not refs:
            raise ValueError("Interpretation requires evidence_refs")
        object.__setattr__(self, "evidence_refs", refs)


@dataclass(frozen=True)
class EconomicImpact:
    impact_id: str
    event_id: str
    kind: EconomicKind
    amount: Decimal | int | float | str
    unit: str
    bearer_id: str
    counterparty_id: Optional[str] = None
    evidence_refs: tuple[str, ...] = ()
    notes: str = ""

    def __post_init__(self):
        for name in ("impact_id", "event_id", "unit", "bearer_id"):
            _text(name, getattr(self, name))
        _enum("kind", self.kind, EconomicKind)
        _optional_text("counterparty_id", self.counterparty_id)
        _text("notes", self.notes, allow_empty=True)

        if isinstance(self.amount, bool):
            raise TypeError("amount must not be bool")
        try:
            amount = Decimal(str(self.amount))
        except (InvalidOperation, ValueError) as exc:
            raise ValueError("amount must be a valid decimal number") from exc

        if not amount.is_finite() or amount < 0:
            raise ValueError("amount must be finite and >= 0")
        object.__setattr__(self, "amount", amount)

        refs = _refs("evidence_refs", self.evidence_refs)
        if not refs:
            raise ValueError("EconomicImpact requires evidence_refs")
        object.__setattr__(self, "evidence_refs", refs)


@dataclass(frozen=True)
class BehaviorObservation:
    """An evidenced action; candidate lenses remain hypotheses, not diagnoses."""
    observation_id: str
    participant_id: str
    event_ids: tuple[str, ...]
    observed_action: str
    pattern: BehaviorPattern
    evidence_refs: tuple[str, ...]
    def __post_init__(self):
        for name in ("observation_id", "participant_id", "observed_action"):
            _text(name, getattr(self, name))
        _enum("pattern", self.pattern, BehaviorPattern)

        event_ids = _refs("event_ids", self.event_ids)
        if not event_ids:
            raise ValueError("BehaviorObservation requires at least one event_id")
        object.__setattr__(self, "event_ids", event_ids)

        refs = _refs("evidence_refs", self.evidence_refs)
        if not refs:
            raise ValueError("BehaviorObservation requires evidence_refs")
        object.__setattr__(self, "evidence_refs", refs)


@dataclass(frozen=True)
class ProblemFraming:
    """Compares two documented descriptions; does not claim to know the 'true' problem."""
    problem_id: str
    observed_condition: str
    defined_problem: str
    evidence_refs: tuple[str, ...]
    event_ids: tuple[str, ...] = ()
    defined_by: Optional[str] = None

    def __post_init__(self):
        for name in ("problem_id", "observed_condition", "defined_problem"):
            _text(name, getattr(self, name))
        _optional_text("defined_by", self.defined_by)

        refs = _refs("evidence_refs", self.evidence_refs)
        if not refs:
            raise ValueError("ProblemFraming requires evidence_refs")
        object.__setattr__(self, "evidence_refs", refs)
        object.__setattr__(self, "event_ids", _refs("event_ids", self.event_ids))

    def text_differs(self) -> bool:
        """Lexical difference only; not a semantic diagnosis."""
        return normalize(self.observed_condition) != normalize(self.defined_problem)


@dataclass(frozen=True)
class ConstraintRecord:
    """A recorded assessment; the module does not infer SATISFIED/VIOLATED."""
    constraint_id: str
    scope_kind: ScopeKind
    scope_id: str
    kind: ConstraintKind
    description: str
    declared_limit: str
    status: ConstraintStatus
    evidence_refs: tuple[str, ...]
    observed_value: Optional[str] = None
    unit: Optional[str] = None
    event_ids: tuple[str, ...] = ()

    def __post_init__(self):
        for name in ("constraint_id", "scope_id", "description", "declared_limit"):
            _text(name, getattr(self, name))
        _enum("scope_kind", self.scope_kind, ScopeKind)
        _enum("kind", self.kind, ConstraintKind)
        _enum("status", self.status, ConstraintStatus)
        _optional_text("observed_value", self.observed_value)
        _optional_text("unit", self.unit)

        if self.status is not ConstraintStatus.UNKNOWN and self.observed_value is None:
            raise ValueError("a known constraint status requires observed_value")

        refs = _refs("evidence_refs", self.evidence_refs)
        if not refs:
            raise ValueError("ConstraintRecord requires evidence_refs")
        object.__setattr__(self, "evidence_refs", refs)
        object.__setattr__(self, "event_ids", _refs("event_ids", self.event_ids))


@dataclass(frozen=True)
class DeltaReport:
    event_id: str
    delta_types: tuple[DeltaType, ...]
    details: str
    evidence_refs: tuple[str, ...]
    is_heuristic: bool

    @property
    def traceable(self) -> bool:
        return bool(self.evidence_refs)


@dataclass(frozen=True)
class ValidationIssue:
    severity: str
    code: str
    entity_id: str
    message: str


# ---------------------------------------------------------------------------
# Declaration vs execution
# ---------------------------------------------------------------------------

def compare_event(event: FlowEvent) -> DeltaReport:
    d, o = event.declared, event.observed
    refs = set(event.evidence_refs)
    if d is not None:
        refs.update(d.evidence_refs)
    if o is not None:
        refs.update(o.evidence_refs)

    deltas: list[DeltaType] = []
    details: list[str] = []
    heuristic = False

    if d is None:
        deltas.append(DeltaType.MISSING_DECLARED)
        details.append("declared record missing")
    if o is None:
        deltas.append(DeltaType.MISSING_OBSERVED)
        details.append("observed record missing")

    if d is not None and o is not None:
        if normalize(d.status_before) != normalize(o.status_before):
            deltas.append(DeltaType.STATUS_BEFORE_DELTA)
            details.append("status_before differs")
        if normalize(d.status_after) != normalize(o.status_after):
            deltas.append(DeltaType.STATUS_AFTER_DELTA)
            details.append("status_after differs")

        dc, oc = normalize(d.content), normalize(o.content)
        if dc != oc:
            if not o.content.strip():
                deltas.append(DeltaType.OMITTED)
                details.append("observed content is empty")
            elif not d.content.strip():
                deltas.append(DeltaType.EXPANDED_CANDIDATE)
                details.append("observed content exists but declared content is empty")
                heuristic = True
            else:
                dt, ot = _tokens(d.content), _tokens(o.content)
                if len(ot) < len(dt) and _is_subsequence(ot, dt):
                    deltas.append(DeltaType.SIMPLIFIED_CANDIDATE)
                    details.append("observed tokens form an ordered subset; review manually")
                    heuristic = True
                elif len(dt) < len(ot) and _is_subsequence(dt, ot):
                    deltas.append(DeltaType.EXPANDED_CANDIDATE)
                    details.append("declared tokens form an ordered subset; review manually")
                    heuristic = True
                else:
                    deltas.append(DeltaType.CONTENT_DELTA)
                    details.append("normalized text differs; semantic effect not inferred")

        if d.meaning is None and o.meaning is not None:
            deltas.append(DeltaType.MISSING_DECLARED_MEANING)
            details.append("declared meaning unavailable")
        elif d.meaning is not None and o.meaning is None:
            deltas.append(DeltaType.MISSING_OBSERVED_MEANING)
            details.append("observed meaning unavailable")
        elif d.meaning is not None and o.meaning is not None:
            if normalize(d.meaning) != normalize(o.meaning):
                deltas.append(DeltaType.MEANING_SHIFT_CANDIDATE)
                details.append("meaning labels differ; review manually")
                heuristic = True

    if not deltas:
        deltas.append(DeltaType.MATCH)
        details.append("recorded comparable fields match; this is not proof of semantic equivalence")

    return DeltaReport(
        event_id=event.event_id,
        delta_types=tuple(deltas),
        details="; ".join(details),
        evidence_refs=tuple(sorted(refs)),
        is_heuristic=heuristic,
    )


# ---------------------------------------------------------------------------
# Flow engine
# ---------------------------------------------------------------------------

class FlowEngine:
    def __init__(self):
        self._evidence: dict[str, EvidenceRef] = {}
        self._participants: dict[str, Participant] = {}
        self._relations: dict[str, ParticipantRelation] = {}
        self._objects: dict[str, FlowObject] = {}
        self._events: dict[str, FlowEvent] = {}
        self._interpretations: dict[str, Interpretation] = {}
        self._impacts: dict[str, EconomicImpact] = {}
        self._behaviors: dict[str, BehaviorObservation] = {}
        self._problems: dict[str, ProblemFraming] = {}
        self._constraints: dict[str, ConstraintRecord] = {}

    # Read-only views prevent callers from bypassing add_* uniqueness checks.
    @property
    def evidence(self):
        return MappingProxyType(self._evidence)

    @property
    def participants(self):
        return MappingProxyType(self._participants)

    @property
    def relations(self):
        return MappingProxyType(self._relations)

    @property
    def objects(self):
        return MappingProxyType(self._objects)

    @property
    def events(self):
        return MappingProxyType(self._events)

    @property
    def interpretations(self):
        return MappingProxyType(self._interpretations)

    @property
    def economic_impacts(self):
        return MappingProxyType(self._impacts)

    @property
    def behavior_observations(self):
        return MappingProxyType(self._behaviors)

    @property
    def problem_framings(self):
        return MappingProxyType(self._problems)

    @property
    def constraints(self):
        return MappingProxyType(self._constraints)

    @staticmethod
    def _insert(store: dict, item_id: str, item, expected_type: type) -> None:
        if not isinstance(item, expected_type):
            raise TypeError(f"expected {expected_type.__name__}")
        if item_id in store:
            raise ValueError(f"duplicate ID: {item_id}")
        store[item_id] = item

    def add_evidence(self, item: EvidenceRef) -> None:
        self._insert(self._evidence, item.evidence_id, item, EvidenceRef)

    def add_participant(self, item: Participant) -> None:
        self._insert(self._participants, item.participant_id, item, Participant)

    def add_relation(self, item: ParticipantRelation) -> None:
        self._insert(self._relations, item.relation_id, item, ParticipantRelation)

    def add_object(self, item: FlowObject) -> None:
        self._insert(self._objects, item.object_id, item, FlowObject)

    def add_event(self, item: FlowEvent) -> None:
        self._insert(self._events, item.event_id, item, FlowEvent)

    def add_interpretation(self, item: Interpretation) -> None:
        self._insert(self._interpretations, item.interpretation_id, item, Interpretation)

    def add_economic_impact(self, item: EconomicImpact) -> None:
        self._insert(self._impacts, item.impact_id, item, EconomicImpact)

    def add_behavior_observation(self, item: BehaviorObservation) -> None:
        self._insert(self._behaviors, item.observation_id, item, BehaviorObservation)

    def add_problem_framing(self, item: ProblemFraming) -> None:
        self._insert(self._problems, item.problem_id, item, ProblemFraming)

    def add_constraint(self, item: ConstraintRecord) -> None:
        self._insert(self._constraints, item.constraint_id, item, ConstraintRecord)

    def validate(self) -> tuple[ValidationIssue, ...]:
        issues: list[ValidationIssue] = []

        def issue(severity: str, code: str, entity: str, message: str) -> None:
            issues.append(ValidationIssue(severity, code, entity, message))

        def check_refs(refs: Iterable[str], owner: str, *, required: bool = False) -> None:
            refs = tuple(refs)
            if required and not refs:
                issue("WARNING", "EVIDENCE_MISSING", owner, "no evidence references supplied")
            for ref in refs:
                if ref not in self._evidence:
                    issue("ERROR", "EVIDENCE_NOT_FOUND", owner, f"unknown evidence ID: {ref}")

        for p in self._participants.values():
            if p.parent_id is not None and p.parent_id not in self._participants:
                issue("ERROR", "PARENT_NOT_FOUND", p.participant_id, p.parent_id)

        # Detect parent cycles without assuming a valid hierarchy.
        seen_cycles: set[tuple[str, ...]] = set()
        for start in sorted(self._participants):
            path: list[str] = []
            positions: dict[str, int] = {}
            current: Optional[str] = start
            while current is not None and current in self._participants:
                if current in positions:
                    cycle = tuple(sorted(path[positions[current]:]))
                    if cycle not in seen_cycles:
                        seen_cycles.add(cycle)
                        issue("ERROR", "STRUCTURE_CYCLE", start, " -> ".join(cycle))
                    break
                positions[current] = len(path)
                path.append(current)
                current = self._participants[current].parent_id

        for rel in self._relations.values():
            if rel.source_id not in self._participants:
                issue("ERROR", "RELATION_SOURCE_NOT_FOUND", rel.relation_id, rel.source_id)
            if rel.target_id not in self._participants:
                issue("ERROR", "RELATION_TARGET_NOT_FOUND", rel.relation_id, rel.target_id)
            check_refs(rel.evidence_refs, rel.relation_id, required=True)

        events_with_successors = {
            parent_id
            for candidate in self._events.values()
            for parent_id in candidate.caused_by
        }

        for event in self._events.values():
            if (
                event.continuation_status is ContinuationStatus.TERMINAL_OBSERVED
                and event.event_id in events_with_successors
            ):
                issue(
                    "ERROR", "TERMINAL_EVENT_HAS_SUCCESSOR", event.event_id,
                    "an event marked terminal has a recorded successor",
                )

            if event.object_id not in self._objects:
                issue("ERROR", "OBJECT_NOT_FOUND", event.event_id, event.object_id)
            if event.source_id not in self._participants:
                issue("ERROR", "SOURCE_NOT_FOUND", event.event_id, event.source_id)
            if event.receiver_id not in self._participants:
                issue("ERROR", "RECEIVER_NOT_FOUND", event.event_id, event.receiver_id)

            event_refs = list(event.evidence_refs)
            if event.declared is not None:
                event_refs.extend(event.declared.evidence_refs)
            if event.observed is not None:
                event_refs.extend(event.observed.evidence_refs)
            check_refs(dict.fromkeys(event_refs), event.event_id, required=True)

            for parent_id in event.caused_by:
                parent = self._events.get(parent_id)
                if parent is None:
                    issue("ERROR", "CAUSE_EVENT_NOT_FOUND", event.event_id, parent_id)
                    continue
                if parent.object_id != event.object_id:
                    issue("ERROR", "CAUSE_OBJECT_MISMATCH", event.event_id, parent_id)
                    continue
                parent_time = datetime.fromisoformat(parent.timestamp.replace("Z", "+00:00"))
                event_time = datetime.fromisoformat(event.timestamp.replace("Z", "+00:00"))
                if parent_time > event_time:
                    issue("ERROR", "CAUSAL_TIME_INVERSION", event.event_id, parent_id)
                if parent.receiver_id != event.source_id:
                    issue(
                        "WARNING", "HANDOFF_DISCONTINUITY", event.event_id,
                        f"cause {parent_id} receiver differs from this event's source",
                    )

        def check_event_ids(ids: Iterable[str], owner: str) -> None:
            for event_id in ids:
                if event_id not in self._events:
                    issue("ERROR", "EVENT_NOT_FOUND", owner, event_id)

        for item in self._interpretations.values():
            if item.event_id not in self._events:
                issue("ERROR", "INTERPRETATION_EVENT_NOT_FOUND", item.interpretation_id, item.event_id)
            if item.interpreter_id not in self._participants:
                issue("ERROR", "INTERPRETER_NOT_FOUND", item.interpretation_id, item.interpreter_id)
            check_refs(item.evidence_refs, item.interpretation_id, required=True)

        for item in self._impacts.values():
            if item.event_id not in self._events:
                issue("ERROR", "IMPACT_EVENT_NOT_FOUND", item.impact_id, item.event_id)
            if item.bearer_id not in self._participants:
                issue("ERROR", "BEARER_NOT_FOUND", item.impact_id, item.bearer_id)
            if item.counterparty_id is not None and item.counterparty_id not in self._participants:
                issue("ERROR", "COUNTERPARTY_NOT_FOUND", item.impact_id, item.counterparty_id)
            check_refs(item.evidence_refs, item.impact_id, required=True)

        for item in self._behaviors.values():
            if item.participant_id not in self._participants:
                issue("ERROR", "BEHAVIOR_PARTICIPANT_NOT_FOUND", item.observation_id, item.participant_id)
            check_event_ids(item.event_ids, item.observation_id)
            check_refs(item.evidence_refs, item.observation_id, required=True)
            for event_id in item.event_ids:
                event = self._events.get(event_id)
                if event and item.participant_id not in (event.source_id, event.receiver_id):
                    issue(
                        "WARNING", "BEHAVIOR_PARTICIPANT_NOT_IN_EVENT",
                        item.observation_id, event_id,
                    )

        for item in self._problems.values():
            check_event_ids(item.event_ids, item.problem_id)
            if item.defined_by is not None and item.defined_by not in self._participants:
                issue("ERROR", "PROBLEM_ACTOR_NOT_FOUND", item.problem_id, item.defined_by)
            check_refs(item.evidence_refs, item.problem_id, required=True)

        scope_stores = {
            ScopeKind.PARTICIPANT: self._participants,
            ScopeKind.OBJECT: self._objects,
            ScopeKind.EVENT: self._events,
        }
        for item in self._constraints.values():
            if item.scope_id not in scope_stores[item.scope_kind]:
                issue("ERROR", "CONSTRAINT_SCOPE_NOT_FOUND", item.constraint_id, item.scope_id)
            check_event_ids(item.event_ids, item.constraint_id)
            check_refs(item.evidence_refs, item.constraint_id, required=True)

        # Explicit causal cycles are errors; timestamp ordering alone is not causality.
        for object_id in sorted(self._objects):
            try:
                self.trace(object_id)
            except ValueError as exc:
                issue("ERROR", "PROPAGATION_CYCLE", object_id, str(exc))

        return tuple(sorted(
            issues,
            key=lambda x: (0 if x.severity == "ERROR" else 1, x.entity_id, x.code, x.message),
        ))

    def raise_if_errors(self) -> None:
        errors = [x for x in self.validate() if x.severity == "ERROR"]
        if errors:
            message = "; ".join(f"{x.code}[{x.entity_id}]: {x.message}" for x in errors)
            raise ValueError(message)

    def trace(self, object_id: str) -> list[FlowEvent]:
        """Topological order using explicit caused_by links.

        If no links exist, output is only a deterministic time-ordered listing,
        not a reconstructed causal chain.
        """
        if object_id not in self._objects:
            raise ValueError(f"unknown object: {object_id}")

        events = [e for e in self._events.values() if e.object_id == object_id]
        by_id = {e.event_id: e for e in events}
        indegree = {e.event_id: 0 for e in events}
        children: dict[str, list[str]] = defaultdict(list)

        for event in events:
            for parent_id in event.caused_by:
                if parent_id in by_id:
                    indegree[event.event_id] += 1
                    children[parent_id].append(event.event_id)

        queue = []
        for event_id, degree in indegree.items():
            if degree == 0:
                e = by_id[event_id]
                heapq.heappush(queue, (e.timestamp, e.event_id))

        ordered: list[FlowEvent] = []
        while queue:
            _, event_id = heapq.heappop(queue)
            ordered.append(by_id[event_id])
            for child_id in sorted(children[event_id]):
                indegree[child_id] -= 1
                if indegree[child_id] == 0:
                    child = by_id[child_id]
                    heapq.heappush(queue, (child.timestamp, child.event_id))

        if len(ordered) != len(events):
            raise ValueError(f"causal cycle in events for object {object_id}")
        return ordered

    def propagation_map(self, object_id: str) -> dict:
        ordered = self.trace(object_id)
        ids = {e.event_id for e in ordered}
        edges = sorted(
            (parent_id, e.event_id)
            for e in ordered
            for parent_id in e.caused_by
            if parent_id in ids
        )
        return {
            "object_id": object_id,
            "ordering_basis": "explicit caused_by edges; timestamp/id only breaks ties",
            "event_order": [e.event_id for e in ordered],
            "edges": [{"from": a, "to": b} for a, b in edges],
        }

    def continuation_map(self, object_id: str) -> dict:
        """Report terminal observations only when explicitly recorded.

        A missing successor is not interpreted as a stop. For a branching flow,
        every frontier event must be explicitly terminal before the whole
        object's continuation can be described as TERMINAL_OBSERVED.
        """
        events = [e for e in self._events.values() if e.object_id == object_id]
        if object_id not in self._objects:
            raise ValueError(f"unknown object: {object_id}")

        events_with_successors = {
            parent_id
            for event in events
            for parent_id in event.caused_by
        }
        frontier = sorted(
            (e for e in events if e.event_id not in events_with_successors),
            key=lambda e: (e.timestamp, e.event_id),
        )
        statuses = [
            {
                "event_id": event.event_id,
                "status": event.continuation_status.value,
                "evidence_refs": sorted(set(
                    event.evidence_refs
                    + (event.declared.evidence_refs if event.declared else ())
                    + (event.observed.evidence_refs if event.observed else ())
                )),
            }
            for event in frontier
        ]
        overall = (
            ContinuationStatus.TERMINAL_OBSERVED.value
            if frontier and all(
                e.continuation_status is ContinuationStatus.TERMINAL_OBSERVED
                for e in frontier
            )
            else ContinuationStatus.UNKNOWN.value
        )
        return {
            "object_id": object_id,
            "overall_status": overall,
            "frontier": statuses,
            "interpretation": (
                "terminal status is reported only from explicit terminal observations"
                if overall == ContinuationStatus.TERMINAL_OBSERVED.value
                else "no explicit terminal observation for every frontier event; continuation remains unknown"
            ),
        }

    def object_history(self, object_id: str) -> list[dict]:
        history = []
        for event in self.trace(object_id):
            def record_view(record: Optional[Record]):
                if record is None:
                    return None
                return {
                    "content": record.content,
                    "status_before": record.status_before,
                    "status_after": record.status_after,
                    "meaning": record.meaning,
                    "epistemic_status": record.epistemic_status.value,
                    "evidence_refs": list(record.evidence_refs),
                }

            history.append({
                "event_id": event.event_id,
                "timestamp": event.timestamp,
                "source_id": event.source_id,
                "receiver_id": event.receiver_id,
                "caused_by": list(event.caused_by),
                "declared": record_view(event.declared),
                "observed": record_view(event.observed),
                "evidence_refs": list(event.evidence_refs),
            })
        return history

    def structure_map(self) -> dict:
        return {
            "participants": [
                _jsonable(self._participants[k]) for k in sorted(self._participants)
            ],
            "hierarchy_edges": [
                {"parent": p.parent_id, "child": p.participant_id}
                for p in sorted(self._participants.values(), key=lambda x: x.participant_id)
                if p.parent_id is not None
            ],
            "relations": [
                _jsonable(self._relations[k]) for k in sorted(self._relations)
            ],
        }

    def declaration_execution_deltas(self) -> list[DeltaReport]:
        events = sorted(self._events.values(), key=lambda e: (e.timestamp, e.event_id))
        return [compare_event(e) for e in events]

    def economic_summary(self) -> dict:
        """Gross totals by unit and bearer; deliberately no netting/conversion."""
        by_unit: dict[str, dict[str, Decimal]] = {}
        by_bearer: dict[str, dict[str, dict[str, Decimal]]] = {}
        evidence_by_unit: dict[str, set[str]] = {}

        for impact in sorted(self._impacts.values(), key=lambda x: x.impact_id):
            unit = impact.unit
            kind = impact.kind.value

            unit_totals = by_unit.setdefault(
                unit, {k.value: Decimal("0") for k in EconomicKind}
            )
            unit_totals[kind] += impact.amount

            bearer_totals = by_bearer.setdefault(unit, {}).setdefault(
                impact.bearer_id, {k.value: Decimal("0") for k in EconomicKind}
            )
            bearer_totals[kind] += impact.amount
            evidence_by_unit.setdefault(unit, set()).update(impact.evidence_refs)

        def strings(mapping):
            return {
                outer: {
                    inner: {kind: format(amount, "f") for kind, amount in totals.items()}
                    for inner, totals in nested.items()
                }
                for outer, nested in mapping.items()
            }

        return {
            "aggregation": "gross categorized amounts; no netting or unit conversion",
            "by_unit": {
                unit: {kind: format(amount, "f") for kind, amount in totals.items()}
                for unit, totals in sorted(by_unit.items())
            },
            "by_bearer": strings(by_bearer),
            "evidence_refs_by_unit": {
                unit: sorted(refs) for unit, refs in sorted(evidence_by_unit.items())
            },
        }

    def focus(self, limit: int = 10) -> dict:
        """Return a stable review index; never rank severity, blame, or priority."""
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
            raise ValueError("limit must be a non-negative int")

        items = []
        for report in self.declaration_execution_deltas():
            non_match = [d for d in report.delta_types if d is not DeltaType.MATCH]
            if non_match:
                items.append({
                    "event_id": report.event_id,
                    "delta_count": len(non_match),
                    "delta_types": [d.value for d in non_match],
                    "details": report.details,
                    "evidence_refs": list(report.evidence_refs),
                    "traceable": report.traceable,
                    "is_heuristic": report.is_heuristic,
                })

        items.sort(key=lambda item: item["event_id"])

        return {
            "ordering_basis": "stable event_id order; no severity, impact, or priority ranking",
            "delta_events": items[:limit],
            "problem_framing_text_differences": [
                {
                    "problem_id": p.problem_id,
                    "evidence_refs": list(p.evidence_refs),
                    "event_ids": list(p.event_ids),
                }
                for p in sorted(self._problems.values(), key=lambda x: x.problem_id)
                if p.text_differs()
            ],
            "constraint_status_counts": {
                status.value: sum(1 for c in self._constraints.values() if c.status is status)
                for status in ConstraintStatus
            },
            "diagnostics": [_jsonable(x) for x in self.validate()],
        }

    def to_dict(self) -> dict:
        propagation = {}
        for object_id in sorted(self._objects):
            try:
                propagation[object_id] = self.propagation_map(object_id)
            except ValueError as exc:
                propagation[object_id] = {"error": str(exc)}

        return {
            "schema": SCHEMA,
            "version": __version__,
            "data": {
                "evidence": [_jsonable(self._evidence[k]) for k in sorted(self._evidence)],
                "participants": [_jsonable(self._participants[k]) for k in sorted(self._participants)],
                "relations": [_jsonable(self._relations[k]) for k in sorted(self._relations)],
                "objects": [_jsonable(self._objects[k]) for k in sorted(self._objects)],
                "events": [_jsonable(self._events[k]) for k in sorted(self._events)],
                "interpretations": [
                    _jsonable(self._interpretations[k]) for k in sorted(self._interpretations)
                ],
                "economic_impacts": [_jsonable(self._impacts[k]) for k in sorted(self._impacts)],
                "behavior_observations": [
                    _jsonable(self._behaviors[k]) for k in sorted(self._behaviors)
                ],
                "problem_framings": [_jsonable(self._problems[k]) for k in sorted(self._problems)],
                "constraints": [_jsonable(self._constraints[k]) for k in sorted(self._constraints)],
            },
            "analysis": {
                "diagnostics": [_jsonable(x) for x in self.validate()],
                "deltas": [_jsonable(x) for x in self.declaration_execution_deltas()],
                "propagation": propagation,
                "continuation": {
                    object_id: self.continuation_map(object_id)
                    for object_id in sorted(self._objects)
                },
                "structure": self.structure_map(),
                "economics": self.economic_summary(),
                "focus": self.focus(),
            },
            "limitations": [
                "No causal links are inferred; caused_by must be supplied explicitly.",
                "Text matching is lexical/heuristic, not semantic understanding.",
                "Economic totals are gross and are not reconciled or currency-converted.",
                "Behavior records contain observable actions and neutral pattern labels only.",
                "Evidence references are not independently authenticated by this module.",
                "Continuation is UNKNOWN unless terminal status is explicitly recorded.",
                "The Duck Test requires recorded events; it is not simulated automatically.",
            ],
        }

    def to_json(self) -> str:
        return json.dumps(
            self.to_dict(),
            sort_keys=True,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )