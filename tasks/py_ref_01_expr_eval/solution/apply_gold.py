import pathlib, sys
GOLD = '''from __future__ import annotations
import re
from typing import Dict, List, Optional, Tuple


class ExprSyntaxError(ValueError):
    pass


_TOKEN_RE = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|([A-Za-z_][A-Za-z0-9_]*)|([\+\-\*/\^\(\)]))")


def _tokenize(src: str) -> List[Tuple[str, str]]:
    pos = 0
    tokens: List[Tuple[str, str]] = []
    n = len(src)
    while pos < n:
        if src[pos].isspace():
            pos += 1
            continue
        m = _TOKEN_RE.match(src, pos)
        if not m or m.start() != pos:
            raise ExprSyntaxError(f"Unexpected character at index {pos}: {src[pos:]!r}")
        num, ident, op = m.groups()
        if num is not None:
            tokens.append(("NUM", num))
        elif ident is not None:
            tokens.append(("ID", ident))
        else:
            tokens.append(("OP", op))
        pos = m.end()
    if not tokens:
        raise ExprSyntaxError("Empty expression")
    return tokens


class _Parser:
    def __init__(self, tokens: List[Tuple[str, str]], env: Dict[str, float]) -> None:
        self.tokens = tokens
        self.env = env
        self.i = 0

    def peek(self) -> Optional[Tuple[str, str]]:
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def consume(self) -> Tuple[str, str]:
        tok = self.tokens[self.i]
        self.i += 1
        return tok

    def parse_expr(self) -> float:
        val = self.parse_term()
        while (t := self.peek()) is not None and t[0] == "OP" and t[1] in ("+", "-"):
            op = self.consume()[1]
            rhs = self.parse_term()
            val = val + rhs if op == "+" else val - rhs
        return val

    def parse_term(self) -> float:
        val = self.parse_unary()
        while (t := self.peek()) is not None and t[0] == "OP" and t[1] in ("*", "/"):
            op = self.consume()[1]
            rhs = self.parse_unary()
            if op == "*":
                val = val * rhs
            else:
                if rhs == 0.0:
                    raise ZeroDivisionError("division by zero")
                val = val / rhs
        return val

    def parse_unary(self) -> float:
        t = self.peek()
        if t is not None and t[0] == "OP" and t[1] in ("+", "-"):
            op = self.consume()[1]
            inner = self.parse_unary()
            return -inner if op == "-" else inner
        return self.parse_power()

    def parse_power(self) -> float:
        base = self.parse_primary()
        t = self.peek()
        if t is not None and t[0] == "OP" and t[1] == "^":
            self.consume()
            exp = self.parse_unary()
            return base ** exp
        return base

    def parse_primary(self) -> float:
        t = self.peek()
        if t is None:
            raise ExprSyntaxError("Unexpected end of expression")
        kind, lex = self.consume()
        if kind == "NUM":
            return float(lex)
        if kind == "ID":
            if lex not in self.env:
                raise ExprSyntaxError(f"Unknown variable: {lex}")
            return float(self.env[lex])
        if kind == "OP" and lex == "(":
            val = self.parse_expr()
            nxt = self.peek()
            if nxt != ("OP", ")"):
                raise ExprSyntaxError("Missing closing parenthesis")
            self.consume()
            return val
        raise ExprSyntaxError(f"Unexpected token: {lex}")


def evaluate_expr(expr: str, env: Optional[Dict[str, float]] = None) -> float:
    tokens = _tokenize(expr)
    parser = _Parser(tokens, env or {})
    val = parser.parse_expr()
    if parser.peek() is not None:
        raise ExprSyntaxError(f"Trailing token: {parser.peek()}")
    return float(val)
'''
pathlib.Path(sys.argv[1], "expr_eval.py").write_text(GOLD, encoding="utf-8")
