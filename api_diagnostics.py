
import os
import json
import httpx
from dotenv import load_dotenv

# ==========================================
# 1. LOAD ENVIRONMENT VARIABLES
# ==========================================

load_dotenv(override=True)

PRIMARY_BASE_URL = os.getenv("PRIMARY_BASE_URL", "")
PRIMARY_API_KEY = os.getenv("PRIMARY_API_KEY", "")
PRIMARY_MODEL = os.getenv("PRIMARY_MODEL", "")

FALLBACK_BASE_URL = os.getenv("FALLBACK_BASE_URL", "")
FALLBACK_API_KEY = os.getenv("FALLBACK_API_KEY", "")
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", "")


# ==========================================
# 2. PROVIDER TEST FUNCTION
# ==========================================

def test_provider(name, base_url, api_key, model):

    print("\n" + "=" * 55)
    print(f"TESTING: {name}")
    print("=" * 55)

    # Check configuration
    if not base_url:
        print("FAILED: Base URL is missing")
        return False

    if not api_key:
        print("SKIPPED: API key is missing")
        return False

    if not model:
        print("FAILED: Model name is missing")
        return False

    url = base_url.rstrip("/") + "/chat/completions"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": "Reply with exactly: API connection successful"
            }
        ],
        "max_tokens": 100,
        "temperature": 0.2
    }

    # ======================================
    # 3. SEND API REQUEST
    # ======================================

    try:

        print("Provider URL:", base_url)
        print("Requested Model:", model)
        print("Sending request...")

        response = httpx.post(
            url,
            headers=headers,
            json=payload,
            timeout=60
        )

        # ==================================
        # 4. CHECK HTTP STATUS
        # ==================================

        print("HTTP STATUS:", response.status_code)

        if response.status_code != 200:

            print("STATUS: FAILED")
            print("ERROR:", response.text[:1500])
            return False

        # ==================================
        # 5. PARSE JSON RESPONSE
        # ==================================

        try:
            result = response.json()
        except ValueError:
            print("FAILED: Response is not valid JSON")
            print(response.text[:1000])
            return False

        # ==================================
        # 6. EXTRACT AI RESPONSE
        # ==================================

        choices = result.get("choices", [])

        if not choices:
            print("FAILED: No choices returned")
            print(json.dumps(result, indent=2)[:3000])
            return False

        choice = choices[0]
        message = choice.get("message", {})

        content = message.get("content")

        # Handle list-based content formats
        if isinstance(content, list):
            content = "\n".join(
                str(item.get("text", item))
                if isinstance(item, dict)
                else str(item)
                for item in content
            )

        # ==================================
        # 7. DISPLAY RESULTS
        # ==================================

        print("\nSTATUS: SUCCESS")
        print("ACTUAL MODEL:", result.get("model", model))
        print("FINISH REASON:", choice.get("finish_reason"))

        if content:
            print("\nAI RESPONSE:")
            print(content)
        else:
            print("\nWARNING: Message content is empty or None")

            reasoning = message.get("reasoning")

            if reasoning:
                print("Reasoning field is present (not displayed).")

            print("\nMESSAGE STRUCTURE:")
            print(json.dumps(message, indent=2)[:2000])

        # ==================================
        # 8. TOKEN USAGE
        # ==================================

        usage = result.get("usage", {})

        print("\nTOKEN USAGE:")
        print("Input Tokens:", usage.get("prompt_tokens", "Not provided"))
        print("Output Tokens:", usage.get("completion_tokens", "Not provided"))
        print("Total Tokens:", usage.get("total_tokens", "Not provided"))

        return bool(content)

    # ======================================
    # 9. ERROR HANDLING
    # ======================================

    except httpx.TimeoutException:
        print("FAILED: Request timed out")
        return False

    except httpx.RequestError as error:
        print("CONNECTION ERROR:", str(error))
        return False

    except Exception as error:
        print("UNEXPECTED ERROR:", str(error))
        return False


# ==========================================
# 10. TEST BOTH PROVIDERS
# ==========================================

if __name__ == "__main__":

    print("\nAI SMART GATEWAY")
    print("API PROVIDER DIAGNOSTICS")

    primary_status = test_provider(
        "GROQ - PRIMARY",
        PRIMARY_BASE_URL,
        PRIMARY_API_KEY,
        PRIMARY_MODEL
    )

    fallback_status = test_provider(
        "OPENROUTER - FALLBACK",
        FALLBACK_BASE_URL,
        FALLBACK_API_KEY,
        FALLBACK_MODEL
    )

    # ======================================
    # 11. FINAL SUMMARY
    # ======================================

    print("\n" + "=" * 55)
    print("FINAL TEST SUMMARY")
    print("=" * 55)

    print("Groq Primary:", "PASSED" if primary_status else "FAILED")
    print("OpenRouter Fallback:", "PASSED" if fallback_status else "FAILED")

    if primary_status and fallback_status:
        print("\nALL PROVIDER TESTS PASSED!")

    elif primary_status:
        print("\nPRIMARY PROVIDER WORKING")
        print("Fallback needs investigation.")

    elif fallback_status:
        print("\nFALLBACK PROVIDER WORKING")
        print("Primary needs investigation.")

    else:
        print("\nBOTH PROVIDERS NEED INVESTIGATION")

    print("=" * 55)
