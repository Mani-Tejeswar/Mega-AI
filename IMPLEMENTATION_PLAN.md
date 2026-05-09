# Implementation Plan: Real-Time Multi-Agent LLM Orchestration

## Phase 1: Foundation & Data Models
*   **Goal**: Set up the project skeleton and define the core data structures.
*   **Tasks**:
    *   Initialize Git repository.
    *   Create base `Dockerfile` and `docker-compose.yml` (API server, DB, Worker).
    *   Define the `SharedContext` Pydantic models (the object all agents will pass around).
    *   Define the SQLAlchemy database schemas (for logging execution traces and evaluation runs).

## Phase 2: Tooling & Failure Contracts
*   **Goal**: Build the tools and their strict fallback logic *independent* of the agents.
*   **Tasks**:
    *   Implement the 4 tools: Web Search, NL-to-SQL DB lookup, Self-Reflection, and Code Sandbox.
    *   Write the explicit failure mode contracts (timeout, empty results, malformed input).
    *   Implement the custom retry logic (up to 2 retries with modified inputs if tool output is rejected).

## Phase 3: Context Management 
*   **Goal**: Implement the strict token tracking and summarization required by the prompt.
*   **Tasks**:
    *   Build the context budget manager (tracks tokens per agent).
    *   Create the **Compression Agent** (handles lossless compression for tool outputs and lossy compression for conversation).
    *   Implement the "policy violation" logging for when agents try to exceed their budget.

## Phase 4: The Core Sub-Agents
*   **Goal**: Build the individual capabilities.
*   **Tasks**:
    *   **Decomposition Agent**: Prompts to break queries into typed sub-tasks with dependency graphs.
    *   **RAG Agent**: Implement multi-hop retrieval and explicit chunk citation formatting.
    *   **Critique Agent**: Prompts to assign confidence scores and flag specific text spans.
    *   **Synthesis Agent**: Prompts to merge outputs, resolve contradictions, and map provenance.

## Phase 5: Master Orchestration 
*   **Goal**: The brain of the system.
*   **Tasks**:
    *   Build the `Orchestrator` python loop.
    *   Write the structured reasoning prompt that decides routing.
    *   Wire the Orchestrator to the Sub-Agents, the Context Manager, and the Tools.

## Phase 6: API Server & Real-Time Streaming
*   **Goal**: Expose the system via FastAPI.
*   **Tasks**:
    *   Implement Server-Sent Events (SSE) to stream tokens, tool calls, and budget updates in real-time.
    *   Create the endpoint to retrieve full execution traces by Job ID.

## Phase 7: Custom Evaluation Pipeline
*   **Goal**: Build the scoring logic and test cases (no black-box frameworks!).
*   **Tasks**:
    *   Draft the 15 specific test cases (5 baseline, 5 ambiguous, 5 adversarial).
    *   Write the multi-dimensional scoring algorithms (correctness, tool efficiency, budget compliance).
    *   Save eval runs to the database for diff-ability.

## Phase 8: Self-Improving Prompt Loop
*   **Goal**: The meta-agent that optimizes the system.
*   **Tasks**:
    *   Build the Meta-Agent that analyzes failed evals and generates prompt diffs.
    *   Create the human-approval API endpoint.
    *   Implement the logic to trigger a targeted re-eval on failed cases with the new prompts.

## Phase 9: Polish & Documentation
*   **Goal**: Maximize the "Setup & Documentation" score ("Can a stranger run this in 5 minutes?").
*   **Tasks**:
    *   Finalize `docker-compose.yml` (zero manual steps).
    *   Write the comprehensive README (Architecture diagram, agent boundaries, failure limits).
