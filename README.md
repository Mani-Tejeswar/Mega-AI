# Mega AI: Real-Time Multi-Agent LLM Orchestration

A containerized, production-grade multi-agent system with a self-improving evaluation loop, dynamic tool orchestration, and strict context tracking.

## 🚀 Quick Start (Zero Manual Steps)

1. Clone the repository.
2. Create a `.env` file in the root and add your Groq API key:
   `GROQ_API_KEY=your_key_here`
3. Run `docker-compose up --build -d`

The API will be available at `http://localhost:8000/docs`.
The Log Query UI (Dozzle) will be available at `http://localhost:8080`.

## 🏗️ Architecture Diagram

```text
[ Client ] <---(SSE Stream)---> [ FastAPI Server ]
                                       |
                                       v
                             [ Master Orchestrator ]
                               /   |   |   |   \
                     [Decomp] [RAG] [Critique] [Synth] [Tools]
                                       |
                     [ Context Budget & Compression Agent ]
                                       |
                             [ PostgreSQL DB (Logs) ]
                                       |
                            [ Meta-Agent (Self-Improve) ]
```

## 🤖 Agent Boundaries

1. **Master Orchestrator**: The brain. Contains NO hardcoded chains. Analyzes the `SharedContext` and outputs a structured Pydantic decision routing to a sub-agent or tool. Handles strict tool failure contracts (timeout, empty, malformed) via explicit code fallbacks.
2. **Decomposition Agent**: Strictly breaks queries into a JSON dependency graph of typed sub-tasks.
3. **RAG Agent**: Performs multi-hop reasoning and strictly maps outputs to source chunk citations.
4. **Critique Agent**: Assigns numeric confidence scores to claims and flags specific spans of disagreement.
5. **Synthesis Agent**: Merges everything, resolves contradictions flagged by critique, and builds the provenance map.
6. **Compression Agent**: Summarizes context when the token budget is exhausted. Retains structured data (lossless) and summarizes conversation (lossy).
7. **Meta Agent**: Analyzes failed eval runs, identifies the worst prompt, and proposes structured JSON diffs for human approval.

## ⚠️ Known Limitations & Failure Modes

- **Infinite Loops**: If the Orchestrator hallucinates and routes between two agents endlessly, the system relies on a hardcoded `max_turns=15` abort limit.
- **Compression Degradation**: The `CompressionAgent` simulates LLM summarization. Heavy lossy compression on deeply nuanced conversational threads will eventually cause context drift.
- **RAG Stubbing**: Currently, the vector database injection is simulated. Real multi-hop retrieval across millions of vectors requires scaling the PostgreSQL instance with `pgvector` indexing.

## 🔄 Self-Improving Loop

- **What it DOES**: It strictly filters eval runs for scores < 0.8. It correctly isolates the failing agent and proposes a rewrite with a generated diff. It isolates re-evaluation to ONLY previously failed cases.
- **What it DOES NOT do**: It does NOT automatically push code to production. It relies on a human approval endpoint (`/api/prompts/approve`) to prevent catastrophic prompt drift.

## 🔮 What I Would Build Next

1. **LangGraph Migration**: While I built a custom python loop to explicitly demonstrate deep understanding of state routing and failure modes, migrating this architecture to `LangGraph` would provide better visual observability via LangSmith.
2. **Streaming AST Parsing**: Currently SSE simulates token streams. I would implement an Abstract Syntax Tree parser to stream partial JSON structures natively from Groq so the frontend can render incomplete reasoning steps live.
3. **Dedicated Vector Store**: Migrate the RAG implementation into `pgvector` within the existing Postgres container for true multi-hop cosine similarity checks.
