
import json
import re

import httpx

from app.agent_tools import (
    calculator_tool,
    knowledge_lookup_tool,
)


GATEWAY_URL = "http://127.0.0.1:8000/v1/chat"


class AIAgent:
    """
    A simple AI agent that uses the existing AI Smart Gateway.

    Available tools:
    1. calculator
    2. knowledge_lookup
    """

    def __init__(self, gateway_url=GATEWAY_URL):
        self.gateway_url = gateway_url

    async def ask_gateway(self, prompt):
        """Send a prompt to the existing FastAPI gateway."""

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                self.gateway_url,
                json={"prompt": prompt}
            )

            response.raise_for_status()
            result = response.json()

        # Your gateway returns the generated text in "response".
        if "response" not in result:
            raise ValueError(
                f"Unexpected gateway response: {result}"
            )

        return result["response"]

    @staticmethod
    def parse_decision(llm_response):
        """Extract and validate the LLM's JSON decision."""

        cleaned = llm_response.strip()

        # Handle JSON inside Markdown code fences.
        cleaned = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            cleaned,
            flags=re.IGNORECASE
        ).strip()

        decision = json.loads(cleaned)

        if not isinstance(decision, dict):
            raise ValueError("Agent decision must be a JSON object.")

        action = decision.get("action")

        allowed_actions = {
            "calculator",
            "knowledge_lookup",
            "answer",
        }

        if action not in allowed_actions:
            raise ValueError(f"Unsupported agent action: {action}")

        if action != "answer":
            tool_input = decision.get("input")

            if not isinstance(tool_input, str) or not tool_input.strip():
                raise ValueError("Tool input must be a non-empty string.")

        return decision

    async def run(self, question):
        """Understand the question, use a tool if needed, and answer."""

        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        print("\nAGENT STARTED")
        print("Question:", question)

        # STEP 1: Ask the LLM to select an action.
        decision_prompt = f"""
You are the decision-making component of an AI agent.

Choose exactly ONE action for the user's question.

Available actions:

1. calculator
   Use for mathematical calculations.
   Example input: 25% of 800

2. knowledge_lookup
   Use this tool for definitions and explanations of known subjects:
   Python, FastAPI, LLM, LLMOps, Large Language Model,
   AI agent, API and machine learning.

   If the question asks about one of these subjects,
   you MUST use knowledge_lookup.

   Example input: FastAPI

3. answer
   Use when neither tool is required.
   Provide the answer in the "answer" field.

Return ONLY a valid JSON object.
Do not use Markdown or code fences.

For a tool:
{{"action": "calculator", "input": "25% of 800"}}

For knowledge:
{{"action": "knowledge_lookup", "input": "FastAPI"}}

For a direct answer:
{{"action": "answer", "answer": "Your answer here"}}

User question:
{question}
"""

        llm_response = await self.ask_gateway(decision_prompt)

        print("\nAGENT DECISION:")
        print(llm_response)

        # STEP 2: Parse the LLM's decision.
        decision = self.parse_decision(llm_response)

        action = decision["action"]

        # STEP 3: Execute the selected Python tool.
        if action == "calculator":
            tool_result = calculator_tool(decision["input"])

        elif action == "knowledge_lookup":
            tool_result = knowledge_lookup_tool(decision["input"])

        else:
            print("\nDIRECT ANSWER:")
            print(decision["answer"])

            return {
                "question": question,
                "action": "answer",
                "tool_used": None,
                "tool_result": None,
                "final_answer": decision["answer"],
            }

        print("\nTOOL EXECUTION:")
        print(json.dumps(tool_result, indent=4))

        # STEP 4: Handle tool errors.
        if not tool_result["success"]:
            return {
                "question": question,
                "action": action,
                "tool_used": action,
                "tool_result": tool_result,
                "final_answer": (
                    "I could not complete this task: "
                    + tool_result.get("error", "Unknown tool error")
                ),
            }

        # STEP 5: Ask the LLM to explain the tool result.
        final_prompt = f"""
You are an AI assistant.

Answer the user's original question using the tool result below.
Do not change the tool result or invent a different result.
Explain the answer clearly and briefly.

User question:
{question}

Tool used:
{action}

Tool result:
{json.dumps(tool_result)}

Provide the final answer.
"""

        final_answer = await self.ask_gateway(final_prompt)

        print("\nFINAL ANSWER:")
        print(final_answer)

        return {
            "question": question,
            "action": action,
            "tool_used": action,
            "tool_result": tool_result,
            "final_answer": final_answer,
        }
