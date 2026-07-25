"""
Calculator tool — safe mathematical expression evaluator.

WHY THIS FILE EXISTS:
    Enables agents to perform mathematical calculations without
    using Python's dangerous eval() function. Uses a safe AST-based
    parser that only allows mathematical operations.

RESPONSIBILITIES:
    - Accept a mathematical expression as a string
    - Safely evaluate the expression (no code injection)
    - Return the numeric result
    - Support basic operations: +, -, *, /, **, %, sqrt, abs

COMMUNICATES WITH:
    - BaseTool (inherits interface)
    - Researcher agent (invoked by)

DESIGN DECISIONS:
    - AST-based evaluation: parse the expression into an AST and walk it
    - Whitelist of allowed operations (no imports, no function calls)
    - No eval() — prevents arbitrary code execution
    - Supports: integers, floats, +, -, *, /, //, %, **, unary -, parentheses
    - Built-in math functions: sqrt, abs, round, min, max
"""

from __future__ import annotations

import ast
import math
import operator
from typing import Any, ClassVar

from pydantic import BaseModel, Field

from app.core.logging import get_logger
from app.tools.base import BaseTool

logger = get_logger(__name__)


class CalculatorInput(BaseModel):
    """Validated input for the Calculator tool."""

    expression: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Mathematical expression to evaluate",
        examples=["2 + 3 * 4", "(10 - 3) ** 2", "sqrt(144) + abs(-5)"],
    )


# Allowed binary operators
BINARY_OPS: dict[type, Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

# Allowed unary operators
UNARY_OPS: dict[type, Any] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

# Allowed built-in math functions
SAFE_FUNCTIONS: dict[str, Any] = {
    "sqrt": math.sqrt,
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "ceil": math.ceil,
    "floor": math.floor,
    "log": math.log,
    "log10": math.log10,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "pi": math.pi,
    "e": math.e,
}


def safe_eval(expression: str) -> float | int:
    """
    Safely evaluate a mathematical expression using AST parsing.

    This function parses the expression into an AST and evaluates
    it by walking the tree. Only mathematical operations are allowed.

    Args:
        expression: Mathematical expression string.

    Returns:
        The numeric result.

    Raises:
        ValueError: If the expression contains disallowed operations.
    """
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as e:
        raise ValueError(f"Invalid expression syntax: {e}") from e

    return _eval_node(tree.body)


def _eval_node(node: ast.expr) -> float | int:
    """Recursively evaluate an AST node."""
    # Numbers
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value

    # Binary operations (e.g., 2 + 3)
    if isinstance(node, ast.BinOp):
        op_type = type(node.op)
        if op_type not in BINARY_OPS:
            raise ValueError(f"Unsupported operator: {op_type.__name__}")
        left = _eval_node(node.left)
        right = _eval_node(node.right)

        # Prevent division by zero
        if op_type in (ast.Div, ast.FloorDiv, ast.Mod) and right == 0:
            raise ValueError("Division by zero")

        # Prevent extremely large exponents
        if op_type == ast.Pow and isinstance(right, (int, float)) and abs(right) > 1000:
            raise ValueError("Exponent too large (max 1000)")

        return BINARY_OPS[op_type](left, right)

    # Unary operations (e.g., -5)
    if isinstance(node, ast.UnaryOp):
        op_type = type(node.op)
        if op_type not in UNARY_OPS:
            raise ValueError(f"Unsupported unary operator: {op_type.__name__}")
        operand = _eval_node(node.operand)
        return UNARY_OPS[op_type](operand)

    # Function calls (e.g., sqrt(4))
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ValueError("Only named function calls are allowed")
        func_name = node.func.id
        if func_name not in SAFE_FUNCTIONS:
            raise ValueError(f"Function '{func_name}' is not allowed")
        func = SAFE_FUNCTIONS[func_name]
        if callable(func):
            args = [_eval_node(arg) for arg in node.args]
            return func(*args)
        raise ValueError(f"'{func_name}' is not callable")

    # Variable names (for constants like pi, e)
    if isinstance(node, ast.Name):
        if node.id in SAFE_FUNCTIONS:
            value = SAFE_FUNCTIONS[node.id]
            if isinstance(value, (int, float)):
                return value
        raise ValueError(f"Unknown variable: {node.id}")

    raise ValueError(f"Unsupported expression type: {type(node).__name__}")


class CalculatorTool(BaseTool):
    """Safe mathematical expression evaluator — no eval(), AST-based parsing."""

    name: ClassVar[str] = "calculator"
    description: ClassVar[str] = (
        "Evaluate mathematical expressions safely. "
        "Supports: +, -, *, /, **, %, sqrt, abs, round, min, max, "
        "ceil, floor, log, sin, cos, tan, pi, e."
    )
    input_schema: ClassVar[type[BaseModel]] = CalculatorInput
    timeout_seconds: ClassVar[int] = 5

    async def _execute(self, validated_input: BaseModel) -> dict[str, Any]:
        """Evaluate the mathematical expression."""
        expression = validated_input.expression  # type: ignore[attr-defined]

        try:
            result = safe_eval(expression)
            return {
                "expression": expression,
                "result": result,
                "type": type(result).__name__,
            }
        except ValueError as e:
            return {
                "expression": expression,
                "error": str(e),
                "result": None,
            }
        except Exception as e:
            return {
                "expression": expression,
                "error": f"Calculation failed: {str(e)}",
                "result": None,
            }
