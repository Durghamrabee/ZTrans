from core.verifier import VerificationEngine


def test_verifier_matches_equivalent_forms():
    engine = VerificationEngine()
    result = engine.compare_expressions("z/(z-1/2)", "2*z/(2*z-1)")
    assert result.symbolic_ok is True
    assert result.numeric_ok is True
    assert result.summary == "Expressions are equivalent."
