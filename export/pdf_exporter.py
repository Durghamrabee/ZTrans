from __future__ import annotations

from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer


def export_report_to_pdf(
    path: Path,
    title: str,
    input_expression: str,
    recognized_type: str,
    result_expression: str,
    roc: str,
    steps: list[str],
    notes: list[str],
    plot_paths: list[Path] | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    document = SimpleDocTemplate(str(path), pagesize=A4)
    story = [
        Paragraph(title, styles["Title"]),
        Spacer(1, 12),
        Paragraph(f"Generated: {datetime.now():%Y-%m-%d %H:%M}", styles["Normal"]),
        Paragraph(f"Input: {input_expression}", styles["Normal"]),
        Paragraph(f"Recognized Type: {recognized_type}", styles["Normal"]),
        Paragraph(f"Result: {result_expression}", styles["Normal"]),
        Paragraph(f"ROC: {roc}", styles["Normal"]),
        Spacer(1, 12),
        Paragraph("Derivation Steps", styles["Heading2"]),
    ]
    for step in steps:
        story.append(Paragraph(f"- {step}", styles["BodyText"]))
    if notes:
        story.extend([Spacer(1, 12), Paragraph("Notes", styles["Heading2"])])
        for note in notes:
            story.append(Paragraph(f"- {note}", styles["BodyText"]))
    for plot_path in plot_paths or []:
        if plot_path.exists():
            story.extend([Spacer(1, 12), Image(str(plot_path), width=420, height=300)])
    document.build(story)
