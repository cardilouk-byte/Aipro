"""Outils de calcul exact (Partie 3.4 : moteur mathématique).

Évaluateur arithmétique sûr basé sur l'AST Python : aucune utilisation de
`eval`, aucune injection possible. Nombres décimaux exacts + fonctions
scientifiques usuelles.
"""

from __future__ import annotations

import ast
import math
import operator
from decimal import Decimal, InvalidOperation

_ALLOWED_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_ALLOWED_UNARYOPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}

_CONSTANTS: dict[str, float] = {"pi": math.pi, "e": math.e, "tau": math.tau}
_FUNCTIONS = {
    "sqrt": math.sqrt,
    "abs": abs,
    "round": round,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "log": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "exp": math.exp,
    "floor": math.floor,
    "ceil": math.ceil,
    "fact": math.factorial,
}


def _round(value: float, ndigits: float = 0) -> float:
    return round(value, int(ndigits))


_FUNCTIONS["round"] = _round


class CalculationError(Exception):
    pass


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        raise CalculationError(f"Constante non numérique : {node.value!r}")
    if isinstance(node, ast.Name):
        if node.id in _CONSTANTS:
            return _CONSTANTS[node.id]
        raise CalculationError(f"Identifiant inconnu : {node.id}")
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINOPS:
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise CalculationError("Exposant trop grand.")
        try:
            return _ALLOWED_BINOPS[type(node.op)](left, right)
        except ZeroDivisionError as exc:
            raise CalculationError("Division par zéro.") from exc
        except (OverflowError, ValueError) as exc:
            raise CalculationError(f"Calcul hors domaine : {exc}") from exc
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARYOPS:
        return _ALLOWED_UNARYOPS[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCTIONS:
            raise CalculationError("Fonction non autorisée.")
        if node.keywords:
            raise CalculationError("Arguments nommés non autorisés.")
        args = [_eval_node(arg) for arg in node.args]
        try:
            return float(_FUNCTIONS[node.func.id](*args))
        except (ValueError, OverflowError, TypeError) as exc:
            raise CalculationError(f"Arguments invalides : {exc}") from exc
    raise CalculationError(f"Expression non autorisée : {type(node).__name__}")


def calculate(expression: str) -> dict:
    """Évalue une expression arithmétique et renvoie résultat + formule."""
    if len(expression) > 500:
        raise CalculationError("Expression trop longue.")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise CalculationError(f"Syntaxe invalide : {exc.msg}") from exc
    result = _eval_node(tree)
    formatted = f"{result:.10g}"
    exact: str | None = None
    try:
        exact = str(Decimal(expression).quantize(Decimal("0.0001"))) if _is_pure_arithmetic(expression) else None
    except (InvalidOperation, ArithmeticError):
        exact = None
    return {"expression": expression, "result": result, "result_str": formatted, "exact_decimal": exact}


def _is_pure_arithmetic(expression: str) -> bool:
    return all(char.isdigit() or char in "+-*/(). " for char in expression)
