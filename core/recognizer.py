from __future__ import annotations

from sympy import Wild, cos, simplify, sin

from core.models import RecognitionResult
from core.normalizer import to_bracket_notation, to_display_string
from core.parser import delta, n, u


A = Wild("A", exclude=[n])
B = Wild("B", exclude=[n])
C = Wild("C", exclude=[n])


class SignalRecognizer:
    def recognize(self, expr) -> RecognitionResult:
        direct = self._recognize_direct(expr)
        if direct.matched:
            return direct
        if expr.is_Add and len(expr.args) == 2:
            add_terms = [self._recognize_direct(term) for term in expr.args]
            if all(item.matched for item in add_terms):
                families = {item.family for item in add_terms}
                if "exp_right" in families and "exp_left" in families:
                    bases = {item.family: item.parameters["a"] for item in add_terms}
                    params = {"a": bases["exp_right"], "b": bases["exp_left"]}
                    return RecognitionResult(
                        matched=True,
                        family="two_sided_annulus",
                        display_name="Two-Sided Annular ROC Case",
                        normalized_expression=to_bracket_notation(to_display_string(expr)),
                        parameters=params,
                        pair_id="two_sided_annulus",
                        class_type="two-sided",
                        notes=["Detected a sum of a right-sided and left-sided exponential."],
                        confidence=0.85,
                    )
        return RecognitionResult(
            matched=False,
            normalized_expression=to_bracket_notation(to_display_string(expr)),
            notes=["The expression is not in the currently supported transform family set."],
        )

    def _recognize_direct(self, expr) -> RecognitionResult:
        if expr == delta(n):
            return self._result(expr, "delta_basic", "Unit Sample", {}, "delta_0", "two-sided", 1.0)

        if getattr(expr, "func", None) == delta:
            argument = expr.args[0]
            shift = simplify(n - argument)
            if not shift.has(n):
                return self._result(
                    expr,
                    "delta_shifted",
                    "Shifted Unit Sample",
                    {"n0": to_display_string(shift)},
                    "delta_shifted",
                    "two-sided",
                    0.98,
                )

        right_step = u(n)
        left_step = u(-n - 1)

        right = self._strip_step(expr, right_step)
        if right is not None:
            return self._recognize_right(expr, right)

        left = self._strip_step(expr, left_step)
        if left is not None:
            return self._recognize_left(expr, left)

        return RecognitionResult(matched=False, normalized_expression=to_bracket_notation(to_display_string(expr)))

    def _strip_step(self, expr, step_expr):
        candidate = simplify(expr / step_expr)
        if candidate.has(u):
            return None
        if simplify(candidate * step_expr - expr) == 0:
            return candidate
        return None

    def _recognize_right(self, original, factor):
        if factor == 1:
            return self._result(original, "unit_step", "Unit Step", {}, "unit_step", "right-sided", 1.0)
        if simplify(factor - n) == 0:
            return self._result(original, "n_unit_step", "Ramp Sequence", {}, "n_unit_step", "right-sided", 0.99)

        base = self._extract_base(factor)
        if base is not None:
            return self._result(
                original,
                "exp_right",
                "Right-Sided Exponential",
                {"a": to_display_string(base)},
                "exp_right",
                "right-sided",
                0.98,
            )

        base = self._extract_base(simplify(factor / n))
        if base is not None and simplify(factor - n * base**n) == 0:
            return self._result(
                original,
                "n_exp_right",
                "Weighted Right-Sided Exponential",
                {"a": to_display_string(base)},
                "n_exp_right",
                "right-sided",
                0.95,
            )

        match = factor.match(A**n * sin(B * n))
        if match:
            return self._result(
                original,
                "exp_sin_right",
                "Exponentially Weighted Sine",
                {"a": to_display_string(match[A]), "b": to_display_string(match[B])},
                "exp_sin_right",
                "right-sided",
                0.94,
            )
        match = factor.match(A**(-n) * sin(B * n))
        if match:
            return self._result(
                original,
                "exp_sin_right",
                "Exponentially Weighted Sine",
                {"a": to_display_string(1 / match[A]), "b": to_display_string(match[B])},
                "exp_sin_right",
                "right-sided",
                0.94,
            )

        match = factor.match(A**n * cos(B * n))
        if match:
            return self._result(
                original,
                "exp_cos_right",
                "Exponentially Weighted Cosine",
                {"a": to_display_string(match[A]), "b": to_display_string(match[B])},
                "exp_cos_right",
                "right-sided",
                0.94,
            )
        match = factor.match(A**(-n) * cos(B * n))
        if match:
            return self._result(
                original,
                "exp_cos_right",
                "Exponentially Weighted Cosine",
                {"a": to_display_string(1 / match[A]), "b": to_display_string(match[B])},
                "exp_cos_right",
                "right-sided",
                0.94,
            )

        return RecognitionResult(matched=False, normalized_expression=to_bracket_notation(to_display_string(original)))

    def _recognize_left(self, original, factor):
        if simplify(factor + 1) == 0:
            return self._result(original, "unit_step_left", "Left-Sided Step", {}, "unit_step_left", "left-sided", 1.0)

        base = self._extract_base(simplify(-factor))
        if base is not None:
            return self._result(
                original,
                "exp_left",
                "Left-Sided Exponential",
                {"a": to_display_string(base)},
                "exp_left",
                "left-sided",
                0.98,
            )

        positive_factor = simplify(-factor)
        base = self._extract_base(simplify(positive_factor / n))
        if base is not None and simplify(positive_factor - n * base**n) == 0:
            return self._result(
                original,
                "n_exp_left",
                "Weighted Left-Sided Exponential",
                {"a": to_display_string(base)},
                "n_exp_left",
                "left-sided",
                0.95,
            )

        return RecognitionResult(matched=False, normalized_expression=to_bracket_notation(to_display_string(original)))

    def _extract_base(self, expr):
        match = expr.match(A**n)
        if match:
            return simplify(match[A])
        match = expr.match(A**(-n))
        if match:
            return simplify(1 / match[A])
        return None

    def _result(self, expr, family, display_name, parameters, pair_id, class_type, confidence):
        return RecognitionResult(
            matched=True,
            family=family,
            display_name=display_name,
            normalized_expression=to_bracket_notation(to_display_string(expr)),
            parameters=parameters,
            pair_id=pair_id,
            class_type=class_type,
            confidence=confidence,
            notes=[f"Matched supported family: {display_name}."],
        )
