
from app.circuit_breaker import CircuitBreaker


class HealthMonitor:

    def __init__(self):

        self.providers = {}

        # Register actual production providers.
        self.register_provider("Groq")
        self.register_provider("OpenRouter")

    def register_provider(
        self,
        provider_name,
        failure_threshold=3,
        recovery_timeout=30
    ):

        if provider_name not in self.providers:

            self.providers[provider_name] = CircuitBreaker(
                name=provider_name,
                failure_threshold=failure_threshold,
                recovery_timeout=recovery_timeout
            )

        return self.providers[provider_name]

    def get_breaker(self, provider_name):

        # Automatically register test or new providers.
        return self.register_provider(provider_name)

    def get_all_status(self):

        return {
            name: breaker.get_status()
            for name, breaker in self.providers.items()
        }

    def get_provider_status(self, provider_name):

        return self.get_breaker(provider_name).get_status()
