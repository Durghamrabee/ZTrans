from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from core.derivation_engine import WorkedStep


@dataclass(slots=True)
class TransformPair:
    id: str
    name: str
    title: str
    time_expression: str
    z_expression: str
    roc: str
    class_type: str
    aliases: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    notes: str = ""
    explanation: str = ""
    derivation_template_id: str = ""
    examples: list[str] = field(default_factory=list)
    difficulty: str = "basic"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class RecognitionResult:
    matched: bool
    family: str = "unsupported"
    display_name: str = "Unsupported"
    normalized_expression: str = ""
    parameters: dict[str, str] = field(default_factory=dict)
    pair_id: str | None = None
    class_type: str = ""
    notes: list[str] = field(default_factory=list)
    confidence: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class VerificationResult:
    symbolic_ok: bool
    numeric_ok: bool
    poles_zeros_ok: bool
    summary: str
    details: list[str] = field(default_factory=list)
    sampled_values: list[tuple[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class SolveResult:
    mode: str
    input_expression: str
    normalized_input: str
    recognized_signal: str
    result_expression: str
    roc: str
    class_type: str
    pair_id: str | None = None
    alternative_forms: list[str] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    poles: list[str] = field(default_factory=list)
    zeros: list[str] = field(default_factory=list)
    recognized_pattern: str = ""
    verification: dict[str, Any] = field(default_factory=dict)
    sequence_samples: list[tuple[int, float | complex]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    worked_steps: list[WorkedStep] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class InverseSolveCase:
    roc: str
    time_expression: str
    class_type: str
    explanation: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class DifferenceEquationResult:
    equation: str
    input_expression: str
    transformed_equation: str
    y_of_z: str
    output_expression: str
    roc: str
    verification: dict[str, Any] = field(default_factory=dict)
    steps: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    sequence_samples: list[tuple[int, float | complex]] = field(default_factory=list)
    worked_steps: list[WorkedStep] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class HzAnalysisResult:
    expression: str
    simplified_expression: str
    poles: list[str]
    zeros: list[str]
    possible_roc: list[str]
    causality_notes: list[str]
    stability_notes: list[str]
    impulse_response: str = ""
    magnitude_summary: str = ""
    phase_summary: str = ""
    filter_notes: list[str] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)
    worked_steps: list[WorkedStep] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class ExampleRecord:
    title: str
    category: str
    input_type: str
    input_expression: str
    roc: str = ""
    expected_output_summary: str = ""
    difficulty: str = "basic"
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class PracticeQuestion:
    title: str
    category: str
    prompt: str
    answer: str
    steps: list[str] = field(default_factory=list)
    difficulty: str = "basic"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class HistoryEntry:
    title: str
    mode: str
    input_expression: str
    result_expression: str
    roc: str
    timestamp: str
    favorite: bool = False
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class SessionSnapshot:
    current_page: str = "home"
    history: list[HistoryEntry] = field(default_factory=list)
    favorites: list[HistoryEntry] = field(default_factory=list)
    recent_sessions: list[str] = field(default_factory=list)
    notes_by_problem: dict[str, str] = field(default_factory=dict)
    last_result: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "current_page": self.current_page,
            "history": [entry.to_dict() for entry in self.history],
            "favorites": [entry.to_dict() for entry in self.favorites],
            "recent_sessions": list(self.recent_sessions),
            "notes_by_problem": dict(self.notes_by_problem),
            "last_result": dict(self.last_result),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "SessionSnapshot":
        history = [HistoryEntry(**item) for item in payload.get("history", [])]
        favorites = [HistoryEntry(**item) for item in payload.get("favorites", [])]
        return cls(
            current_page=payload.get("current_page", "home"),
            history=history,
            favorites=favorites,
            recent_sessions=payload.get("recent_sessions", []),
            notes_by_problem=payload.get("notes_by_problem", {}),
            last_result=payload.get("last_result", {}),
        )

