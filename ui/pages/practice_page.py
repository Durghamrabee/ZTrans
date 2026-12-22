from __future__ import annotations

import random

from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ui.widgets.math_view import MathView


class PracticePage(QWidget):
    def __init__(self, examples_manager, parent=None) -> None:
        super().__init__(parent)
        self.questions = examples_manager.load_practice_questions()
        self.current_question = None
        self.score = 0
        self.attempts = 0

        layout = QVBoxLayout(self)
        title = QLabel("Practice Mode")
        title.setObjectName("TitleLabel")
        self.prompt_view = MathView()
        self.answer_view = MathView()
        self.answer_view.hide()
        self.score_label = QLabel("Score: 0 / 0")
        controls = QHBoxLayout()
        self.next_button = QPushButton("Next Question")
        self.reveal_button = QPushButton("Reveal Answer")
        self.correct_button = QPushButton("Mark Correct")
        self.incorrect_button = QPushButton("Mark Incorrect")
        self.next_button.clicked.connect(self.next_question)
        self.reveal_button.clicked.connect(self.answer_view.show)
        self.correct_button.clicked.connect(lambda: self._mark(True))
        self.incorrect_button.clicked.connect(lambda: self._mark(False))
        for button in (self.next_button, self.reveal_button, self.correct_button, self.incorrect_button):
            controls.addWidget(button)
        layout.addWidget(title)
        layout.addWidget(self.score_label)
        layout.addWidget(self.prompt_view)
        layout.addLayout(controls)
        layout.addWidget(self.answer_view)
        self.next_question()

    def next_question(self) -> None:
        if not self.questions:
            self.prompt_view.set_math_text("No practice questions are available.")
            return
        self.current_question = random.choice(self.questions)
        self.prompt_view.set_math_text(f"{self.current_question.title}\n\n{self.current_question.prompt}")
        self.answer_view.set_math_text(self.current_question.answer + "\n\n" + "\n".join(self.current_question.steps))
        self.answer_view.hide()

    def _mark(self, correct: bool) -> None:
        self.attempts += 1
        if correct:
            self.score += 1
        self.score_label.setText(f"Score: {self.score} / {self.attempts}")
        self.next_question()
