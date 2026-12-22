"""Exercise the same Qt submission and result paths as the desktop app."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.config import AppConfig
from core.derivation_engine import DerivationEngine
from core.difference_equation_solver import DifferenceEquationSolver
from core.examples_manager import ExamplesManager
from core.forward_solver import ForwardZSolver
from core.inverse_solver import InverseZSolver
from core.parser import parse_expression
from core.roc_engine import RocEngine
from core.transform_pairs_loader import TransformPairsLoader
from ui.pages.difference_eq_page import DifferenceEquationPage
from ui.pages.inverse_page import InversePage
from ui.pages.solve_page import SolvePage


def test_property_examples_and_recurrence():
    app = QApplication.instance() or QApplication([])
    config = AppConfig()
    derivation = DerivationEngine(config)
    forward = ForwardZSolver(TransformPairsLoader(config), derivation)
    inverse = InverseZSolver(derivation)
    services = dict(forward_solver=forward, inverse_solver=inverse, localization={},
                    parser=parse_expression, roc_engine=RocEngine(),
                    difference_solver=DifferenceEquationSolver(forward, inverse, derivation))
    pages = {"forward": SolvePage(services), "inverse": InversePage(services)}
    equation = DifferenceEquationPage(services)
    results = []
    for page in [*pages.values(), equation]:
        page.result_ready.connect(results.append)
    examples = {e.title: e for e in ExamplesManager(config).load_examples()}
    for title in ["Linearity and delay", "Delay a sequence", "Time reversal", "Convolution of steps",
                  "Polynomial weighting", "Final value check", "Fourth-order pole"]:
        example = examples[title]
        page = pages[example.input_type]
        page.style_combo.setCurrentIndex(1)
        results.clear()
        page.load_example(example)
        app.processEvents()
        assert len(results) == 1, page.banner.text()
        assert results[0]["result"].verification["status"] == "passed", title
    results.clear()
    equation.input_edit.setText("shift(delta[n], 2)")
    equation.solve()
    app.processEvents()
    assert len(results) == 1, equation.banner.text()
    assert results[0]["result"].verification["status"] == "passed"
    for page in [*pages.values(), equation]:
        page.close()
