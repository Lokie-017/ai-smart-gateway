
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch

from app.main import app

client = TestClient(app)


def test_home():

    response = client.get("/")

    assert response.status_code == 200


def test_chat():

    mock_result = {
        "response": "Python is a programming language.",
        "model": "test-model",
        "provider": "Groq",
        "input_tokens": 5,
        "output_tokens": 7,
        "latency": 0.5,
        "cost": 0.0,
        "success": True
    }

    with patch(
        "app.main.gateway.generate",
        new_callable=AsyncMock
    ) as mock_generate:

        mock_generate.return_value = mock_result

        response = client.post(
            "/v1/chat",
            json={"prompt": "Explain Python"}
        )

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True
    assert data["provider"] == "Groq"
    assert data["complexity"] == "simple"


def test_empty_prompt():

    response = client.post(
        "/v1/chat",
        json={}
    )

    assert response.status_code == 422
