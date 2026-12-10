
from contextlib import asynccontextmanager
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException

from app.schemas import ChatRequest, ChatResponse
from app.database import initialize_database, save_log
from app.router import IntelligentRouter

from app.providers.llm_provider import (
    OpenAICompatibleProvider,
    SmartLLM
)

from app.cache import ResponseCache
from app.health_monitor import HealthMonitor


# ==========================================
# 1. LOAD ENVIRONMENT VARIABLES
# ==========================================

load_dotenv()


# ==========================================
# 2. INITIALIZE RESPONSE CACHE
# ==========================================

cache = ResponseCache(
    ttl_seconds=3600
)


# ==========================================
# 3. DATABASE LIFESPAN
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    initialize_database()

    yield


# ==========================================
# 4. FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="AI Smart Gateway",
    description="LLMOps and Intelligent AI Routing System",
    version="4.0.0",
    lifespan=lifespan
)


# ==========================================
# 5. PRIMARY PROVIDER - GROQ
# ==========================================

primary = OpenAICompatibleProvider(

    name="Groq",

    base_url=os.getenv("PRIMARY_BASE_URL"),

    api_key=os.getenv("PRIMARY_API_KEY"),

    model=os.getenv("PRIMARY_MODEL"),

    input_price=os.getenv(
        "PRIMARY_INPUT_PRICE", "0"
    ),

    output_price=os.getenv(
        "PRIMARY_OUTPUT_PRICE", "0"
    )
)


# ==========================================
# 6. FALLBACK PROVIDER - OPENROUTER
# ==========================================

fallback = OpenAICompatibleProvider(

    name="OpenRouter",

    base_url=os.getenv("FALLBACK_BASE_URL"),

    api_key=os.getenv("FALLBACK_API_KEY"),

    model=os.getenv("FALLBACK_MODEL"),

    input_price=os.getenv(
        "FALLBACK_INPUT_PRICE", "0"
    ),

    output_price=os.getenv(
        "FALLBACK_OUTPUT_PRICE", "0"
    )
)


# ==========================================
# 7. SHARED PROVIDER HEALTH MONITOR
# ==========================================

health_monitor = HealthMonitor()


# ==========================================
# 8. SMART LLM GATEWAY
# ==========================================

gateway = SmartLLM(

    primary,

    fallback,

    health_monitor=health_monitor
)


# ==========================================
# 9. INTELLIGENT ROUTER
# ==========================================

router = IntelligentRouter()


# ==========================================
# 10. HOME ENDPOINT
# ==========================================

@app.get("/")
async def home():

    return {

        "message": "AI Smart Gateway is running!",

        "version": "4.0.0",

        "features": [

            "Intelligent Routing",

            "Groq Primary Provider",

            "OpenRouter Fallback",

            "Response Caching",

            "Cache Analytics",

            "Circuit Breaker",

            "Provider Health Monitoring"

        ]

    }


# ==========================================
# 11. CHAT ENDPOINT
# ==========================================

@app.post(
    "/v1/chat",
    response_model=ChatResponse
)
async def chat(request: ChatRequest):

    route_result = None

    try:

        # STEP 1: ANALYZE PROMPT

        route_result = router.route(
            request.prompt
        )

        print("\n========== AI SMART GATEWAY ==========")

        print("Prompt:", request.prompt)

        print("Complexity:", route_result["complexity"])

        print("Selected Provider:", route_result["provider"])


        # STEP 2: IDENTIFY PROVIDER AND MODEL

        selected_name = (
            route_result["provider"].strip().lower()
        )

        if selected_name in ("groq", "primary"):

            selected_provider = "Groq"

            selected_model = os.getenv(
                "PRIMARY_MODEL"
            )

        elif selected_name in ("openrouter", "fallback"):

            selected_provider = "OpenRouter"

            selected_model = os.getenv(
                "FALLBACK_MODEL"
            )

        else:

            raise ValueError(
                f"Unknown provider: {route_result['provider']}"
            )


        # STEP 3: CHECK RESPONSE CACHE

        cached_result = cache.get(

            prompt=request.prompt,

            provider=selected_provider,

            model=selected_model

        )

        if cached_result:

            print("CACHE STATUS: HIT")

            result = {

                "response": cached_result["response"],

                "provider": cached_result["provider"],

                "model": cached_result["model"],

                "input_tokens": 0,

                "output_tokens": 0,

                "latency": 0,

                "cost": 0,

                "success": True,

                "complexity": route_result["complexity"],

                "route_reason": route_result["reason"],

                "cache_hit": True

            }

            # SAVE CACHE HIT LOG

            save_log({

                "prompt": request.prompt,

                **result

            })

            return result


        # STEP 4: CACHE MISS

        print("CACHE STATUS: MISS")

        # EXECUTE SMART LLM WITH CIRCUIT BREAKER

        result = await gateway.generate(

            request.prompt,

            preferred_provider=route_result["provider"]

        )


        # STEP 5: ATTACH ROUTING INFORMATION

        result["complexity"] = route_result["complexity"]

        result["route_reason"] = route_result["reason"]


        # STEP 6: STORE SUCCESSFUL RESPONSE

        if result.get("success"):

            cache.set(

                prompt=request.prompt,

                provider=result["provider"],

                model=result["model"],

                response=result["response"]

            )


        # STEP 7: MARK CACHE MISS

        result["cache_hit"] = False


        # STEP 8: SAVE REQUEST LOG

        save_log({

            "prompt": request.prompt,

            **result

        })


        print("SUCCESS:", result["success"])

        print("Provider:", result["provider"])

        print("Model:", result["model"])

        print("Cost:", result["cost"])

        print("======================================\n")


        # STEP 9: RETURN RESPONSE

        return result


    except Exception as error:

        print("GATEWAY ERROR:", str(error))


        # SAVE FAILURE LOG

        failure_log = {

            "prompt": request.prompt,

            "response": "",

            "model": "none",

            "provider": "none",

            "input_tokens": 0,

            "output_tokens": 0,

            "latency": 0,

            "cost": 0,

            "complexity": (
                route_result.get("complexity", "unknown")
                if route_result else "unknown"
            ),

            "route_reason": (
                route_result.get("reason", "routing failed")
                if route_result else "routing failed"
            ),

            "success": False,

            "cache_hit": False,

            "error": str(error)

        }

        try:

            save_log(failure_log)

        except Exception as log_error:

            print("DATABASE LOG ERROR:", str(log_error))


        raise HTTPException(

            status_code=502,

            detail="AI Gateway request failed"

        )


# ==========================================
# 12. CACHE ANALYTICS ENDPOINT
# ==========================================

@app.get("/v1/cache/stats")
async def cache_statistics():

    try:

        stats = cache.get_stats()

        return {

            "status": "success",

            "message": "Cache analytics retrieved",

            "analytics": stats

        }

    except Exception as error:

        raise HTTPException(

            status_code=500,

            detail=f"Cache analytics failed: {str(error)}"

        )


# ==========================================
# 13. PROVIDER HEALTH ENDPOINT
# ==========================================

@app.get("/v1/health/providers")
async def provider_health():

    try:

        return {

            "status": "success",

            "providers": health_monitor.get_all_status()

        }

    except Exception as error:

        raise HTTPException(

            status_code=500,

            detail=f"Provider health check failed: {str(error)}"

        )
