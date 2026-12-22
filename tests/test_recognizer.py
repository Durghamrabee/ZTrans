from core.parser import parse_expression
from core.recognizer import SignalRecognizer


def test_recognizer_matches_exponential_sine():
    recognizer = SignalRecognizer()
    result = recognizer.recognize(parse_expression("(1/3)^n * sin(pi*n/4) * u[n]"))
    assert result.matched is True
    assert result.family == "exp_sin_right"
    assert result.parameters["a"] == "1/3"
    assert result.parameters["b"] == "pi/4"


def test_recognizer_matches_left_sided_step():
    recognizer = SignalRecognizer()
    result = recognizer.recognize(parse_expression("-u[-n-1]"))
    assert result.family == "unit_step_left"

