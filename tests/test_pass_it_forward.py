import unittest
from decimal import Decimal

from pass_it_forward import (
    BehaviorObservation,
    BehaviorPattern,
    ConstraintKind,
    ConstraintRecord,
    ConstraintStatus,
    ContinuationStatus,
    DeltaType,
    EconomicImpact,
    EconomicKind,
    EpistemicStatus,
    EvidenceRef,
    FlowEngine,
    FlowEvent,
    FlowObject,
    Interpretation,
    ObjectKind,
    Participant,
    ProblemFraming,
    Record,
    ScopeKind,
    compare_event,
)


def make_engine():
    engine = FlowEngine()
    engine.add_evidence(EvidenceRef("ev1", "report", "case/report.txt"))
    engine.add_participant(Participant("A", "Alice", level="L1"))
    engine.add_participant(Participant("B", "Bob", level="L2"))
    engine.add_object(FlowObject("O", ObjectKind.INFO, "handoff message"))
    return engine


def make_event(
    event_id="e1",
    *,
    timestamp="2026-01-01T00:00:00Z",
    source="A",
    receiver="B",
    caused_by=(),
    evidence_refs=("ev1",),
    declared=None,
    observed=None,
):
    if declared is None:
        declared = Record(
            "full report",
            "draft",
            "sent",
            evidence_refs=("ev1",),
            epistemic_status=EpistemicStatus.DOCUMENTED,
        )
    if observed is None:
        observed = Record(
            "full report",
            "draft",
            "sent",
            evidence_refs=("ev1",),
            epistemic_status=EpistemicStatus.OBSERVED,
        )
    return FlowEvent(
        event_id=event_id,
        object_id="O",
        source_id=source,
        receiver_id=receiver,
        level="L1",
        timestamp=timestamp,
        declared=declared,
        observed=observed,
        caused_by=caused_by,
        evidence_refs=evidence_refs,
    )


