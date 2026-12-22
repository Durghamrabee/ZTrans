from __future__ import annotations


def export_result_to_markdown(title: str, input_expression: str, result_expression: str, roc: str, steps: list[str], notes: list[str]) -> str:
    lines = [
        f"# {title}",
        "",
        f"**Input**: `{input_expression}`",
        f"**Result**: `{result_expression}`",
        f"**ROC**: {roc}",
        "",
        "## Steps",
    ]
    for index, step in enumerate(steps, start=1):
        lines.append(f"{index}. {step}")
    if notes:
        lines.extend(["", "## Notes"])
        for note in notes:
            lines.append(f"- {note}")
    return "\n".join(lines)

