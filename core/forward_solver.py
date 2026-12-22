from __future__ import annotations

from sympy import Integer, cos, simplify, sin

from core.derivation_engine import DerivationEngine
from core.models import SolveResult
from core.normalizer import to_bracket_notation, to_display_string
from core.parser import parse_expression, z
from core.recognizer import SignalRecognizer
from core.roc_engine import RocEngine
from core.sequence_generator import SequenceGenerator
from core.simplifier import build_alternative_forms, simplify_expression
from core.transform_pairs_loader import TransformPairsLoader


class ForwardZSolver:
    def __init__(
        self,
        pairs_loader: TransformPairsLoader,
        derivation_engine: DerivationEngine,
        recognizer: SignalRecognizer | None = None,
        roc_engine: RocEngine | None = None,
        sequence_generator: SequenceGenerator | None = None,
    ) -> None:
        self.pairs_loader = pairs_loader
        self.derivation_engine = derivation_engine
        self.recognizer = recognizer or SignalRecognizer()
        self.roc_engine = roc_engine or RocEngine()
        self.sequence_generator = sequence_generator or SequenceGenerator()

    def solve(self, text: str, derivation_style: str = "exam_steps") -> SolveResult:
        expr = parse_expression(text)
        recognition = self.recognizer.recognize(expr)
        if not recognition.matched:
            raise ValueError("Unsupported signal family. Try one of the standard supported sequences.")

        result_expr = simplify_expression(self._transform_from_recognition(recognition))
        roc = self.roc_engine.describe(recognition.family, recognition.parameters, recognition.class_type)
        pair = self.pairs_loader.by_id(recognition.pair_id or "")
        context = {
            "input_expression": to_bracket_notation(to_display_string(expr)),
            "result_expression": to_display_string(result_expr),
            "roc": roc.roc,
            **recognition.parameters,
        }
        steps = self.derivation_engine.render(pair.derivation_template_id if pair else "", derivation_style, context)
        poles, zeros = self.roc_engine.poles_and_zeros(result_expr)
        alternatives = build_alternative_forms(result_expr)
        sequence_samples = self.sequence_generator.generate(expr)
        notes = list(recognition.notes)
        notes.append(roc.explanation)

        return SolveResult(
            mode="forward",
            input_expression=text,
            normalized_input=recognition.normalized_expression,
            recognized_signal=recognition.display_name,
            result_expression=to_display_string(result_expr),
            roc=roc.roc,
            class_type=roc.class_type,
            pair_id=recognition.pair_id,
            alternative_forms=alternatives,
            steps=steps,
            notes=notes,
            poles=poles,
            zeros=zeros,
            recognized_pattern=recognition.display_name,
            sequence_samples=sequence_samples,
            metadata={"parameters": recognition.parameters, "confidence": recognition.confidence},
        )

    def _transform_from_recognition(self, recognition):
        parameters = recognition.parameters
        family = recognition.family
        if family == "delta_basic":
            return Integer(1)
        if family == "delta_shifted":
            return z ** (-parse_expression(parameters["n0"]))
        if family == "unit_step":
            return z / (z - 1)
        if family == "n_unit_step":
            return z / (z - 1) ** 2
        if family in {"exp_right", "exp_left"}:
            a_value = parse_expression(parameters["a"])
            return z / (z - a_value)
        if family in {"n_exp_right", "n_exp_left"}:
            a_value = parse_expression(parameters["a"])
            return a_value * z / (z - a_value) ** 2
        if family == "exp_sin_right":
            a_value = parse_expression(parameters["a"])
            b_value = parse_expression(parameters["b"])
            return (a_value * z * sin(b_value)) / (z**2 - 2 * a_value * z * cos(b_value) + a_value**2)
        if family == "exp_cos_right":
            a_value = parse_expression(parameters["a"])
            b_value = parse_expression(parameters["b"])
            return z * (z - a_value * cos(b_value)) / (z**2 - 2 * a_value * z * cos(b_value) + a_value**2)
        if family == "two_sided_annulus":
            a_value = parse_expression(parameters["a"])
            b_value = parse_expression(parameters["b"])
            return z / (z - a_value) - z / (z - b_value)
        raise ValueError(f"Unsupported recognized family: {family}")

