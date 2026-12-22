from __future__ import annotations

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QHBoxLayout, QListWidget, QListWidgetItem, QVBoxLayout

from core.models import ExampleRecord
from ui.widgets.math_view import MathView


class ExamplePickerDialog(QDialog):
    def __init__(self, examples: list[ExampleRecord], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Open Example")
        self.examples = examples
        self.selected_example: ExampleRecord | None = None

        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.list_widget = QListWidget()
        self.preview = MathView()
        row.addWidget(self.list_widget, 1)
        row.addWidget(self.preview, 2)
        layout.addLayout(row)

        for example in examples:
            item = QListWidgetItem(example.title)
            item.setData(256, example)
            self.list_widget.addItem(item)
        self.list_widget.currentItemChanged.connect(self._update_preview)
        if self.list_widget.count():
            self.list_widget.setCurrentRow(0)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._accept_selected)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _update_preview(self) -> None:
        item = self.list_widget.currentItem()
        if item is None:
            return
        example = item.data(256)
        self.preview.set_math_text(
            "\n".join(
                [
                    example.title,
                    "",
                    f"Category: {example.category}",
                    f"Input Type: {example.input_type}",
                    f"Expression: {example.input_expression}",
                    f"ROC: {example.roc or '-'}",
                    f"Expected: {example.expected_output_summary}",
                    "",
                    example.notes,
                ]
            )
        )

    def _accept_selected(self) -> None:
        item = self.list_widget.currentItem()
        self.selected_example = item.data(256) if item else None
        if self.selected_example is not None:
            self.accept()
