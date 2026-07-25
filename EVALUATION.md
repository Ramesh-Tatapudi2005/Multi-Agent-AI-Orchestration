# Architecture Evaluation & Design Decisions

This document details the trade-offs, design decisions, and scaling strategies for the Multi-Agent AI Orchestration system.

## 1. Core Architecture Decisions

### LangGraph vs. AutoGen / CrewAI
**Decision**: Use LangGraph for agent orchestration.
**Reasoning**: 
- **Determinism & Control**: LangGraph models workflows as explicit state machines (directed graphs). This provides absolute control over the flow (Planner → Researcher → Writer) and prevents infinite agent loops often seen in AutoGen.
- **Type Safety**: The use of a shared `TypedDict` for workflow state ensures that all agents read and write strictly defined data schemas.
- **Error Handling**: Conditional edges allow us to gracefully route errors to fallback states or immediate termination without crashing the system.

### Asynchronous Execution (Celery + Redis)
**Decision**: Decouple task execution from the API using Celery.
**Reasoning**:
- LLM calls and tool executions are I/O bound and can take 10-60 seconds. Running these in FastAPI background tasks would tie up the web server's event loop and risk memory leaks or dropped tasks on pod restarts.
- Celery provides durability, automatic retries, and independent horizontal scaling for the worker nodes.

### Dual-Write Event Architecture
**Decision**: Write agent events to both PostgreSQL and Redis Pub/Sub.
**Reasoning**:
- **PostgreSQL**: Acts as the immutable audit log (Source of Truth). Enables historical querying and compliance.
- **Redis Pub/Sub**: Enables sub-millisecond delivery of events to connected WebSocket clients for real-time UI updates.
- **Trade-off**: Slightly higher latency on the worker side during event publishing, but necessary for the "Live Timeline" UX.

## 2. Security & Safety

### Safe Tool Execution
- **Calculator Tool**: Arbitrary code execution is a major risk with AI agents. The Calculator tool avoids Python's `eval()` entirely, instead using `ast.parse` to safely walk the abstract syntax tree and strictly whitelist mathematical operations.
- **Timeouts**: Every tool inherits from `BaseTool` which enforces a strict `asyncio.wait_for` timeout. An unresponsive 3rd-party API will never hang an agent indefinitely.

### Database Security
- The application runs with a non-root user in the Docker container.
- Dependency injection (`DbSessionDep`) ensures database sessions are cleanly closed even if an exception occurs, preventing connection leaks.

## 3. Scalability Strategies

To scale this system for enterprise loads:

1. **API Layer**: FastAPI is stateless. Deploy multiple replicas behind a load balancer. WebSocket connections will require sticky sessions or a centralized Redis Pub/Sub backplane (which is already implemented).
2. **Worker Layer**: Celery workers scale horizontally. For high throughput, split queues (e.g., `fast_queue` for simple tasks, `heavy_queue` for complex LangGraph workflows) and assign dedicated workers.
3. **Database**: Implement connection pooling using PgBouncer. Move `AgentEvent` logs to a timeseries database (like TimescaleDB or Elasticsearch) if the volume exceeds PostgreSQL's optimal limits.

## 4. Known Limitations & Future Work

- **Parallel Tool Execution**: Currently, the Researcher agent executes plan steps sequentially. Future work should implement an `asyncio.gather` pattern to execute independent tools (e.g., fetching weather for two different cities) concurrently.
- **Human-in-the-loop (HITL)**: LangGraph supports interrupting the graph for human approval before executing sensitive tools. This is not yet implemented but is structurally supported by the current design.
- **Semantic Routing**: The Planner agent currently uses a single LLM call. For more complex domains, adding a lightweight semantic router before the Planner could classify intents and select optimized system prompts.
