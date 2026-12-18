from typing import Dict, Optional


class ExprSyntaxError(ValueError):
    pass


def evaluate_expr(expr: str, env: Optional[Dict[str, float]] = None) -> float:
    return float(eval(expr, {"__builtins__": {}}, env or {}))
