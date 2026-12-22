from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget

from ui.widgets.math_view import MathView


class ExamplesPage(QWidget):
    example_selected = Signal(object)

    def __init__(self, examples_manager, parent=None) -> None:
        super().__init__(parent)
        self.examples = examples_manager.load_examples()
        layout = QVBoxLayout(self)
        title = QPushButton("Open Selected Example")
        title.clicked.connect(self._emit_selected)
        row = QHBoxLayout()
        self.list_widget = QListWidget()
        self.preview = MathView()
        self.list_widget.currentItemChanged.connect(self._update_preview)
        row.addWidget(self.list_widget, 1)
        row.addWidget(self.preview, 2)
        layout.addWidget(title)
        layout.addLayout(row)
        for example in self.examples:
            item = QListWidgetItem(example.title)
            item.setData(256, example)
            self.list_widget.addItem(item)
        if self.list_widget.count():
            self.list_widget.setCurrentRow(0)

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

    def _emit_selected(self) -> None:
        item = self.list_widget.currentItem()
        if item is not None:
            self.example_selected.emit(item.data(256))
