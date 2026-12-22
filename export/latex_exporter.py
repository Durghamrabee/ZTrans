"""LaTeX fragments for a document using amsmath, amssymb and graphicx."""
from __future__ import annotations

from core.derivation_engine import WorkedStep, math_tex
from core.parser import parse_expression
from utils.math_formatting import text_to_latex


def _text(value: str) -> str:
    escapes = {
        "\\": r"\textbackslash{}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
        "<": r"\textless{}", ">": r"\textgreater{}",
    }
    return "".join(escapes.get(c, "\\" + c if c in "%#_&{}$" else c) for c in value)


def _formula(source: str) -> str:
    try:
        return " = ".join(math_tex(parse_expression(side)) for side in source.split("="))
    except (ValueError, TypeError, SyntaxError):
        return r"\text{" + _text(source) + "}"


def _display(formula: str) -> str:
    # Shrink long expressions only when their natural width exceeds the page.
    return (r"\par\begingroup\centering" "\n"
            r"\sbox0{$\displaystyle " + formula + r"$}" "\n"
            r"\ifdim\wd0>\linewidth\resizebox{\linewidth}{!}{\usebox0}"
            r"\else\usebox0\fi\par\endgroup")


def export_result_to_latex(title: str, input_expression: str, result_expression: str,
                           roc: str, steps: list[WorkedStep | str]) -> str:
    lines = [r"% Requires \usepackage{amsmath,amssymb,graphicx}",
             r"\section*{" + _text(title) + "}",
             r"\textbf{Input}", _display(_formula(input_expression)),
             r"\textbf{Result}", _display(_formula(result_expression))]
    if roc:
        formula = text_to_latex(roc)
        lines.extend([r"\textbf{ROC}", _display(formula) if formula else _text(roc)])
    if steps:
        lines.append(r"\begin{enumerate}")
        for item in steps:
            step = item if isinstance(item, WorkedStep) else WorkedStep(item)
            lines.append(r"\item " + _text(step.explanation))
            if step.latex:
                lines.append(_display(step.latex))
            elif step.equation:
                lines.append(_text(step.equation))
        lines.append(r"\end{enumerate}")
    return "\n".join(lines) + "\n"
