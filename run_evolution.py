
import asyncio
import json
import math
import time
from pathlib import Path

from app.agent import AIAgent


BASE_DIR = Path(__file__).resolve().parent
TASKS_FILE = BASE_DIR / "evals" / "tasks.json"
RESULTS_FILE = BASE_DIR / "evals" / "results.json"


def validate_answer(task, tool_result):

    if not tool_result or not tool_result.get("success"):
        return False

    expected_action = task["expected_action"]
    expected_answer = task["expected_answer"]

    # Calculator validation
    if expected_action == "calculator":

        try:
            actual_value = float(tool_result["result"])
            expected_value = float(expected_answer)

            return math.isclose(
                actual_value,
                expected_value,
                rel_tol=1e-9,
                abs_tol=1e-9
            )

        except (ValueError, TypeError, KeyError):
            return False

    # Knowledge lookup validation
    elif expected_action == "knowledge_lookup":

        actual_result = str(tool_result["result"]).lower()
        expected = str(expected_answer).lower()

        return expected in actual_result

    return False


async def main():

    if not TASKS_FILE.exists():
        print("ERROR: tasks.json not found!")
        return

    with open(TASKS_FILE, "r", encoding="utf-8") as file:
        tasks = json.load(file)

    if not tasks:
        print("ERROR: No evaluation tasks found!")
        return

    agent = AIAgent()

    results = []

    total = len(tasks)

    correct_tools = 0
    correct_answers = 0
    passed_tasks = 0
    total_time = 0

    print("=" * 65)
    print("AI SMART GATEWAY - AGENT EVALUATION")
    print("=" * 65)

    for task in tasks:

        print(f"\nTask {task['id']}/{total}")
        print("Question:", task["question"])

        start_time = time.perf_counter()

        try:

            output = await agent.run(task["question"])

            elapsed = time.perf_counter() - start_time
            total_time += elapsed

            actual_tool = output.get("tool_used")
            final_answer = output.get("final_answer", "")
            tool_result = output.get("tool_result")

            # Validate tool selection
            tool_correct = (
                actual_tool == task["expected_action"]
            )

            # Validate actual tool result
            answer_correct = validate_answer(
                task,
                tool_result
            )

            task_passed = tool_correct and answer_correct

            if tool_correct:
                correct_tools += 1

            if answer_correct:
                correct_answers += 1

            if task_passed:
                passed_tasks += 1

            result = {
                "task_id": task["id"],
                "question": task["question"],
                "expected_tool": task["expected_action"],
                "actual_tool": actual_tool,
                "expected_answer": task["expected_answer"],
                "final_answer": final_answer,
                "tool_correct": tool_correct,
                "answer_correct": answer_correct,
                "passed": task_passed,
                "execution_time_seconds": round(elapsed, 3)
            }

            print("Selected tool:", actual_tool)
            print("Tool correct:", tool_correct)
            print("Answer correct:", answer_correct)
            print("Execution time:", round(elapsed, 3), "seconds")
            print("Status:", "PASS" if task_passed else "FAIL")

        except Exception as error:

            elapsed = time.perf_counter() - start_time
            total_time += elapsed

            result = {
                "task_id": task["id"],
                "question": task["question"],
                "passed": False,
                "error": str(error),
                "execution_time_seconds": round(elapsed, 3)
            }

            print("ERROR:", error)

        results.append(result)

    # Evaluation metrics

    answer_accuracy = (correct_answers / total) * 100
    tool_accuracy = (correct_tools / total) * 100
    pass_rate = (passed_tasks / total) * 100

    average_time = total_time / total

    summary = {
        "total_tasks": total,
        "passed_tasks": passed_tasks,
        "failed_tasks": total - passed_tasks,
        "answer_accuracy_percent": round(answer_accuracy, 2),
        "tool_selection_accuracy_percent": round(tool_accuracy, 2),
        "overall_pass_rate_percent": round(pass_rate, 2),
        "average_execution_time_seconds": round(average_time, 3),
        "total_execution_time_seconds": round(total_time, 3)
    }

    report = {
        "summary": summary,
        "results": results
    }

    RESULTS_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(RESULTS_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n" + "=" * 65)
    print("FINAL EVALUATION SUMMARY")
    print("=" * 65)

    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\nDetailed report saved to:", RESULTS_FILE)


if __name__ == "__main__":
    asyncio.run(main())
