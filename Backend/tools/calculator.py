import ast
import operator

from langchain_core.tools import tool


OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos
}


def calculate(node):

    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value

    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:

        left = calculate(node.left)
        right = calculate(node.right)

        if isinstance(node.op, ast.Pow) and abs(right) > 10:
            raise ValueError("Exponent is too large.")

        result = OPERATORS[type(node.op)](left, right)

        if abs(result) > 10**15:
            raise ValueError("Result is too large.")

        return result

    if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](calculate(node.operand))

    raise ValueError("Unsupported expression.")


@tool
def calculator(expression: str) -> str:
    """Calculate basic mathematical expressions."""

    try:

        if len(expression) > 100:
            return "Expression is too long."

        tree = ast.parse(expression, mode="eval")

        result = calculate(tree.body)

        return str(result)

    except Exception as error:
        return f"Calculation error: {error}"