
import os
import asyncio
import httpx
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = "https://openrouter.ai/api/v1"

MODELS = [
    "qwen/qwen3.8-27b",
    "google/gemini-3.7-flash"
]


async def test_model(model):
    print(f"\nTesting: {model}")

    if not API_KEY:
        print("ERROR: OPENROUTER_API_KEY not found in .env")
        return

    url = f"{BASE_URL}/chat/completions"

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": "Reply with exactly: MODEL_OK"
            }
        ],
        "temperature": 0,
        "max_tokens": 100
    }

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                url,
                headers=headers,
                json=payload
            )

            response.raise_for_status()
            data = response.json()

        answer = data["choices"][0]["message"].get("content")

        print("STATUS: SUCCESS")
        print("MODEL:", data.get("model"))
        print("RESPONSE:", answer)
        print("USAGE:", data.get("usage"))

        if not answer:
            print("WARNING: Model returned empty response.")

    except Exception as error:
        print("STATUS: FAILED")
        print("ERROR:", str(error))


async def main():
    for model in MODELS:
        await test_model(model)


if __name__ == "__main__":
    asyncio.run(main())
