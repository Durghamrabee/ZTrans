from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QMainWindow, QPushButton, QSplitter, QTextEdit, QVBoxLayout, QWidget

from app.constants import APP_NAME
from core.models import HistoryEntry
from export.image_exporter import save_figure
from export.latex_exporter import export_result_to_latex
from export.markdown_exporter import export_result_to_markdown
from export.pdf_exporter import export_report_to_pdf
from ui.dialogs.about_dialog import AboutDialog
from ui.dialogs.example_picker_dialog import ExamplePickerDialog
from ui.dialogs.settings_dialog import SettingsDialog
from ui.navigation import NavigationSidebar
from ui.pages.difference_eq_page import DifferenceEquationPage
from ui.pages.examples_page import ExamplesPage
from ui.pages.favorites_page import FavoritesPage
from ui.pages.history_page import HistoryPage
from ui.pages.home_page import HomePage
from ui.pages.hz_analysis_page import HzAnalysisPage
from ui.pages.inverse_page import InversePage
from ui.pages.learn_page import LearnPage
from ui.pages.lookup_page import LookupPage
from ui.pages.pairs_browser_page import PairsBrowserPage
from ui.pages.practice_page import PracticePage
from ui.pages.settings_page import SettingsPage
from ui.pages.solve_page import SolvePage
from ui.status_bar import AppStatusBar
from ui.toolbar import AppToolBar
from ui.widgets.math_view import MathView
from utils.error_helpers import friendly_error_message


