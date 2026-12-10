
import asyncio

from app.agent import AIAgent


async def main():
    agent = AIAgent()

    print("=" * 50)
    print("AI SMART GATEWAY - AGENT")
    print("=" * 50)

    question = input("\nEnter your question: ")

    try:
        result = await agent.run(question)

        print("\n" + "=" * 50)
        print("AGENT RESULT")
        print("=" * 50)

        print("Selected action:", result["action"])
        print("Tool used:", result["tool_used"])
        print("Final answer:", result["final_answer"])

    except Exception as error:
        print("\nAgent error:", str(error))


if __name__ == "__main__":
    asyncio.run(main())
