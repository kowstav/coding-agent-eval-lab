import pathlib, sys, pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from expr_eval import ExprSyntaxError, evaluate_expr


def test_precedence_and_power() -> None:
    assert evaluate_expr("2 ^ 3 ^ 2") == 512.0  # right associative: 2^(3^2)
    assert evaluate_expr("-2 ^ 2") == -4.0
    assert evaluate_expr("(-2) ^ 2") == 4.0
    assert evaluate_expr("10 - 3 - 2") == 5.0
    assert evaluate_expr("--x + 1", {"x": 4.0}) == 5.0


def test_errors() -> None:
    with pytest.raises(ExprSyntaxError):
        evaluate_expr("")
    with pytest.raises(ExprSyntaxError):
        evaluate_expr("2 + * 3")
    with pytest.raises(ExprSyntaxError):
        evaluate_expr("(1 + 2")
    with pytest.raises(ExprSyntaxError):
        evaluate_expr("1 + 2 )")
    with pytest.raises(ExprSyntaxError):
        evaluate_expr("1 + 2 3")
    with pytest.raises(ExprSyntaxError):
        evaluate_expr("y + 1", {"x": 2.0})
    with pytest.raises(ZeroDivisionError):
        evaluate_expr("10 / (3 - 3)")
