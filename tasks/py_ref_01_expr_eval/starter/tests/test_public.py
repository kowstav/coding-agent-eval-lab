import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from expr_eval import evaluate_expr


def test_arithmetic() -> None:
    assert evaluate_expr("2 + 3 * 4") == 14.0
    assert evaluate_expr("(x + 1) * 2", {"x": 3.0}) == 8.0
