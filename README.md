# Multi-Agent AI Orchestration System

A production-ready, stateful multi-agent system where specialized AI agents (Planner, Researcher, Writer) collaborate to solve complex, multi-step tasks. Built with FastAPI, LangGraph, React, PostgreSQL, Redis, and Celery.

## Features

- **Multi-Agent Collaboration**: Planner breaks down tasks, Researcher executes tools, Writer synthesizes answers.
- **LangGraph Orchestration**: Robust state machine workflow with typed state and error handling.
- **Real-time Observability**: Live WebSocket streaming of agent activity, tool executions, and thought processes.
- **Full Auditability**: Every workflow step and agent event is persistently logged to PostgreSQL.
- **Asynchronous Execution**: Heavy LLM workflows run in the background via Celery, keeping the API highly responsive.
- **Tools Included**: Weather (Open-Meteo), Web Search (DuckDuckGo), and safe Math Calculator.
- **Dockerized Architecture**: One-command setup with health checks and proper service dependencies.

## Architecture

```mermaid
graph LR
    UI[React Frontend] -->|REST/WS| API[FastAPI]
    API -->|Enqueue| Q[Redis Queue]
    Q --> CW[Celery Worker]
    CW --> LG[LangGraph]
    LG --> DB[(PostgreSQL)]
    LG --> PubSub[Redis PubSub]
    PubSub -.->|Live Events| API
```

1. **API Layer**: FastAPI exposes REST endpoints for task submission and WebSockets for live event streaming.
2. **Orchestration**: LangGraph coordinates the agent workflow.
3. **Execution**: Celery workers execute the LangGraph state machine asynchronously.
4. **Data**: PostgreSQL stores the task audit trail; Redis handles task queues and pub/sub event routing.

## Prerequisites

- Docker and Docker Compose
- An API key for OpenAI or Groq

## Quick Start

1. **Clone the repository**:
   ```bash
   git clone <repo-url>
   cd Multi-Agent-AI-Orchestration
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   ```
   Open `.env` and set your `OPENAI_API_KEY` or `GROQ_API_KEY`. (The default is set to use Groq with `llama3-70b-8192`, but you can change `LLM_PROVIDER` to `openai` if preferred).

3. **Start the stack**:
   ```bash
   docker-compose up --build -d
   ```

4. **Access the application**:
   - **Frontend UI**: http://localhost:3000
   - **API Docs**: http://localhost:8000/docs
   - **Flower (Optional)**: If configured, access Celery monitoring.

## Usage

1. Open http://localhost:3000 in your browser.
2. Enter a complex prompt, for example: *"What is the current weather in London, and what is that temperature multiplied by 5?"*
3. Watch the real-time timeline as the Planner decomposes the task, the Researcher uses the Weather and Calculator tools, and the Writer synthesizes the final answer.

## Tools (No API Keys Required)

The system includes three production-ready tools that work out-of-the-box:
- **WeatherTool**: Uses the free Open-Meteo API for real-time global weather geocoding and forecasting.
- **WebSearchTool**: Uses DuckDuckGo search to fetch recent web data.
- **CalculatorTool**: Uses a safe, AST-based mathematical evaluator (no arbitrary `eval()`).

## Tech Stack

- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2.0 (Async), Pydantic v2
- **AI/Orchestration**: LangGraph, LangChain
- **Workers**: Celery, Redis
- **Database**: PostgreSQL 16
- **Frontend**: React 18, TypeScript, TailwindCSS, Zustand, React Query
