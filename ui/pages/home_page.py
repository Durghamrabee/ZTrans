from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QGridLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ui.widgets.result_card import ResultCard


class HomePage(QWidget):
    navigate_requested = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        title = QLabel("Z-Transform Solver Studio")
        title.setObjectName("TitleLabel")
        subtitle = QLabel("A modular desktop workspace for symbolic Z-transform solving, ROC reasoning, visualization, system analysis, and revision.")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        quick_layout = QGridLayout()
        buttons = [
            ("Solve Forward Z", "solve"),
            ("Inverse Z", "inverse"),
            ("Lookup Pairs", "lookup"),
            ("Practice", "practice"),
            ("Examples", "examples"),
            ("H(z) Analysis", "hz_analysis"),
        ]
        for index, (label, page_id) in enumerate(buttons):
            button = QPushButton(label)
            button.clicked.connect(lambda _checked=False, target=page_id: self.navigate_requested.emit(target))
            quick_layout.addWidget(button, index // 3, index % 3)
        layout.addLayout(quick_layout)

        cards_layout = QGridLayout()
        card_data = [
            ("Forward / Inverse", "Solve standard pairs, rational inverses, and ROC-dependent answers."),
            ("Visual Analysis", "Inspect pole-zero locations, ROC geometry, sequences, and frequency response."),
            ("Learning + Practice", "Read derivations, browse examples, and train with guided exercises."),
        ]
        for index, (heading, body) in enumerate(card_data):
            card = ResultCard(heading)
            card.set_text(body)
            cards_layout.addWidget(card, 0, index)
        layout.addLayout(cards_layout)
        layout.addStretch(1)

