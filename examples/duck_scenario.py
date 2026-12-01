#!/usr/bin/env python3
"""Synthetic Duck Test scenario for PASS IT FORWARD.

This is illustrative input data, not a prediction or a claim about any real
organisation. The event chain and participant interpretations are explicitly
entered; the module does not invent them.
"""
from __future__ import annotations

import json

from pass_it_forward import (
    EpistemicStatus,
    EvidenceRef,
    FlowEngine,
    FlowEvent,
    FlowObject,
    Interpretation,
    ObjectKind,
    Participant,
    Record,
)


def main() -> None:
    engine = FlowEngine()

    participants = (
        Participant("courier", "Courier", level="external", kind="person"),
        Participant("reception", "Reception", level="L1", kind="team"),
        Participant("facilities", "Facilities", level="L2", kind="team"),
        Participant("operations", "Operations", level="L2", kind="team"),
        Participant("animal_care", "Animal care", level="L3", kind="team"),
    )
    for participant in participants:
        engine.add_participant(participant)

    engine.add_object(FlowObject(
        "duck-001",
        ObjectKind.LIVING_ORGANISM,
        "One live duck delivered to the organisation",
    ))

    records = (
        ("ev-001", "delivery_log", "synthetic://duck/delivery"),
        ("ev-002", "message", "synthetic://duck/reception-message"),
        ("ev-003", "ticket", "synthetic://duck/facilities-ticket"),
        ("ev-004", "message", "synthetic://duck/animal-care-message"),
    )
    for evidence_id, source_type, locator in records:
        engine.add_evidence(EvidenceRef(evidence_id, source_type, locator))

    def observed(content: str, before: str, after: str, evidence_id: str) -> Record:
        return Record(
            content=content,
            status_before=before,
            status_after=after,
            evidence_refs=(evidence_id,),
            epistemic_status=EpistemicStatus.OBSERVED,
        )

    engine.add_event(FlowEvent(
        event_id="e1",
        object_id="duck-001",
        source_id="courier",
        receiver_id="reception",
        level="external-to-L1",
        timestamp="2026-12-01T09:00:00Z",
        observed=observed(
            "A live duck was delivered without a named internal recipient.",
            "not_received",
            "received_unassigned",
            "ev-001",
        ),
        action_taken="Reception recorded the delivery.",
        evidence_refs=("ev-001",),
    ))

    engine.add_event(FlowEvent(
        event_id="e2",
        object_id="duck-001",
        source_id="reception",
        receiver_id="facilities",
        level="L1-to-L2",
        timestamp="2026-12-01T09:05:00Z",
        observed=observed(
            "A message describing an unidentified parcel was forwarded.",
            "received_unassigned",
            "message_forwarded",
            "ev-002",
        ),
        action_taken="Reception forwarded a request for handling instructions.",
        caused_by=("e1",),
        evidence_refs=("ev-002",),
    ))

    engine.add_interpretation(Interpretation(
        interpretation_id="i1",
        event_id="e2",
        interpreter_id="reception",
        source_content="A live duck was delivered without a named internal recipient.",
        interpreted_content="An unidentified parcel requires routing instructions.",
        frame="parcel_handling",
        evidence_refs=("ev-002",),
        epistemic_status=EpistemicStatus.INTERPRETATION,
    ))

    engine.add_event(FlowEvent(
        event_id="e3",
        object_id="duck-001",
        source_id="facilities",
        receiver_id="operations",
        level="L2-horizontal",
        timestamp="2026-12-01T09:12:00Z",
        observed=observed(
            "Facilities requested the applicable parcel-routing procedure.",
            "message_received",
            "procedure_requested",
            "ev-003",
        ),
        action_taken="Facilities opened a routing request.",
        caused_by=("e2",),
        evidence_refs=("ev-003",),
    ))

    engine.add_event(FlowEvent(
        event_id="e4",
        object_id="duck-001",
        source_id="operations",
        receiver_id="animal_care",
        level="L2-to-L3",
        timestamp="2026-12-01T09:20:00Z",
        observed=observed(
            "Operations forwarded a request concerning a live animal.",
            "procedure_requested",
            "animal_care_contacted",
            "ev-004",
        ),
        action_taken="Operations contacted the animal-care team.",
        caused_by=("e3",),
        evidence_refs=("ev-004",),
    ))

    print(json.dumps({
        "validation": [issue.__dict__ for issue in engine.validate()],
        "object_history": engine.object_history("duck-001"),
        "propagation": engine.propagation_map("duck-001"),
        "continuation": engine.continuation_map("duck-001"),
        "report": engine.to_dict(),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()