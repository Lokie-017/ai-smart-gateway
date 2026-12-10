
from app.agent_tools import (
    calculator_tool,
    knowledge_lookup_tool
)


def test_calculator_percentage():
    result = calculator_tool("25% of 800")

    assert result["success"] is True
    assert result["result"] == 200


def test_calculator_addition():
    result = calculator_tool("100 + 200")

    assert result["success"] is True
    assert result["result"] == 300


def test_calculator_division_by_zero():
    result = calculator_tool("100 / 0")

    assert result["success"] is False


def test_calculator_rejects_unsafe_expression():
    result = calculator_tool("__import__('os').system('dir')")

    assert result["success"] is False


def test_knowledge_lookup_fastapi():
    result = knowledge_lookup_tool("What is FastAPI?")

    assert result["success"] is True
    assert "Python web framework" in result["result"]


def test_knowledge_lookup_unknown():
    result = knowledge_lookup_tool("What is quantum teleportation?")

    assert result["success"] is False
