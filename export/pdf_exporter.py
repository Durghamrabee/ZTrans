from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer

from core.derivation_engine import WorkedStep
from utils.math_formatting import render_formula_png


def export_report_to_pdf(
    path: Path,
    title: str,
    input_expression: str,
    recognized_type: str,
    result_expression: str,
    roc: str,
    steps: list[WorkedStep | str],
    notes: list[str],
    plot_paths: list[Path] | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    document = SimpleDocTemplate(str(path), pagesize=A4, title=title)
    story = [Paragraph(escape(title), styles["Title"]), Spacer(1, 12)]
    for label, value in [("Generated", f"{datetime.now():%Y-%m-%d %H:%M}"),
                         ("Input", input_expression), ("Recognized type", recognized_type),
                         ("Result", result_expression), ("ROC", roc)]:
        story.append(Paragraph(f"<b>{label}</b> {escape(value)}", styles["BodyText"]))
    if steps:
        story.append(Paragraph("Derivation steps", styles["Heading2"]))
    for number, item in enumerate(steps, 1):
        step = item if isinstance(item, WorkedStep) else WorkedStep(item)
        card = [Paragraph(f"<b>{number}.</b> {escape(step.explanation)}", styles["BodyText"])]
        if step.equation:
            try:
                if not step.latex:
                    raise ValueError("Plain text")
                png = render_formula_png(step.latex, 13, 200)
                image = Image(BytesIO(png))
                scale = min(72/200, (document.width-18)/image.imageWidth, 120/image.imageHeight)
                image.drawWidth, image.drawHeight = image.imageWidth*scale, image.imageHeight*scale
                card.extend([Spacer(1, 5), image])
            except (ValueError, RuntimeError):
                card.append(Paragraph(escape(step.equation), styles["Code"]))
        story.append(KeepTogether(card + [Spacer(1, 5)]))
    if notes:
        story.append(Paragraph("Notes", styles["Heading2"]))
        story.extend(Paragraph(escape(note), styles["BodyText"]) for note in notes)
    for plot_path in plot_paths or []:
        if plot_path.exists():
            image = Image(str(plot_path))
            scale = min(420/image.imageWidth, 300/image.imageHeight)
            image.drawWidth, image.drawHeight = image.imageWidth*scale, image.imageHeight*scale
            story.extend([Spacer(1, 12), image])
    document.build(story)
