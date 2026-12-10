
import os
import json
import asyncio
import httpx
import csv
import math
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

from app.agent_tools import calculator_tool, knowledge_lookup_tool
from app.router import IntelligentRouter

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = "https://openrouter.ai/api/v1/chat/completions"

CHEAP_MODEL = os.getenv("BENCHMARK_CHEAP_MODEL", "qwen/qwen3.8-27b")
STRONG_MODEL = os.getenv("BENCHMARK_STRONG_MODEL", "google/gemini-3.7-flash")

TASKS_FILE = BASE_DIR / "evals" / "tasks.json"

STRATEGIES = [
    {"name": "Cheap Only", "mode": "cheap"},
    {"name": "Strong Only", "mode": "strong"},
    {"name": "Smart Router", "mode": "smart"}
]


async def call_model(client, model, prompt):
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": 1200
    }

    response = await client.post(
        BASE_URL,
        headers=headers,
        json=payload
    )
    response.raise_for_status()

    data = response.json()
    message = data["choices"][0]["message"]

    content = message.get("content")

    if isinstance(content, list):
        content = "".join(
            item.get("text", "")
            for item in content
            if isinstance(item, dict)
        )

    if not content or not content.strip():
        raise ValueError(f"{model} returned an empty response")

    usage = data.get("usage", {})

    return {
        "answer": content.strip(),
        "model": data.get("model", model),
        "tokens": usage.get("total_tokens", 0),
        "cost": usage.get("cost")
    }


def choose_model(mode, question, router):
    if mode == "cheap":
        return CHEAP_MODEL, "Fixed cheap model"

    if mode == "strong":
        return STRONG_MODEL, "Fixed strong model"

    decision = router.route(question)
    provider = str(decision.get("provider", "")).lower()

    if "groq" in provider:
        model = CHEAP_MODEL
    elif "openrouter" in provider:
        model = STRONG_MODEL
    else:
        raise ValueError(f"Unknown router provider: {provider}")

    reason = decision.get("reason", "Router decision")

    return model, reason


def extract_json(text):
    text = text.strip()
    text = text.replace("```json", "").replace("```", "").strip()

    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("Model did not return valid JSON")

    return json.loads(text[start:end + 1])


def execute_tool(action, question):
    if action == "calculator":
        return calculator_tool(question)

    if action == "knowledge_lookup":
        return knowledge_lookup_tool(question)

    return None


def check_result(task, action, tool_result, final_answer):
    expected_action = task["expected_action"]
    expected_answer = str(task["expected_answer"]).lower()

    if action != expected_action:
        return False

    if action == "calculator":
        actual = tool_result.get("result")

        try:
            return math.isclose(
                float(actual),
                float(expected_answer),
                rel_tol=1e-6,
                abs_tol=1e-6
            )
        except (TypeError, ValueError):
            return False

    if action == "knowledge_lookup":
        result_text = json.dumps(tool_result).lower()
        return expected_answer in result_text

    return expected_answer in str(final_answer).lower()


async def run_task(client, task, mode, router):
    question = task["question"]
    model, route_reason = choose_model(mode, question, router)

    task_cost = 0.0
    task_tokens = 0
    calls = []

    try:
        decision_prompt = f"""
You are an AI assistant with two tools.

Question: {question}

Choose exactly one action:
- calculator: for mathematical calculations
- knowledge_lookup: for questions about known technical topics
- answer: when no tool is needed

Return only JSON:
{{"action": "calculator"}}

Replace calculator with your chosen action.
"""

        decision = await call_model(client, model, decision_prompt)
        calls.append(decision)

        action_data = extract_json(decision["answer"])
        action = action_data.get("action")

        if action not in ["calculator", "knowledge_lookup", "answer"]:
            raise ValueError("Invalid action selected")

        tool_result = None
        final_answer = decision["answer"]

        if action in ["calculator", "knowledge_lookup"]:
            tool_result = execute_tool(action, question)

            final_prompt = f"""
Question: {question}

Tool used: {action}
Tool result: {json.dumps(tool_result)}

Give a clear final answer to the user.
"""
            final = await call_model(client, model, final_prompt)
            calls.append(final)
            final_answer = final["answer"]

        passed = check_result(
            task,
            action,
            tool_result,
            final_answer
        )

        for call in calls:
            task_tokens += call["tokens"]
            if call["cost"] is not None:
                task_cost += float(call["cost"])

        return {
            "task_id": task["id"],
            "question": question,
            "selected_action": action,
            "expected_action": task["expected_action"],
            "passed": passed,
            "model": model,
            "route_reason": route_reason,
            "tokens": task_tokens,
            "cost_usd": round(task_cost, 8),
            "final_answer": final_answer,
            "error": None
        }

    except Exception as error:
        for call in calls:
            task_tokens += call["tokens"]
            if call["cost"] is not None:
                task_cost += float(call["cost"])

        return {
            "task_id": task["id"],
            "question": question,
            "selected_action": None,
            "expected_action": task["expected_action"],
            "passed": False,
            "model": model,
            "route_reason": route_reason,
            "tokens": task_tokens,
            "cost_usd": round(task_cost, 8),
            "final_answer": None,
            "error": str(error)
        }


async def run_strategy(client, tasks, strategy):
    print(f"\nRunning: {strategy['name']}")

    router = IntelligentRouter()
    results = []

    for task in tasks:
        result = await run_task(
            client,
            task,
            strategy["mode"],
            router
        )

        results.append(result)

        status = "PASS" if result["passed"] else "FAIL"
        print(f"Task {result['task_id']}: {status}")

    total = len(results)
    passed = sum(1 for item in results if item["passed"])

    return {
        "strategy": strategy["name"],
        "total_tasks": total,
        "passed": passed,
        "failed": total - passed,
        "accuracy_percent": round(passed / total * 100, 2) if total else 0,
        "total_tokens": sum(item["tokens"] for item in results),
        "total_cost_usd": round(sum(item["cost_usd"] for item in results), 8),
        "tasks": results
    }


async def main():
    if not API_KEY:
        print("ERROR: OPENROUTER_API_KEY missing in .env")
        return

    with open(TASKS_FILE, "r", encoding="utf-8") as file:
        tasks = json.load(file)

    if not tasks:
        print("No evaluation tasks found.")
        return

    all_results = []

    async with httpx.AsyncClient(timeout=90) as client:
        for strategy in STRATEGIES:
            result = await run_strategy(client, tasks, strategy)
            all_results.append(result)

    print("\n========== BENCHMARK SUMMARY ==========")

    for result in all_results:
        print(f"\n{result['strategy']}")
        print(f"Accuracy: {result['accuracy_percent']}%")
        print(f"Cost: ${result['total_cost_usd']}")
        print(f"Tokens: {result['total_tokens']}")

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    json_file = BASE_DIR / "evals" / f"benchmark_{run_id}.json"
    csv_file = BASE_DIR / "evals" / f"benchmark_summary_{run_id}.csv"

    with open(json_file, "w", encoding="utf-8") as file:
        json.dump(all_results, file, indent=4)

    with open(csv_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "Strategy",
            "Accuracy (%)",
            "Passed",
            "Failed",
            "Total Cost (USD)",
            "Total Tokens"
        ])

        for result in all_results:
            writer.writerow([
                result["strategy"],
                result["accuracy_percent"],
                result["passed"],
                result["failed"],
                result["total_cost_usd"],
                result["total_tokens"]
            ])

    print("\nBenchmark completed!")
    print("JSON:", json_file)
    print("CSV:", csv_file)


if __name__ == "__main__":
    asyncio.run(main())
