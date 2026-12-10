# AI Smart Gateway

AI Smart Gateway is a simple API that connects applications to AI
models.

It can choose an AI provider based on the user's prompt, use a backup
provider when the first provider fails, and save request details for
monitoring.

## Features

-   **Smart routing:** Sends simple prompts to a fast, lower-cost model
    and more complex prompts to another provider.
-   **Provider fallback:** Tries another provider when the selected
    provider is unavailable.
-   **Circuit breaker:** Helps prevent repeated calls to a provider that
    keeps failing.
-   **Response caching:** Saves successful responses so repeated
    requests can be served from the cache.
-   **Request logging:** Stores prompts, responses, model details, token
    usage, latency and estimated cost in SQLite.
-   **Health monitoring:** Shows the status of the configured providers.
-   **Dashboard:** Displays request history and usage information.
-   **Agent tools:** Includes an AI agent that can use tools such as a
    calculator and knowledge lookup.
-   **Evaluation:** Includes tests and evaluation scripts to check the
    gateway and agent.

## Technologies

-   Python
-   FastAPI
-   SQLite
-   Streamlit
-   HTTPX
-   Docker and Docker Compose
-   Groq and OpenRouter APIs

## Project Structure

``` text
ai-smart-gateway/
├── app/
│   ├── providers/
│   ├── agent.py
│   ├── agent_tools.py
│   ├── cache.py
│   ├── circuit_breaker.py
│   ├── database.py
│   ├── health_monitor.py
│   ├── main.py
│   ├── router.py
│   └── schemas.py
├── evals/
├── tests/
├── .github/
│   └── workflows/
├── dashboard.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Setup

### 1. Requirements

Install:

-   Docker Desktop
-   Docker Compose

### 2. Add API keys

Create a `.env` file in the project folder.

Add your provider API keys and model settings using the variable names
expected by the application.

Keep your API keys private. Do not upload your `.env` file to GitHub.

### 3. Start the application

Open PowerShell in the project folder and run:

``` powershell
docker compose up --build -d
```

### 4. Open the application

-   **API:** http://localhost:8000
-   **API documentation:** http://localhost:8000/docs
-   **Dashboard:** http://localhost:8501

## API Usage

The main chat endpoint is:

``` text
POST /v1/chat
```

You can test it using the Swagger page at:

http://localhost:8000/docs

The gateway analyses the prompt, selects a provider, checks the cache
and sends the request to an AI model when needed.

## Useful Docker Commands

Stop the application:

``` powershell
docker compose down
```

See running containers:

``` powershell
docker compose ps
```

View application logs:

``` powershell
docker compose logs -f
```

## Run Tests

If Python and the project dependencies are installed in your local
environment, run:

``` powershell
python -m pytest -v
```

## Evaluation Results

The project includes small test sets for checking agent answers and
comparing model-routing strategies.

In one 20-task routing benchmark:

  Strategy              Accuracy           Cost
  ------------------- ---------- --------------
  Cheap model only           85%   \$0.00840457
  Strong model only          85%     \$0.026169
  Smart router               85%   \$0.01107235

In one 20-task agent evaluation, the agent achieved 20/20 passing tasks.

These are results from small test sets. They are useful for project
comparison, but they do not guarantee the same performance on all
real-world tasks. Costs are estimates based on the benchmark run.

## Notes

-   The main gateway is configured with Groq as the primary provider and
    OpenRouter as the fallback provider.
-   The separate model benchmark script compares Qwen and Gemini models
    through OpenRouter. These benchmark models are not necessarily the
    same as the models used by the live gateway.
-   Keep API keys and private configuration out of source control.
-   This is a learning and demonstration project. Review security,
    privacy, monitoring and deployment settings before using it with
    real users.

## Author

Add your name and contact links here.
LOKESH BYALLA
lokeshbyalla@gmail.com
+91-9182378834
