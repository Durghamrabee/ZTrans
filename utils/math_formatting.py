from __future__ import annotations

import html
import re
from functools import lru_cache
from io import BytesIO

from PySide6.QtGui import QPixmap
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from sympy import Expr, latex, pretty, sympify

from core.parser import parse_expression


RELATION_OPERATORS = ("!=", ">=", "<=", "=", ">", "<")
RELATION_LATEX = {
    "!=": r"\ne",
    ">=": r"\ge",
    "<=": r"\le",
    "=": "=",
    ">": ">",
    "<": "<",
}
MATH_LABELS = {
    "equation",
    "expression",
    "final answer",
    "h(z)",
    "impulse response",
    "input",
    "input x[n]",
    "poles",
    "result",
    "roc",
    "simplified h(z)",
    "time sequence",
    "transformed equation",
    "x(z)",
    "y(z)",
    "z-transform",
    "zeros",
}
INLINE_MATH_PATTERN = re.compile(
    r"(X\(z\)|Y\(z\)|H\(z\)|x\[[^\]]+\]|y\[[^\]]+\]|u\[[^\]]+\]|delta\[[^\]]+\]|\|[^|]+\||[A-Za-z]+\([^)]+\))"
)


def to_latex(expr: Expr | str) -> str:
    if isinstance(expr, str):
        expr = _parse_symbolic_text(expr)
    return latex(expr)


def to_pretty_text(expr: Expr | str) -> str:
    if isinstance(expr, str):
        expr = _parse_symbolic_text(expr)
    return pretty(expr)


def as_display_text(expr: Expr | str) -> str:
    return str(expr)


def is_math_text(text: str) -> bool:
    candidate = normalize_math_text(text)
    if not candidate:
        return False
    if candidate.lower() in {"all z", "none", "-"}:
        return True
    if any(operator in candidate for operator in RELATION_OPERATORS):
        return True
    if re.search(r"[A-Za-z]+\[[^\]]+\]", candidate):
        return True
    if re.search(r"[A-Za-z]+\([^)]+\)", candidate):
        return True
    if any(token in candidate for token in ("^", "/", "|", "delta", "sin", "cos", "pi")):
        return True
    return bool(re.fullmatch(r"[A-Za-z0-9_.+-]+", candidate))


def label_prefers_math(label: str) -> bool:
    return label.strip().lower() in MATH_LABELS


def normalize_math_text(text: str) -> str:
    return text.strip().replace("**", "^")


def split_label_value(line: str) -> tuple[str, str] | None:
    if ":" not in line:
        return None
    label, value = line.split(":", maxsplit=1)
    label = label.strip()
    value = value.strip()
    if not label or len(label) > 28 or label.count(" ") > 4:
        return None
    return label, value


def text_to_latex(text: str) -> str | None:
    candidate = normalize_math_text(text).rstrip(".")
    if not candidate:
        return None
    if candidate.lower() == "all z":
        return r"\mathrm{all}\ z"

    relation_latex = _relation_to_latex(candidate)
    if relation_latex is not None:
        return relation_latex
    return _expression_to_latex(candidate)


def format_inline_text(text: str) -> str:
    return text


def render_formula_pixmap(latex_text: str, font_size: int = 22, dpi: int = 220) -> QPixmap:
    pixmap = QPixmap()
    pixmap.loadFromData(_render_formula_png(latex_text, font_size, dpi), "PNG")
    return pixmap


@lru_cache(maxsize=512)
def _render_formula_png(latex_text: str, font_size: int, dpi: int) -> bytes:
    probe = Figure(figsize=(0.01, 0.01), dpi=dpi)
    probe.patch.set_alpha(0)
    probe_canvas = FigureCanvasAgg(probe)
    probe_text = probe.text(0.0, 0.0, f"${latex_text}$", fontsize=font_size)
    probe_canvas.draw()
    bbox = probe_text.get_window_extent(renderer=probe_canvas.get_renderer())

    width = max(bbox.width / dpi + 0.2, 0.25)
    height = max(bbox.height / dpi + 0.16, 0.25)

    figure = Figure(figsize=(width, height), dpi=dpi)
    figure.patch.set_alpha(0)
    canvas = FigureCanvasAgg(figure)
    figure.text(0.03, 0.5, f"${latex_text}$", fontsize=font_size, va="center")
    canvas.draw()

    buffer = BytesIO()
    figure.savefig(buffer, format="png", dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.02)
    return buffer.getvalue()


