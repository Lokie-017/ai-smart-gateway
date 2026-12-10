
import asyncio
import pytest

from app.circuit_breaker import (
    CircuitBreaker,
    CircuitState,
    CircuitOpenError
)


async def successful_provider():

    return "AI response successful"


async def failing_provider():

    raise RuntimeError("Provider unavailable")


def test_circuit_initial_state():

    breaker = CircuitBreaker("Groq")

    assert breaker.state == CircuitState.CLOSED


def test_circuit_opens_after_failures():

    async def run_test():

        breaker = CircuitBreaker(
            "Groq",
            failure_threshold=3
        )

        for _ in range(3):

            with pytest.raises(RuntimeError):

                await breaker.call(failing_provider)

        assert breaker.state == CircuitState.OPEN

    asyncio.run(run_test())


def test_open_circuit_rejects_requests():

    async def run_test():

        breaker = CircuitBreaker(
            "Groq",
            failure_threshold=1
        )

        with pytest.raises(RuntimeError):

            await breaker.call(failing_provider)

        with pytest.raises(CircuitOpenError):

            await breaker.call(successful_provider)

        assert breaker.state == CircuitState.OPEN

    asyncio.run(run_test())


def test_success_resets_failure_count():

    async def run_test():

        breaker = CircuitBreaker("Groq")

        with pytest.raises(RuntimeError):

            await breaker.call(failing_provider)

        await breaker.call(successful_provider)

        assert breaker.failure_count == 0
        assert breaker.state == CircuitState.CLOSED

    asyncio.run(run_test())


def test_half_open_recovers():

    async def run_test():

        breaker = CircuitBreaker(
            "Groq",
            failure_threshold=1,
            recovery_timeout=0
        )

        with pytest.raises(RuntimeError):

            await breaker.call(failing_provider)

        assert breaker.state == CircuitState.OPEN

        await breaker.call(successful_provider)

        assert breaker.state == CircuitState.CLOSED

    asyncio.run(run_test())