class MainWindow(QMainWindow):
    def __init__(self, services, settings, parent=None) -> None:
        super().__init__(parent)
        self.services = services
        self.settings = settings
        self.current_payload = None
        self.page_widgets: dict[str, QWidget] = {}

        self.setWindowTitle(APP_NAME)
        self.resize(1500, 920)
        self._build_ui()
        self._wire_toolbar()
        self._restore_from_session()

    def _build_ui(self) -> None:
        self.toolbar = AppToolBar(self.services["localization"], self)
        self.addToolBar(self.toolbar)
        self.status = AppStatusBar(self)
        self.setStatusBar(self.status)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        self.navigation = NavigationSidebar()
        self.navigation.page_selected.connect(self.set_current_page)

        self.stack = self.services["qt"].QStackedWidget()
        self._build_pages()

        self.right_panel = QWidget()
        right_layout = QVBoxLayout(self.right_panel)
        self.summary_view = MathView()
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Problem notes for the current workspace...")
        self.save_note_button = QPushButton("Save Note")
        self.save_note_button.clicked.connect(self._save_current_note)
        right_layout.addWidget(self.summary_view, 3)
        right_layout.addWidget(self.notes_edit, 2)
        right_layout.addWidget(self.save_note_button)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self.navigation)
        splitter.addWidget(self.stack)
        splitter.addWidget(self.right_panel)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        splitter.setSizes([220, 920, 280])
        layout.addWidget(splitter)

        self.right_panel.setVisible(self.settings.show_right_panel)
        self.status.show_message_text(self.services["localization"].get("status.ready"))

    def _build_pages(self) -> None:
        self.page_widgets = {
            "home": HomePage(),
            "lookup": LookupPage(self.services["pairs_loader"]),
            "solve": SolvePage(self.services),
            "learn": LearnPage(self.services),
            "inverse": InversePage(self.services),
            "pairs_browser": PairsBrowserPage(self.services["pairs_loader"]),
            "difference_equations": DifferenceEquationPage(self.services),
            "hz_analysis": HzAnalysisPage(self.services),
            "practice": PracticePage(self.services["examples_manager"]),
            "examples": ExamplesPage(self.services["examples_manager"]),
            "history": HistoryPage(),
            "favorites": FavoritesPage(),
            "settings": SettingsPage(self.settings, self.services["theme_manager"].available_themes()),
        }

        self.page_order = list(self.page_widgets.keys())
        for page_id in self.page_order:
            widget = self.page_widgets[page_id]
            self.stack.addWidget(widget)

        self.page_widgets["home"].navigate_requested.connect(self.set_current_page)
        self.page_widgets["examples"].example_selected.connect(self.open_example_record)
        self.page_widgets["history"].reopen_requested.connect(self.reopen_history_entry)
        self.page_widgets["history"].favorite_requested.connect(self.add_favorite)
        self.page_widgets["favorites"].reopen_requested.connect(self.reopen_history_entry)
        self.page_widgets["favorites"].favorite_requested.connect(self.add_favorite)
        self.page_widgets["settings"].save_requested.connect(self.apply_settings)

        for page_id in ("solve", "learn", "inverse", "difference_equations", "hz_analysis"):
            page = self.page_widgets[page_id]
            page.result_ready.connect(self.handle_result_payload)
            page.message.connect(self.status.show_message_text)

    def _wire_toolbar(self) -> None:
        self.toolbar.actions_map["new_problem"].triggered.connect(self.new_problem)
        self.toolbar.actions_map["open_example"].triggered.connect(self.open_example_picker)
        self.toolbar.actions_map["save_session"].triggered.connect(self.save_session_as)
        self.toolbar.actions_map["load_session"].triggered.connect(self.load_session_from_dialog)
        self.toolbar.actions_map["export_pdf"].triggered.connect(self.export_pdf)
        self.toolbar.actions_map["export_markdown"].triggered.connect(self.export_markdown)
        self.toolbar.actions_map["copy_result"].triggered.connect(self.copy_result)
        self.toolbar.actions_map["copy_latex"].triggered.connect(self.copy_latex)
        self.toolbar.actions_map["settings"].triggered.connect(self.open_settings_dialog)
        self.toolbar.actions_map["about"].triggered.connect(self.open_about_dialog)

    def set_current_page(self, page_id: str) -> None:
        if page_id not in self.page_widgets:
            return
        self.stack.setCurrentWidget(self.page_widgets[page_id])
        self.navigation.set_current_page(page_id)
        self.services["app_state"].session.current_page = page_id

    def new_problem(self) -> None:
        page = self.stack.currentWidget()
        if hasattr(page, "clear_problem"):
            page.clear_problem()
        self.current_payload = None
        self.summary_view.set_math_text("Start a new problem from any solver page.")
        self.notes_edit.clear()
        self.status.show_message_text("Workspace cleared.")

    def open_example_picker(self) -> None:
        dialog = ExamplePickerDialog(self.services["examples_manager"].load_examples(), self)
        if dialog.exec() and dialog.selected_example is not None:
            self.open_example_record(dialog.selected_example)

    def open_example_record(self, example) -> None:
        if example.input_type == "inverse":
            self.set_current_page("inverse")
            self.page_widgets["inverse"].load_example(example)
        elif example.input_type == "difference_equation":
            self.set_current_page("difference_equations")
            self.page_widgets["difference_equations"].load_example(example)
        elif example.input_type == "hz_analysis":
            self.set_current_page("hz_analysis")
            self.page_widgets["hz_analysis"].load_example(example)
        else:
            target = "learn" if example.category == "learn" else "solve"
            self.set_current_page(target)
            self.page_widgets[target].load_example(example)

    def handle_result_payload(self, payload: dict) -> None:
        self.current_payload = payload
        entry: HistoryEntry = payload["entry"]
        self.services["app_state"].session.history.insert(0, entry)
        self.services["app_state"].set_result(
            {
                "title": payload["title"],
                "mode": payload["mode"],
                "input_expression": entry.input_expression,
                "result_expression": entry.result_expression,
                "roc": entry.roc,
            }
        )
        self.update_history_views()
        self.summary_view.set_math_text(
            "\n".join(
                [
                    payload["title"],
                    "",
                    f"Input: {entry.input_expression}",
                    f"Result: {entry.result_expression}",
                    f"ROC: {entry.roc}",
                ]
            )
        )
        self.notes_edit.setPlainText(entry.notes)

    def update_history_views(self) -> None:
        self.page_widgets["history"].set_entries(self.services["app_state"].session.history)
        self.page_widgets["favorites"].set_entries(self.services["app_state"].session.favorites)

    def add_favorite(self, entry: HistoryEntry) -> None:
        existing = [item for item in self.services["app_state"].session.favorites if item.input_expression == entry.input_expression and item.mode == entry.mode]
        if not existing:
            entry.favorite = True
            self.services["app_state"].session.favorites.insert(0, entry)
            self.update_history_views()
            self.status.show_message_text("Added to favorites.")

    def reopen_history_entry(self, entry: HistoryEntry) -> None:
        if entry.mode == "forward":
            self.set_current_page("solve")
            self.page_widgets["solve"].formula_input.set_text(entry.input_expression)
            self.page_widgets["solve"].solve()
        elif entry.mode == "inverse":
            self.set_current_page("inverse")
            self.page_widgets["inverse"].input_box.set_text(entry.input_expression)
            self.page_widgets["inverse"].roc_edit.setText(entry.roc)
            self.page_widgets["inverse"].solve()
        elif entry.mode == "hz_analysis":
            self.set_current_page("hz_analysis")
            self.page_widgets["hz_analysis"].expression_edit.setText(entry.input_expression)
            self.page_widgets["hz_analysis"].roc_edit.setText(entry.roc)
            self.page_widgets["hz_analysis"].analyze()
        elif entry.mode == "difference_equation":
            self.set_current_page("difference_equations")
            self.page_widgets["difference_equations"].equation_edit.setText(entry.input_expression)

    def copy_result(self) -> None:
        if self.current_payload is None:
            self.status.show_message_text("No result is available to copy.")
            return
        result = self.current_payload["entry"].result_expression
        self.services["app"].clipboard().setText(result)
        self.status.show_message_text("Result copied to clipboard.")

    def copy_latex(self) -> None:
        if self.current_payload is None:
            self.status.show_message_text("No result is available to export.")
            return
        entry = self.current_payload["entry"]
        result_obj = self.current_payload["result"]
        latex_text = export_result_to_latex(self.current_payload["title"], entry.input_expression, entry.result_expression, entry.roc, getattr(result_obj, "steps", []))
        self.services["app"].clipboard().setText(latex_text)
        self.status.show_message_text("LaTeX copied to clipboard.")

    def export_markdown(self) -> None:
        if self.current_payload is None:
            self.status.show_message_text("No result is available to export.")
            return
        path_text, _ = QFileDialog.getSaveFileName(self, "Export Markdown", "", "Markdown Files (*.md)")
        if not path_text:
            return
        entry = self.current_payload["entry"]
        result_obj = self.current_payload["result"]
        markdown = export_result_to_markdown(
            self.current_payload["title"],
            entry.input_expression,
            entry.result_expression,
            entry.roc,
            getattr(result_obj, "steps", []),
            getattr(result_obj, "notes", []),
        )
        Path(path_text).write_text(markdown, encoding="utf-8")
        self.status.show_message_text("Markdown exported.")

    def export_pdf(self) -> None:
        if self.current_payload is None:
            self.status.show_message_text("No result is available to export.")
            return
        path_text, _ = QFileDialog.getSaveFileName(self, "Export PDF", "", "PDF Files (*.pdf)")
        if not path_text:
            return
        entry = self.current_payload["entry"]
        result_obj = self.current_payload["result"]
        temp_dir = self.services["config"].user_data_dir / "exports"
        temp_dir.mkdir(parents=True, exist_ok=True)
        plot_paths: list[Path] = []
        for name, figure in self.current_payload.get("figures", {}).items():
            file_name = f"{name.lower().replace(' ', '_')}.png"
            export_path = temp_dir / file_name
            save_figure(figure, export_path)
            plot_paths.append(export_path)
        export_report_to_pdf(
            Path(path_text),
            self.current_payload["title"],
            entry.input_expression,
            entry.title,
            entry.result_expression,
            entry.roc,
            getattr(result_obj, "steps", []),
            getattr(result_obj, "notes", []),
            plot_paths,
        )
        self.status.show_message_text("PDF exported.")

    def save_session_as(self) -> None:
        path_text, _ = QFileDialog.getSaveFileName(self, "Save Session", "", "Session Files (*.json)")
        if not path_text:
            return
        self.services["session_manager"].save(self.services["app_state"].session, Path(path_text))
        self._remember_recent_file(path_text)
        self.status.show_message_text("Session saved.")

    def load_session_from_dialog(self) -> None:
        path_text, _ = QFileDialog.getOpenFileName(self, "Load Session", "", "Session Files (*.json)")
        if not path_text:
            return
        self.services["app_state"].session = self.services["session_manager"].load(Path(path_text))
        self._remember_recent_file(path_text)
        self._restore_from_session()
        self.status.show_message_text("Session loaded.")

    def _restore_from_session(self) -> None:
        session = self.services["app_state"].session
        self.update_history_views()
        self.notes_edit.setPlainText(self.services["app_state"].current_problem_notes)
        self.set_current_page(session.current_page or "home")
        last_result = session.last_result
        if last_result:
            self.summary_view.set_math_text(
                "\n".join(
                    [
                        last_result.get("title", "Last Result"),
                        "",
                        f"Input: {last_result.get('input_expression', '')}",
                        f"Result: {last_result.get('result_expression', '')}",
                        f"ROC: {last_result.get('roc', '')}",
                    ]
                )
            )
        else:
            self.summary_view.set_math_text("No recent problem is loaded.")

    def apply_settings(self, payload: dict) -> None:
        self.settings.theme = payload["theme"]
        self.settings.language = payload["language"]
        self.settings.restore_last_session = payload["restore_last_session"]
        self.settings.show_right_panel = payload["show_right_panel"]
        self.services["settings_manager"].save(self.settings)
        self.services["localization"].set_language(self.settings.language)
        self.services["theme_manager"].apply_theme(self.services["app"], self.settings.theme)
        self.right_panel.setVisible(self.settings.show_right_panel)
        self.status.show_message_text("Settings applied.")

    def open_settings_dialog(self) -> None:
        dialog = SettingsDialog(self.settings, self.services["theme_manager"].available_themes(), self)
        if dialog.exec():
            self.apply_settings(
                {
                    "theme": dialog.theme_combo.currentText(),
                    "language": dialog.language_combo.currentText(),
                    "restore_last_session": dialog.restore_box.isChecked(),
                    "show_right_panel": dialog.right_panel_box.isChecked(),
                }
            )

    def open_about_dialog(self) -> None:
        AboutDialog(self).exec()

    def _remember_recent_file(self, path_text: str) -> None:
        if path_text in self.settings.recent_files:
            self.settings.recent_files.remove(path_text)
        self.settings.recent_files.insert(0, path_text)
        self.settings.recent_files = self.settings.recent_files[:10]
        self.services["settings_manager"].save(self.settings)

    def _save_current_note(self) -> None:
        note = self.notes_edit.toPlainText()
        self.services["app_state"].current_problem_notes = note
        if self.current_payload is not None:
            self.current_payload["entry"].notes = note
        self.status.show_message_text("Note saved for the current problem.")

    def closeEvent(self, event: QCloseEvent) -> None:
        try:
            self.services["settings_manager"].save(self.settings)
            if self.settings.restore_last_session:
                self.services["session_manager"].save(self.services["app_state"].session)
        except Exception as exc:
            self.services["logger"].exception("Failed to save shutdown state: %s", friendly_error_message(exc))
        super().closeEvent(event)
