from __future__ import annotations

from PySide6.QtWidgets import QApplication, QStackedWidget

from app.app_state import AppState
from app.config import AppConfig
from app.constants import APP_NAME, APP_ORGANIZATION
from app.localization import LocalizationManager
from app.settings_manager import SettingsManager
from app.theme_manager import ThemeManager
from core.derivation_engine import DerivationEngine
from core.difference_equation_solver import DifferenceEquationSolver
from core.examples_manager import ExamplesManager
from core.forward_solver import ForwardZSolver
from core.hz_analyzer import HzAnalyzer
from core.inverse_solver import InverseZSolver
from core.parser import parse_expression
from core.recognizer import SignalRecognizer
from core.roc_engine import RocEngine
from core.sequence_generator import SequenceGenerator
from core.session_manager import SessionManager
from core.transform_pairs_loader import TransformPairsLoader
from core.verifier import VerificationEngine
from ui.main_window import MainWindow
from utils.logging_utils import configure_logging


def run() -> int:
    app = QApplication.instance() or QApplication([])
    QApplication.setApplicationName(APP_NAME)
    QApplication.setOrganizationName(APP_ORGANIZATION)

    config = AppConfig()
    logger = configure_logging(config)
    settings_manager = SettingsManager(config)
    settings = settings_manager.load()
    localization = LocalizationManager(config, settings.language)
    theme_manager = ThemeManager(config)
    theme_manager.apply_theme(app, settings.theme)

    app_state = AppState()
    session_manager = SessionManager(config)
    if settings.restore_last_session:
        app_state.session = session_manager.load()

    pairs_loader = TransformPairsLoader(config)
    derivation_engine = DerivationEngine(config)
    recognizer = SignalRecognizer()
    roc_engine = RocEngine()
    sequence_generator = SequenceGenerator()
    forward_solver = ForwardZSolver(pairs_loader, derivation_engine, recognizer=recognizer, roc_engine=roc_engine, sequence_generator=sequence_generator)
    inverse_solver = InverseZSolver(derivation_engine, roc_engine=roc_engine, sequence_generator=sequence_generator)
    difference_solver = DifferenceEquationSolver(forward_solver, inverse_solver, derivation_engine, sequence_generator=sequence_generator)
    hz_analyzer = HzAnalyzer(roc_engine=roc_engine, inverse_solver=inverse_solver)
    examples_manager = ExamplesManager(config)
    verifier = VerificationEngine(roc_engine)

    services = {
        "app": app,
        "qt": type("QtBundle", (), {"QStackedWidget": QStackedWidget}),
        "config": config,
        "logger": logger,
        "settings_manager": settings_manager,
        "theme_manager": theme_manager,
        "localization": localization,
        "app_state": app_state,
        "session_manager": session_manager,
        "pairs_loader": pairs_loader,
        "examples_manager": examples_manager,
        "forward_solver": forward_solver,
        "inverse_solver": inverse_solver,
        "difference_solver": difference_solver,
        "hz_analyzer": hz_analyzer,
        "verifier": verifier,
        "roc_engine": roc_engine,
        "parser": parse_expression,
    }

    window = MainWindow(services, settings)
    window.show()
    return app.exec()
