
import ast
import operator
import re
import math


# =========================================
# TOOL 1: SAFE CALCULATOR
# =========================================

_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_ALLOWED_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _safe_calculate(node):

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool):
            raise ValueError("Boolean values are not allowed.")

        if not isinstance(node.value, (int, float)):
            raise ValueError("Only numbers are allowed.")

        return node.value

    if isinstance(node, ast.BinOp):

        operation = _ALLOWED_OPERATORS.get(type(node.op))

        if operation is None:
            raise ValueError("Unsupported mathematical operation.")

        left = _safe_calculate(node.left)
        right = _safe_calculate(node.right)

        if isinstance(node.op, ast.Pow) and abs(right) > 10:
            raise ValueError("Exponent is too large.")

        result = operation(left, right)

        if not math.isfinite(result) or abs(result) > 1e100:
            raise ValueError("Invalid or excessively large result.")

        return result

    if isinstance(node, ast.UnaryOp):

        operation = _ALLOWED_UNARY_OPERATORS.get(type(node.op))

        if operation is None:
            raise ValueError("Unsupported unary operation.")

        return operation(_safe_calculate(node.operand))

    raise ValueError("Invalid mathematical expression.")


def calculator_tool(expression: str) -> dict:

    try:
        cleaned = expression.lower().strip()
        cleaned = cleaned.replace(",", "")

        # Handle percentage questions.
        percentage_match = re.fullmatch(
            r"(\d+(?:\.\d+)?)\s*%\s*of\s*(\d+(?:\.\d+)?)",
            cleaned
        )

        if percentage_match:

            percentage = float(percentage_match.group(1))
            number = float(percentage_match.group(2))

            result = percentage / 100 * number

        else:

            # Convert natural-language operators to symbols.
            replacements = [
                (r"\bmultiplied\s+by\b", "*"),
                (r"\btimes\b", "*"),
                (r"\bdivided\s+by\b", "/"),
                (r"\bplus\b", "+"),
                (r"\bminus\b", "-"),
            ]

            for pattern, symbol in replacements:
                cleaned = re.sub(pattern, symbol, cleaned)

            # Remove common instruction words.
            cleaned = re.sub(
                r"^(what\s+is|calculate|compute|solve)\s+",
                "",
                cleaned
            )

            cleaned = cleaned.rstrip(" ?.")

            # Permit only mathematical characters.
            cleaned = re.sub(r"\s+", "", cleaned)

            if not re.fullmatch(r"[0-9.+\-*/()%]+", cleaned):
                raise ValueError("Invalid characters in expression.")

            tree = ast.parse(cleaned, mode="eval")
            result = _safe_calculate(tree.body)

        if not isinstance(result, (int, float)):
            raise ValueError("Invalid calculation result.")

        if not math.isfinite(result):
            raise ValueError("Invalid calculation result.")

        if isinstance(result, float) and result.is_integer():
            result = int(result)

        return {
            "tool": "calculator",
            "success": True,
            "input": expression,
            "result": result
        }

    except (
        ValueError,
        SyntaxError,
        ZeroDivisionError,
        OverflowError
    ) as error:

        return {
            "tool": "calculator",
            "success": False,
            "input": expression,
            "error": str(error)
        }


# =========================================
# TOOL 2: KNOWLEDGE LOOKUP
# =========================================

KNOWLEDGE_BASE = {

    "python": (
        "Python is a high-level programming language used in "
        "AI, machine learning, automation and backend development."
    ),

    "fastapi": (
        "FastAPI is a Python web framework used to build APIs. "
        "It supports asynchronous programming and automatic API documentation."
    ),

    "llmops": (
        "LLMOps refers to the practices and tools used to deploy, "
        "monitor, evaluate and maintain Large Language Model applications."
    ),

    "large language model": (
        "A Large Language Model (LLM) is an AI model trained on large "
        "amounts of text to understand and generate human-like language."
    ),

    "llm": (
        "A Large Language Model (LLM) is an AI model trained on large "
        "amounts of text to understand and generate human-like language."
    ),

    "ai agent": (
        "An AI agent is a system that uses an AI model to understand "
        "a task, make decisions and use tools to complete the task."
    ),

    "api": (
        "An API is an interface that allows two software applications "
        "to communicate with each other."
    ),

    "machine learning": (
        "Machine learning is a branch of AI where systems learn patterns "
        "from data to make predictions or decisions."
    ),
}


def knowledge_lookup_tool(query: str) -> dict:

    normalized_query = query.lower().strip()

    # Check longer terms first.
    # This prevents "LLMOps" from matching "LLM".
    keywords = sorted(
        KNOWLEDGE_BASE.keys(),
        key=len,
        reverse=True
    )

    for keyword in keywords:

        pattern = r"(?<!\w)" + re.escape(keyword) + r"(?!\w)"

        if re.search(pattern, normalized_query):

            return {
                "tool": "knowledge_lookup",
                "success": True,
                "query": query,
                "matched_keyword": keyword,
                "result": KNOWLEDGE_BASE[keyword]
            }

    return {
        "tool": "knowledge_lookup",
        "success": False,
        "query": query,
        "error": "No matching information found in the knowledge base."
    }
