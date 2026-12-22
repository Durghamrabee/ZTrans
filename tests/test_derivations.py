import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from matplotlib.mathtext import MathTextParser
from PySide6.QtWidgets import QApplication
from sympy import simplify

from app.config import AppConfig
from core.derivation_engine import DerivationEngine
from core.difference_equation_solver import DifferenceEquationSolver
from core.examples_manager import ExamplesManager
from core.forward_solver import ForwardZSolver
from core.hz_analyzer import HzAnalyzer
from core.inverse_solver import InverseZSolver
from core.parser import parse_expression
from core.transform_pairs_loader import TransformPairsLoader
from export.latex_exporter import export_result_to_latex
from export.markdown_exporter import export_result_to_markdown
from export.pdf_exporter import export_report_to_pdf
from ui.pages.learn_page import LearnPage


@pytest.fixture(scope="module")
def solvers():
    config = AppConfig()
    engine = DerivationEngine(config)
    forward = ForwardZSolver(TransformPairsLoader(config), engine)
    inverse = InverseZSolver(engine)
    return (forward, inverse, DifferenceEquationSolver(forward, inverse, engine),
            HzAnalyzer(inverse_solver=inverse))


@pytest.mark.parametrize("mode", ["forward", "inverse", "recurrence", "transfer"])
def test_style_changes_explanation_only(solvers, mode):
    f, inv, rec, hz = solvers

    def run(style):
        if mode == "forward":
            return f.solve("n^2*(1/3)^n*u[n]", style)
        if mode == "inverse":
            return inv.solve("z/(z-1/2)^3", "|z| > 0.5", style)
        if mode == "recurrence":
            return rec.solve("y[n]-0.5*y[n-1]=x[n]", "delta[n]", {"y[-1]": "2"}, style)
        return hz.analyze("z/(z-1/2)", "|z| < 0.5", style)

    short, exam, book = map(run, ["result_only", "exam_steps", "book_derivation"])
    assert short.steps == short.worked_steps == []
    assert 0 < len(exam.steps) < len(book.steps)
    assert book.steps == [step.text() for step in book.worked_steps]
    def answer(result):
        return {k: v for k, v in result.to_dict().items() if k not in {"steps", "worked_steps"}}
    assert answer(short) == answer(exam) == answer(book)


@pytest.mark.parametrize("base", ["1/2", "2/3", "-1/4"])
def test_substitution_uses_actual_ratio(solvers, base):
    result = solvers[0].solve(f"({base})^n*u[n]", "book_derivation")
    ratio = next(step.equation[4:] for step in result.worked_steps if step.equation.startswith("r = "))
    assert simplify(parse_expression(ratio) - parse_expression(f"({base})/z")) == 0
    assert any("sum" in step.latex for step in result.worked_steps)
    assert any("limit at infinity" in step for step in result.steps)


def test_differentiation_rounds_and_no_stale_steps(solvers):
    result = solvers[0].solve("n^3*u[n]", "book_derivation")
    assert sum("Differentiate the previous" in step for step in result.steps) == 3
    assert any("step 3 of 3" in step for step in result.steps)
    assert not any("Differentiate" in step for step in solvers[0].solve("u[n]").steps)


@pytest.mark.parametrize("source", ["conv(u[n],u[n])", "conv((1/2)^n*u[n],(1/3)^n*u[n])"])
def test_second_convolution_method(solvers, source):
    result = solvers[0].solve(source, "book_derivation")
    assert any("Second method" in step for step in result.steps)
    answers = [parse_expression(step.equation[7:]) for step in result.worked_steps
               if step.equation.startswith("y[n] = ") and "Sum(" not in step.equation]
    assert len(answers) == 2
    assert simplify(answers[0]-answers[1]) == 0


def test_inverse_shows_mixed_sides_and_coefficient(solvers):
    result = solvers[1].solve("3*z/(z-1/2)-2*z/(z-2)", "0.5 < |z| < 2", "book_derivation")
    assert any("left-sided pair for the pole at 2" in s for s in result.steps)
    assert any("right-sided pair for the pole at 1/2" in s for s in result.steps)
    assert any(s.endswith("= -2") for s in result.steps)
    assert any(s.endswith("= 3") for s in result.steps)


def test_recurrence_substitutes_history_and_checks_first_sample(solvers):
    result = solvers[2].solve("y[n]-0.5*y[n-1]=x[n]", "delta[n]", {"y[-1]": "4"}, "book_derivation")
    assert any("y[-1] = 4" in s and "Y(z)/z + 4" in s for s in result.steps)
    assert any("Y(z) = " + result.y_of_z in s for s in result.steps)
    assert result.steps[-1].endswith("y[0] = 3")


@pytest.mark.parametrize("example", ExamplesManager(AppConfig()).load_examples(), ids=lambda ex: ex.title)
def test_examples_have_renderable_worked_steps(solvers, example):
    f, inv, rec, hz = solvers
    text, style = example.input_expression, "book_derivation"
    if example.input_type == "forward":
        result = f.solve(text, style)
    elif example.input_type == "inverse":
        result = inv.solve(text, example.roc, style)
    elif example.input_type == "hz_analysis":
        result = hz.analyze(text, example.roc, style)
    else:
        result = rec.solve(text, "u[n]", {"y[-1]": "0"}, style)
    parser = MathTextParser("path")
    assert result.worked_steps
    for step in result.worked_steps:
        if step.equation:
            assert step.latex
            parser.parse("$" + step.latex + "$")


def test_exported_formulas_and_text_fallback(solvers, tmp_path):
    result = solvers[1].solve("z/(z-1/2)", "|z| < 0.5", "book_derivation")
    args = ["Inverse & ROC", result.input_expression, result.result_expression, result.roc, result.worked_steps]
    tex = export_result_to_latex(*args)
    md = export_result_to_markdown(*args, [])
    assert r"Inverse \& ROC" in tex
    assert all(s.latex in tex and s.latex in md for s in result.worked_steps if s.latex)
    assert r"\begin{enumerate}" not in export_result_to_latex(*args[:-1], [])
    assert "## Steps" not in export_result_to_markdown(*args[:-1], [], [])
    path = tmp_path / "solution.pdf"
    export_report_to_pdf(path, args[0], args[1], "Inverse", *args[2:], result.notes)
    assert path.read_bytes().startswith(b"%PDF")
    assert b"/Image" in path.read_bytes()


def test_learn_mode_switches_between_results_and_steps(solvers):
    app = QApplication.instance() or QApplication([])
    page = LearnPage(dict(forward_solver=solvers[0], localization={}))
    page.formula_input.set_text("(1/2)^n*u[n]")
    assert page.style_combo.currentData() == "book_derivation"
    tabs = page.results.tab_widget
    steps = page.results.steps_widget
    for mode in ["book_derivation", "result_only", "exam_steps"]:
        page.style_combo.setCurrentIndex(page.style_combo.findData(mode))
        page.solve()
        app.processEvents()
        assert page.last_result is not None, page.banner.text()
        assert tabs.isTabVisible(tabs.indexOf(steps)) == (mode != "result_only")
        assert bool(steps._formula_labels) == (mode != "result_only")
        assert tabs.currentWidget() == (page.results.text_widgets["Final Answer"] if mode == "result_only" else steps)
    page.close()