class PassItForwardTests(unittest.TestCase):
    def test_explicit_causal_links_control_trace_order(self):
        engine = make_engine()
        child = make_event(
            "e2",
            timestamp="2026-01-01T00:01:00Z",
            source="B",
            receiver="A",
            caused_by=("e1",),
        )
        parent = make_event(
            "e1",
            timestamp="2026-01-01T00:00:00Z",
            source="A",
            receiver="B",
        )

        engine.add_event(child)   # Deliberately add child first.
        engine.add_event(parent)

        self.assertEqual([e.event_id for e in engine.trace("O")], ["e1", "e2"])
        self.assertEqual(
            engine.propagation_map("O")["edges"],
            [{"from": "e1", "to": "e2"}],
        )

    def test_graph_supports_fan_out_and_fan_in(self):
        engine = make_engine()
        for participant_id in ("C", "D", "E"):
            engine.add_participant(Participant(participant_id, participant_id))
        engine.add_event(make_event("e1", source="A", receiver="B"))
        engine.add_event(make_event(
            "e2", timestamp="2026-01-01T00:01:00Z",
            source="B", receiver="C", caused_by=("e1",),
        ))
        engine.add_event(make_event(
            "e3", timestamp="2026-01-01T00:01:00Z",
            source="B", receiver="D", caused_by=("e1",),
        ))
        engine.add_event(make_event(
            "e4", timestamp="2026-01-01T00:02:00Z",
            source="C", receiver="E", caused_by=("e2",),
        ))
        engine.add_event(make_event(
            "e5", timestamp="2026-01-01T00:02:00Z",
            source="D", receiver="E", caused_by=("e3",),
        ))
        engine.add_event(make_event(
            "e6", timestamp="2026-01-01T00:03:00Z",
            source="E", receiver="A", caused_by=("e4", "e5"),
        ))

        graph = engine.propagation_map("O")
        self.assertEqual(
            graph["edges"],
            [
                {"from": "e1", "to": "e2"},
                {"from": "e1", "to": "e3"},
                {"from": "e2", "to": "e4"},
                {"from": "e3", "to": "e5"},
                {"from": "e4", "to": "e6"},
                {"from": "e5", "to": "e6"},
            ],
        )

    def test_trace_detects_causal_cycle(self):
        engine = make_engine()
        engine.add_event(make_event("e1", caused_by=("e2",)))
        engine.add_event(make_event(
            "e2",
            timestamp="2026-01-01T00:01:00Z",
            caused_by=("e1",),
        ))

        with self.assertRaises(ValueError):
            engine.trace("O")

        self.assertTrue(any(
            issue.code == "PROPAGATION_CYCLE" for issue in engine.validate()
        ))

    def test_naive_timestamp_is_rejected(self):
        with self.assertRaises(ValueError):
            make_event(timestamp="2026-01-01T00:00:00")

    def test_timestamp_offsets_are_normalized_to_utc(self):
        event = make_event(timestamp="2026-01-01T01:00:00+01:00")
        self.assertEqual(event.timestamp, "2026-01-01T00:00:00.000000Z")

    def test_declared_record_must_be_documented(self):
        with self.assertRaises(ValueError):
            make_event(
                declared=Record(
                    "full report",
                    "draft",
                    "sent",
                    evidence_refs=("ev1",),
                    epistemic_status=EpistemicStatus.OBSERVED,
                )
            )

    def test_status_before_is_compared(self):
        event = make_event(
            declared=Record(
                "same",
                "draft",
                "sent",
                evidence_refs=("ev1",),
                epistemic_status=EpistemicStatus.DOCUMENTED,
            ),
            observed=Record(
                "same",
                "approved",
                "sent",
                evidence_refs=("ev1",),
                epistemic_status=EpistemicStatus.OBSERVED,
            ),
        )
        report = compare_event(event)

        self.assertIn(DeltaType.STATUS_BEFORE_DELTA, report.delta_types)
        self.assertNotIn(DeltaType.MATCH, report.delta_types)

    def test_subset_is_only_a_heuristic_candidate(self):
        event = make_event(
            declared=Record(
                "detailed full report",
                "draft",
                "sent",
                evidence_refs=("ev1",),
                epistemic_status=EpistemicStatus.DOCUMENTED,
            ),
            observed=Record(
                "full report",
                "draft",
                "sent",
                evidence_refs=("ev1",),
                epistemic_status=EpistemicStatus.OBSERVED,
            ),
        )
        report = compare_event(event)

        self.assertIn(DeltaType.SIMPLIFIED_CANDIDATE, report.delta_types)
        self.assertTrue(report.is_heuristic)
        self.assertEqual(report.evidence_refs, ("ev1",))
        self.assertTrue(report.traceable)

    def test_punctuation_is_not_silently_discarded(self):
        event = make_event(
            declared=Record(
                "value 1.5",
                "draft",
                "sent",
                evidence_refs=("ev1",),
                epistemic_status=EpistemicStatus.DOCUMENTED,
            ),
            observed=Record(
                "value 15",
                "draft",
                "sent",
                evidence_refs=("ev1",),
                epistemic_status=EpistemicStatus.OBSERVED,
            ),
        )
        report = compare_event(event)

        self.assertIn(DeltaType.CONTENT_DELTA, report.delta_types)

    def test_missing_evidence_is_visible(self):
        engine = make_engine()
        engine.add_event(make_event(
            evidence_refs=(),
            declared=Record(
                "full report", "draft", "sent",
                evidence_refs=(),
                epistemic_status=EpistemicStatus.DOCUMENTED,
            ),
            observed=Record(
                "full report", "draft", "sent",
                evidence_refs=(),
                epistemic_status=EpistemicStatus.OBSERVED,
            ),
        ))

        self.assertTrue(any(
            issue.code == "EVIDENCE_MISSING" for issue in engine.validate()
        ))

    def test_unknown_evidence_reference_is_an_error(self):
        engine = make_engine()
        engine.add_event(make_event(evidence_refs=("not-registered",)))

        self.assertTrue(any(
            issue.code == "EVIDENCE_NOT_FOUND" and issue.severity == "ERROR"
            for issue in engine.validate()
        ))

    def test_evidence_hash_verification(self):
        raw = b"source document"
        evidence = EvidenceRef(
            "ev-hash",
            "file",
            "document.txt",
            content_hash=__import__("hashlib").sha256(raw).hexdigest(),
        )

        self.assertTrue(evidence.verifies(raw))
        self.assertFalse(evidence.verifies(b"changed document"))

    def test_economic_amounts_use_decimal_and_units_stay_separate(self):
        engine = make_engine()
        engine.add_event(make_event())
        engine.add_economic_impact(EconomicImpact(
            "i1", "e1", EconomicKind.COST, "0.1", "PLN", "A",
            evidence_refs=("ev1",),
        ))
        engine.add_economic_impact(EconomicImpact(
            "i2", "e1", EconomicKind.COST, Decimal("0.2"), "PLN", "A",
            evidence_refs=("ev1",),
        ))
        engine.add_economic_impact(EconomicImpact(
            "i3", "e1", EconomicKind.COST, "5", "EUR", "B",
            evidence_refs=("ev1",),
        ))

        summary = engine.economic_summary()

        self.assertEqual(summary["by_unit"]["PLN"]["COST"], "0.3")
        self.assertEqual(summary["by_unit"]["EUR"]["COST"], "5")
        self.assertEqual(summary["by_bearer"]["PLN"]["A"]["COST"], "0.3")

    def test_behavior_layer_records_actions_without_trait_labels(self):
        observation = BehaviorObservation(
            observation_id="b1",
            participant_id="A",
            event_ids=("e1",),
            observed_action="The verification step is absent from the recorded handoff",
            pattern=BehaviorPattern.STEP_OMITTED,
            evidence_refs=("ev1",),
        )
        self.assertEqual(observation.pattern, BehaviorPattern.STEP_OMITTED)
        self.assertFalse(hasattr(observation, "candidate_lenses"))
        self.assertFalse(hasattr(observation, "hypothesis"))

    def test_interpretation_must_not_be_recorded_as_observation(self):
        with self.assertRaises(ValueError):
            Interpretation(
                interpretation_id="i1",
                event_id="e1",
                interpreter_id="B",
                source_content="request",
                interpreted_content="order",
                frame="authority",
                evidence_refs=("ev1",),
                epistemic_status=EpistemicStatus.OBSERVED,
            )

    def test_constraint_is_recorded_not_automatically_inferred(self):
        engine = make_engine()
        engine.add_event(make_event())
        engine.add_constraint(ConstraintRecord(
            constraint_id="c1",
            scope_kind=ScopeKind.EVENT,
            scope_id="e1",
            kind=ConstraintKind.TEMPORAL,
            description="Delivery deadline",
            declared_limit="before 09:00Z",
            status=ConstraintStatus.UNKNOWN,
            evidence_refs=("ev1",),
            observed_value=None,
        ))

        self.assertEqual(
            engine.focus()["constraint_status_counts"]["UNKNOWN"], 1
        )

    def test_problem_framing_is_a_text_comparison_not_ground_truth(self):
        problem = ProblemFraming(
            problem_id="p1",
            observed_condition="A live animal arrived without care",
            defined_problem="Parcel routing procedure missing",
            evidence_refs=("ev1",),
            event_ids=("e1",),
        )
        self.assertTrue(problem.text_differs())

    def test_missing_follow_up_keeps_continuation_unknown(self):
        engine = make_engine()
        engine.add_event(make_event("e1"))
        result = engine.continuation_map("O")
        self.assertEqual(
            result["overall_status"],
            ContinuationStatus.UNKNOWN.value,
        )

    def test_terminal_status_requires_explicit_record(self):
        engine = make_engine()
        event = make_event("e1")
        event = FlowEvent(
            event_id=event.event_id,
            object_id=event.object_id,
            source_id=event.source_id,
            receiver_id=event.receiver_id,
            level=event.level,
            timestamp=event.timestamp,
            declared=event.declared,
            observed=event.observed,
            evidence_refs=event.evidence_refs,
            continuation_status=ContinuationStatus.TERMINAL_OBSERVED,
        )
        engine.add_event(event)
        result = engine.continuation_map("O")
        self.assertEqual(
            result["overall_status"],
            ContinuationStatus.TERMINAL_OBSERVED.value,
        )

    def test_terminal_event_cannot_have_recorded_successor(self):
        engine = make_engine()
        terminal = make_event("e1")
        terminal = FlowEvent(
            event_id=terminal.event_id,
            object_id=terminal.object_id,
            source_id=terminal.source_id,
            receiver_id=terminal.receiver_id,
            level=terminal.level,
            timestamp=terminal.timestamp,
            declared=terminal.declared,
            observed=terminal.observed,
            evidence_refs=terminal.evidence_refs,
            continuation_status=ContinuationStatus.TERMINAL_OBSERVED,
        )
        engine.add_event(terminal)
        engine.add_event(make_event(
            "e2",
            timestamp="2026-01-01T00:01:00Z",
            source="B",
            receiver="A",
            caused_by=("e1",),
        ))
        self.assertTrue(any(
            issue.code == "TERMINAL_EVENT_HAS_SUCCESSOR"
            for issue in engine.validate()
        ))

    def test_no_explicit_causal_links_are_not_inferred(self):
        engine = make_engine()
        engine.add_event(make_event("e1"))
        engine.add_event(make_event(
            "e2",
            timestamp="2026-01-01T00:01:00Z",
            source="B",
            receiver="A",
        ))
        self.assertEqual(engine.propagation_map("O")["edges"], [])

    def test_report_json_is_deterministic(self):
        engine = make_engine()
        engine.add_event(make_event())

        self.assertEqual(engine.to_json(), engine.to_json())
        self.assertIn('"continuation"', engine.to_json())
        self.assertIn('"UNKNOWN_CONTINUATION"', engine.to_json())


if __name__ == "__main__":
    unittest.main(verbosity=2)