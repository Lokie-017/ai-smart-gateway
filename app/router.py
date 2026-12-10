
import re


class IntelligentRouter:

    COMPLEX_KEYWORDS = [
        "analyze",
        "architecture",
        "debug",
        "optimize",
        "compare",
        "evaluate",
        "implement",
        "design",
        "algorithm",
        "machine learning",
        "deep learning",
        "neural network",
        "explain in detail",
        "step by step"
    ]

    def route(self, prompt: str):

        text = prompt.lower()

        score = 0
        reasons = []

        # Rule 1: Prompt length
        word_count = len(prompt.split())

        if word_count > 80:
            score += 2
            reasons.append("Long prompt")

        # Rule 2: Complex keywords
        matched_keywords = [
            word for word in self.COMPLEX_KEYWORDS
            if word in text
        ]

        if matched_keywords:
            score += 2
            reasons.append(
                "Complex keywords: " +
                ", ".join(matched_keywords)
            )

        # Rule 3: Code detection
        code_patterns = [
            r"```",
            r"\bdef\s+\w+\s*\(",
            r"\bclass\s+\w+",
            r"\bimport\s+\w+",
            r"\bSELECT\b",
            r"\bfunction\s+\w+"
        ]

        if any(
            re.search(pattern, prompt, re.IGNORECASE)
            for pattern in code_patterns
        ):
            score += 2
            reasons.append("Code detected")

        # Routing decision
        if score >= 2:

            return {
                "provider": "OpenRouter",
                "complexity": "complex",
                "score": score,
                "reason": "; ".join(reasons)
            }

        return {
            "provider": "Groq",
            "complexity": "simple",
            "score": score,
            "reason": "Simple request; default fast model"
        }
