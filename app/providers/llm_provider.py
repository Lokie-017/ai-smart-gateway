
import time
import asyncio
import httpx

from dotenv import load_dotenv

from app.circuit_breaker import (
    CircuitBreaker,
    CircuitState,
    CircuitOpenError
)

from app.health_monitor import HealthMonitor


load_dotenv()


class OpenAICompatibleProvider:

    def __init__(
        self,
        name,
        base_url,
        api_key,
        model,
        input_price=0,
        output_price=0
    ):

        self.name = name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

        self.input_price = float(input_price)
        self.output_price = float(output_price)

    async def generate(self, prompt):

        if not self.api_key or not self.model:
            raise ValueError(
                f"{self.name} is not configured"
            )

        url = f"{self.base_url}/chat/completions"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3
        }

        start = time.perf_counter()

        async with httpx.AsyncClient(
            timeout=30.0
        ) as client:

            response = await client.post(
                url,
                headers=headers,
                json=payload
            )

            response.raise_for_status()

            result = response.json()

        usage = result.get("usage", {})

        input_tokens = usage.get("prompt_tokens", 0)
        output_tokens = usage.get("completion_tokens", 0)

        cost = (
            input_tokens * self.input_price
            + output_tokens * self.output_price
        ) / 1_000_000

        return {
            "response": result["choices"][0]["message"]["content"],
            "model": self.model,
            "provider": self.name,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "latency": round(
                time.perf_counter() - start, 3
            ),
            "cost": cost,
            "success": True
        }


class SmartLLM:

    def __init__(
        self,
        primary,
        fallback=None,
        health_monitor=None
    ):

        self.primary = primary
        self.fallback = fallback

        # Use the shared health monitor from main.py.
        # Create one automatically for standalone tests.
        self.health_monitor = (
            health_monitor or HealthMonitor()
        )

    async def generate(
        self,
        prompt,
        preferred_provider=None
    ):

        providers = [
            self.primary,
            self.fallback
        ]

        providers = [
            provider for provider in providers
            if provider is not None
        ]

        # Prioritize router-selected provider.
        if preferred_provider:

            providers.sort(
                key=lambda provider: (
                    provider.name.lower()
                    != preferred_provider.lower()
                )
            )

        errors = []

        start = time.perf_counter()

        for provider in providers:

            # Get independent circuit breaker.
            breaker = self.health_monitor.get_breaker(
                provider.name
            )

            for attempt in range(2):

                try:

                    print(
                        f"Using {provider.name}, "
                        f"attempt {attempt + 1}"
                    )

                    # Execute provider through circuit breaker.
                    result = await breaker.call(
                        provider.generate,
                        prompt
                    )

                    # Total gateway latency.
                    result["latency"] = round(
                        time.perf_counter() - start,
                        3
                    )

                    return result

                except CircuitOpenError as error:

                    errors.append(
                        f"{provider.name}: {str(error)}"
                    )

                    print(
                        f"Circuit OPEN: {provider.name}. "
                        "Skipping provider."
                    )

                    # Do not retry an open circuit.
                    break

                except Exception as error:

                    errors.append(
                        f"{provider.name}: {str(error)}"
                    )

                    print(
                        f"Provider failure: {provider.name}"
                    )

                    # If failure threshold is reached,
                    # immediately move to fallback.
                    if breaker.state == CircuitState.OPEN:

                        print(
                            f"{provider.name} circuit opened."
                        )

                        break

                    # Existing retry behavior.
                    if attempt == 0:

                        await asyncio.sleep(1)

        raise RuntimeError(
            "All AI providers failed: "
            + " | ".join(errors)
        )
