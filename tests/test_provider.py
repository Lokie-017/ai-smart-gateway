
import pytest

from app.providers.mock_provider import MockProvider
from app.providers.llm_provider import SmartLLM


@pytest.mark.asyncio
async def test_mock_provider():

    mock = MockProvider()

    result = await mock.generate("Explain Python")

    assert result["success"] is True
    assert result["provider"] == "MockProvider"


@pytest.mark.asyncio
async def test_smart_llm():

    primary = MockProvider("Groq")
    fallback = MockProvider("OpenRouter")

    gateway = SmartLLM(primary, fallback)

    result = await gateway.generate(
        "Explain artificial intelligence",
        preferred_provider="OpenRouter"
    )

    assert result["provider"] == "OpenRouter"
    assert result["success"] is True
