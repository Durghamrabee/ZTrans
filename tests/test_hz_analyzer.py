from app.config import AppConfig
from core.derivation_engine import DerivationEngine
from core.hz_analyzer import HzAnalyzer
from core.inverse_solver import InverseZSolver


def test_hz_analyzer_reports_poles_and_roc():
    inverse = InverseZSolver(DerivationEngine(AppConfig()))
    analyzer = HzAnalyzer(inverse_solver=inverse)
    result = analyzer.analyze("(z-0.5)/(z^2-1.2*z+0.32)", "|z| > 0.8")
    assert len(result.poles) == 2
    assert result.possible_roc == ["|z| > 0.8"]
    assert result.impulse_response != ""

