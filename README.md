# PASS IT FORWARD

**KAI256 / PIGI / PYTHON ZERO**  
**Information Propagation, Interpretation & Execution Module**  
Version: `0.3.0`

> **TRACE THE FLOW. RECONSTRUCT THE EXECUTION.**

PASS IT FORWARD records and reconstructs how information, tasks, objects, resources, money, and responsibility move through a system.

It compares declared and observed records, tracks explicit event relationships, preserves participant interpretations separately from source records, and connects events with documented economic impacts and constraints.

The module is descriptive. It does not evaluate people, determine who is right, infer intentions, assign blame, establish causation, or generate repair programmes.

## Core principles

- **Declaration is not execution.** A documented plan, promise, or procedure is stored separately from an observed record of what happened.
- **Observation is not interpretation.** Source records, participant interpretations, and analytical hypotheses remain separate.
- **No result is assumed.** The module records differences, relationships, constraints, and unknowns without pre-classifying the system as good, bad, successful, or harmful.
- **No event is not a stop.** Continuation remains `UNKNOWN_CONTINUATION` unless a terminal state is explicitly recorded and evidenced.
- **A pattern is not a verdict.** Behavior records describe observable actions with neutral pattern labels; they do not assign personality traits or motives.
- **A difference is not a cause.** Causal links are included only when explicitly supplied as `caused_by`.
- **Economics stays attributable.** Amounts use `Decimal`, units remain separate, and gross categories are reported by unit and bearer without pretending to reconcile transfers.
- **Evidence remains traceable.** Records carry evidence IDs; validation distinguishes missing references from references that do not exist in the registry.

## What it observes

### 1. Flow and propagation

For each event:

- object;
- source and receiver;
- organizational or system level;
- timestamp with timezone;
- declared and/or observed record;
- status before and after;
- action and feedback;
- explicit predecessor events (`caused_by`);
- evidence references;
- continuation status.

The event graph supports chains, fan-out, fan-in, and cycle detection. Sender/receiver similarity and timestamp proximity do **not** automatically create causal edges.

### 2. Declaration vs execution

The comparator reports differences in:

- status before;
- status after;
- recorded content;
- recorded meaning labels;
- presence or absence of declared and observed records.

Text-subset matches are labelled as heuristic candidates. They are not semantic findings. A `MATCH` means only that the comparable recorded fields match; it does not prove that the process was correct or that the records are complete.

### 3. Interpretation

`Interpretation` stores:

- the source content being interpreted;
- the content as interpreted by a participant;
- the participant/interpreter;
- the interpretive frame;
- evidence references;
- epistemic status (`INTERPRETATION` or `HYPOTHESIS`).

An interpretation is never silently promoted to an observation.

### 4. Observable behavior patterns

`BehaviorObservation` stores a documented action and a neutral pattern descriptor, such as:

- `STEP_OMITTED`;
- `INFORMATION_NOT_FORWARDED`;
- `COST_SHIFTED`;
- `BENEFIT_CONCENTRATED`;
- `FEEDBACK_NOT_ACTED_ON`;
- `LOCAL_OPTIMIZATION`;
- `DEPENDENCY_CREATED`.

These labels describe recorded patterns in a process. They are not labels for a person's character, motives, or identity. The module does not automatically detect or assign them.

### 5. Economic layer

Economic impacts are recorded as `PROFIT`, `COST`, or `LOSS`, with:

- amount (`Decimal`);
- unit/currency;
- bearer;
- optional counterparty;
- event reference;
- evidence references.

Reports show gross totals by unit and bearer. No currency conversion, netting, double-entry reconciliation, or assumption that one participant's cost is another participant's profit is performed.

### 6. Structure and constraints

The structure map records participant hierarchy and explicit participant relations.

Constraint records can describe physical, technological, financial, legal, organizational, informational, temporal, and coordination constraints. Their status is supplied as recorded data (`SATISFIED`, `VIOLATED`, or `UNKNOWN`); the module does not infer it.

### 7. Problem framing / Duck Test

`ProblemFraming` compares two recorded descriptions:

- the recorded condition;
- the problem as defined or framed by a participant/system.

