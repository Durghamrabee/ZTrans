from __future__ import annotations

from sympy import cancel

from core.derivation_engine import DerivationEngine
from core.inverse_solver import InverseZSolver
from core.models import SolveResult
from core.normalizer import to_bracket_notation, to_display_string
from core.parser import conv, parse_expression, reverse, shift
from core.properties import PropertyEngine, expand_motion
from core.recognizer import SignalRecognizer
from core.roc_engine import RocEngine, exact_coefficients, roc_bounds
from core.sequence_generator import SequenceGenerator
from core.simplifier import build_alternative_forms
from core.transform_pairs_loader import TransformPairsLoader
from core.validation import check_samples, value_notes, value_theorems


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
        expr = exact_coefficients(parse_expression(text))
        engine = PropertyEngine()
        spectrum = engine.transform(expr)
        result_expr = cancel(spectrum.value)
        region = spectrum.region()
        roc = region.text
        if region.upper is None:
            kind = "finite" if region.lower in (None, 0) else "right-sided"
        else:
            kind = "left-sided" if region.lower is None else "two-sided"

        normalized = to_bracket_notation(to_display_string(expr))
        label = "Convolution" if expr.has(conv) else "Transform properties"
        pair_id = None
        metadata = {}
        steps = []
        notes = []
        # Preserve the standard pair explanations where they match the actual ROC.
        if not expr.has(shift, reverse, conv) and (not expr.is_Add or len(expr.args) == 2):
            match = self.recognizer.recognize(expr)
            if match.matched:
                description = self.roc_engine.describe(match.family, match.parameters, match.class_type)
                if roc_bounds(description.roc) == roc_bounds(roc):
                    roc = description.roc
                    label, pair_id = match.display_name, match.pair_id
                    metadata.update(parameters=match.parameters, confidence=match.confidence)
                    notes.append(description.explanation)
                    pair = self.pairs_loader.by_id(pair_id or "")
                    if pair:
                        context = dict(match.parameters, input_expression=normalized,
                                       result_expression=to_display_string(result_expr), roc=roc)
                        steps = self.derivation_engine.render(pair.derivation_template_id, derivation_style, context)

        output = to_display_string(result_expr)
        if not steps and derivation_style != "result_only":
            steps = engine.steps + [f"After cancellation, X(z) = {output}.", f"ROC: {roc}."]
        samples = []
        if expr.has(conv):
            # Recover the exact convolution, including infinite tails, using
            # the common ROC of the operands rather than a truncated sum.
            inverse = InverseZSolver(self.derivation_engine, self.roc_engine, self.sequence_generator)
            convolution = inverse.solve(output, roc, "result_only")
            metadata["time_expression"] = convolution.result_expression
            notes.append("Convolution result y[n] = " + convolution.result_expression)
            samples = convolution.sequence_samples
        else:
            try:
                samples = self.sequence_generator.generate(expand_motion(expr))
            except (TypeError, ValueError, ArithmeticError):
                notes.append("Specify numerical parameters to display time samples.")
        poles, zeros = self.roc_engine.poles_and_zeros(result_expr)
        values = value_theorems(result_expr, roc)
        metadata["values"] = values
        notes.extend(value_notes(values))
        return SolveResult(
            mode="forward",
            input_expression=text,
            normalized_input=normalized,
            recognized_signal=label,
            result_expression=output,
            roc=roc,
            class_type=kind,
            pair_id=pair_id,
            alternative_forms=build_alternative_forms(result_expr),
            steps=steps,
            notes=notes,
            poles=poles,
            zeros=zeros,
            recognized_pattern=label,
            sequence_samples=samples,
            verification=check_samples(result_expr, roc, samples),
            metadata=metadata,
        )
