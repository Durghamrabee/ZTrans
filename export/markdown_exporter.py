from __future__ import annotations

from core.derivation_engine import WorkedStep


def export_result_to_markdown(title: str, input_expression: str, result_expression: str,
                              roc: str, steps: list[WorkedStep | str], notes: list[str]) -> str:
    lines = [f"# {title}", "", f"**Input** `{input_expression}`", "",
             f"**Result** `{result_expression}`", "", f"**ROC** `{roc}`"]
    if steps:
        lines.extend(["", "## Steps", ""])
    for index, item in enumerate(steps, start=1):
        step = item if isinstance(item, WorkedStep) else WorkedStep(item)
        lines.append(f"{index}. {step.explanation}")
        if step.latex:
            lines.extend(["", "    $$", "    " + step.latex, "    $$", ""])
        elif step.equation:
            lines.append(f"    `{step.equation}`")
    if notes:
        lines.extend(["", "## Notes", ""])
        lines.extend(f"- {note}" for note in notes)
    return "\n".join(lines)