A textual difference is reported as a difference between descriptions. The module does not declare either description to be the objectively “real” problem.

The Duck Test is represented through a sequence of recorded events, interpretations, decisions, actions, and outcomes. It is not a built-in simulation and does not assume what an organisation will do.

## Architecture

| Component | Responsibility |
|---|---|
| Evidence layer | Evidence references, locators, optional SHA-256 comparison |
| Flow Engine | Event storage, validation, object history |
| Propagation Engine | Explicit event graph, topological trace, fan-out/fan-in and cycle detection |
| Interpretation Layer | Source content vs participant interpretation |
| Structure Mapper | Participant hierarchy and explicit relations |
| Constraint Layer | Recorded constraints and statuses |
| Behavior Pattern Layer | Evidence-linked descriptions of observable actions |
| Economic Layer | Gross categorized impacts by unit and bearer |
| Declaration vs Execution | Field-level comparison of declared and observed records |
| Traceability Layer | Evidence references, diagnostics, deterministic JSON report |

## Boundaries and known limitations

PASS IT FORWARD:

- does not judge or score participants;
- does not infer intentions, motives, personality, or responsibility;
- does not decide which participant's interpretation is correct;
- does not infer causal links;
- does not infer semantic distortion from text differences;
- does not treat missing follow-up as proof that a flow stopped;
- does not establish the objectively “actual” problem;
- does not infer whether a constraint is satisfied or violated;
- does not reconcile economic transfers or convert currencies;
- does not authenticate external documents or retrieve source files;
- does not anonymize personal or commercially sensitive data;
- does not recommend or execute corrective actions.

A reference to evidence is a traceability pointer, not proof that the source is authentic or accurate. Review privacy, access, retention, and anonymization before sharing reports.

## Requirements

- Python `>= 3.10`
- Python standard library only
- No third-party runtime dependencies

## Repository layout

```text
pass-it-forward/
├── README.md
├── .gitignore
├── pass_it_forward.py
├── docs/
│   └── SPECIFICATION_PL.md
├── examples/
│   └── duck_scenario.py
└── tests/
    └── test_pass_it_forward.py
```

## Run the tests

From the repository root:

```bash
python -m compileall -q pass_it_forward.py tests examples
python -m unittest discover -s tests -v
```

The test suite covers data validation, evidence references, explicit causal links, graph cycles, fan-out/fan-in, timestamp normalization, declaration/execution deltas, neutral behavior records, economic aggregation, continuation status, and deterministic JSON output.

## Run the synthetic Duck scenario

```bash
python -m examples.duck_scenario
```

The example is synthetic test data. It demonstrates how a live-animal delivery can be represented as a chain of recorded events and interpretations. It does not claim that the sequence is typical or predict how an organisation will behave.

## Minimal usage

```python
from pass_it_forward import (
    EpistemicStatus,
    EvidenceRef,
    FlowEngine,
    FlowEvent,
    FlowObject,
    ObjectKind,
    Participant,
    Record,
)

engine = FlowEngine()

engine.add_evidence(EvidenceRef(
    evidence_id="ev-001",
    source_type="email",
    locator="case/email-001",
))

engine.add_participant(Participant("sender", "Sender", level="L1"))
engine.add_participant(Participant("receiver", "Receiver", level="L2"))
engine.add_object(FlowObject(
    "object-001",
    ObjectKind.INFO,
    "Information handoff",
))

engine.add_event(FlowEvent(
    event_id="event-001",
    object_id="object-001",
    source_id="sender",
    receiver_id="receiver",
    level="L1-L2",
    timestamp="2026-12-01T10:00:00Z",
    observed=Record(
        content="The information was forwarded.",
        status_before="prepared",
        status_after="forwarded",
        evidence_refs=("ev-001",),
        epistemic_status=EpistemicStatus.OBSERVED,
    ),
    evidence_refs=("ev-001",),
))

diagnostics = engine.validate()
report_json = engine.to_json()
```

## Versioning

`0.3.0` is a prototype core with a defined data model and regression tests. The report schema is `pass-it-forward.report.v2`.

Future development should preserve the module's descriptive boundary and maintain backward-compatible schema/version changes deliberately.

## License

No license is included. Select and add a license before public redistribution.
