from __future__ import annotations

from sympy import latex

from core.parser import parse_expression


def export_result_to_latex(title: str, input_expression: str, result_expression: str, roc: str, steps: list[str]) -> str:
    try:
        input_latex = latex(parse_expression(input_expression))
    except Exception:
        input_latex = input_expression
    try:
        result_latex = latex(parse_expression(result_expression))
    except Exception:
        result_latex = result_expression
    steps_block = "\n".join(f"\\item {step}" for step in steps)
    return (
        "\\section*{" + title + "}\n"
        "\\textbf{Input:} $" + input_latex + "$\\\\\n"
        "\\textbf{Result:} $" + result_latex + "$\\\\\n"
        "\\textbf{ROC:} " + roc + "\n"
        "\\begin{enumerate}\n"
        + steps_block
        + "\n\\end{enumerate}\n"
    )

