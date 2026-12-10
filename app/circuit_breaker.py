
import asyncio
import time

from enum import Enum


class CircuitState(str, Enum):

    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"


class CircuitOpenError(Exception):

    def __init__(self, message="Circuit breaker is OPEN"):
        super().__init__(message)


class CircuitBreaker:

    def __init__(
        self,
        name,
        failure_threshold=3,
        recovery_timeout=30
    ):

        self.name = name

        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout

        self.state = CircuitState.CLOSED

        self.failure_count = 0
        self.success_count = 0

        self.last_failure_time = None
        self.last_state_change = time.time()

        self.probe_in_progress = False

        self.lock = asyncio.Lock()

    async def call(self, function, *args, **kwargs):

        # STEP 1: Check circuit state
        async with self.lock:

            if self.state == CircuitState.OPEN:

                elapsed = (
                    time.monotonic() - self.last_failure_time
                )

                if elapsed < self.recovery_timeout:

                    raise CircuitOpenError(
                        f"{self.name} circuit is OPEN"
                    )

                self.state = CircuitState.HALF_OPEN

                self.last_state_change = time.time()

            # STEP 2: Allow only one recovery probe
            if self.state == CircuitState.HALF_OPEN:

                if self.probe_in_progress:

                    raise CircuitOpenError(
                        f"{self.name} recovery probe already running"
                    )

                self.probe_in_progress = True

        # STEP 3: Execute provider request
        try:

            result = await function(*args, **kwargs)

            await self._record_success()

            return result

        except Exception:

            await self._record_failure()

            raise

    async def _record_success(self):

        async with self.lock:

            self.success_count += 1

            self.failure_count = 0

            if self.state == CircuitState.HALF_OPEN:

                self.state = CircuitState.CLOSED

                self.last_state_change = time.time()

            self.probe_in_progress = False

    async def _record_failure(self):

        async with self.lock:

            self.failure_count += 1

            self.last_failure_time = time.monotonic()

            if self.state == CircuitState.HALF_OPEN:

                self.state = CircuitState.OPEN

                self.last_state_change = time.time()

            elif self.failure_count >= self.failure_threshold:

                self.state = CircuitState.OPEN

                self.last_state_change = time.time()

            self.probe_in_progress = False

    def get_status(self):

        return {
            "provider": self.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "failure_threshold": self.failure_threshold,
            "recovery_timeout": self.recovery_timeout,
            "probe_in_progress": self.probe_in_progress,
            "last_state_change": self.last_state_change
        }