def _parse_symbolic_text(text: str):
    try:
        return parse_expression(_replace_absolute_value_bars(normalize_math_text(text)))
    except Exception:
        return sympify(text)


def _relation_to_latex(text: str) -> str | None:
    parts = re.split(r"\s*(!=|>=|<=|=|>|<)\s*", text)
    if len(parts) < 3 or len(parts) % 2 == 0:
        return None

    rendered: list[str] = []
    expressions = parts[::2]
    operators = parts[1::2]
    for index, expression in enumerate(expressions):
        latex_expression = _expression_to_latex(expression)
        if latex_expression is None:
            return None
        rendered.append(latex_expression)
        if index < len(operators):
            rendered.append(RELATION_LATEX[operators[index]])
    return " ".join(rendered)


def _expression_to_latex(text: str) -> str | None:
    candidate = normalize_math_text(text)
    if not candidate:
        return None
    if candidate in {"-", "None"}:
        return rf"\mathrm{{{candidate}}}"
    if candidate.lower() == "all z":
        return r"\mathrm{all}\ z"

    if "," in candidate and not any(operator in candidate for operator in RELATION_OPERATORS):
        # A comma inside shift(...) or conv(...) separates arguments,
        # whereas a comma at depth zero separates a displayed list of poles.
        parts = []
        start = depth = 0
        for index, char in enumerate(candidate):
            if char in "([":
                depth += 1
            elif char in ")]":
                depth -= 1
            elif char == "," and depth == 0:
                parts.append(candidate[start:index].strip())
                start = index + 1
        parts.append(candidate[start:].strip())
        if len(parts) > 1:
            rendered = [_expression_to_latex(part) or rf"\mathrm{{{part}}}" for part in parts]
            return r",\; ".join(rendered)

    sequence_match = re.fullmatch(r"([A-Za-z]+)\[([^\[\]]+)\]", candidate)
    if sequence_match:
        head = r"\delta" if sequence_match.group(1) == "delta" else sequence_match.group(1)
        inner = _expression_to_latex(sequence_match.group(2)) or sequence_match.group(2)
        return rf"{head}\left[{inner}\right]"

    transform_match = re.fullmatch(r"([A-Za-z]+)\((.+)\)", candidate)
    if transform_match and transform_match.group(1) in {"X", "Y", "H"}:
        inner = _expression_to_latex(transform_match.group(2)) or transform_match.group(2)
        return rf"{transform_match.group(1)}\left({inner}\right)"

    prepared = _replace_absolute_value_bars(candidate)
    try:
        return latex(parse_expression(prepared))
    except Exception:
        try:
            return latex(sympify(prepared))
        except Exception:
            return _raw_text_to_latexish(candidate)


def _replace_absolute_value_bars(text: str) -> str:
    previous = None
    updated = text
    while previous != updated and "|" in updated:
        previous = updated
        updated = re.sub(r"\|([^|]+)\|", r"Abs(\1)", updated)
    return updated


def _raw_text_to_latexish(text: str) -> str | None:
    candidate = normalize_math_text(text)
    if not candidate:
        return None

    converted = re.sub(r"Sum_\{([^{}]+)\}\^\{([^{}]+)\}", r"\\sum_{\1}^{\2}", candidate)
    converted = re.sub(r"\binf\b", r"\\infty", converted)
    converted = converted.replace("delta", r"\delta")
    converted = converted.replace("*", r"\,")

    def _sequence_replacer(match: re.Match[str]) -> str:
        head = r"\delta" if match.group(1) == "delta" else match.group(1)
        return rf"{head}\left[{match.group(2)}\right]"

    converted = re.sub(r"([A-Za-z]+)\[([^\]]+)\]", _sequence_replacer, converted)
    converted = re.sub(r"\|([^|]+)\|", r"\\left|\1\\right|", converted)
    if any(character.isalpha() for character in converted):
        return converted
    return None
