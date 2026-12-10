
import asyncio
import time


class MockProvider:

    def __init__(self, name="MockProvider"):
        self.name = name

    async def generate(self, prompt: str):

        start_time = time.perf_counter()

        # Simulate AI model processing
        await asyncio.sleep(0.5)

        response = f"AI response for: {prompt}"

        latency = round(
            time.perf_counter() - start_time, 3
        )

        input_tokens = len(prompt.split())
        output_tokens = len(response.split())

        return {
            "response": response,
            "model": "mock-model",
            "provider": self.name,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "latency": latency,
            "cost": 0.0,
            "success": True
        }
