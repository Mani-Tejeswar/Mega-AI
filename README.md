# Mega AI: Real-Time Multi-Agent LLM Orchestration

A containerized, production-grade multi-agent system with a self-improving evaluation loop, dynamic tool orchestration, and strict context tracking.

## 🚀 Setup Instructions (Run in < 5 Minutes)

**Prerequisites:** You must have [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running on your machine.

1. **Clone the repository**
   ```bash
   git clone https://github.com/Mani-Tejeswar/Mega-AI.git
   cd Mega_AI
   ```

2. **Add your API Key**
   Create a file named `.env` in the root directory and add your Groq API key (get one for free at console.groq.com):
   ```env
   GROQ_API_KEY=gsk_your_api_key_here
   POSTGRES_USER=mega_user
   POSTGRES_PASSWORD=mega_pass
   POSTGRES_DB=mega_db
   ```

3. **Start the System (Zero Manual Steps)**
   Run the following command. Docker will automatically download the database, build the Python environment, and start all 5 services.
   ```bash
   docker-compose up --build -d
   ```

4. **Access the Interfaces**
   * **API Dashboard (FastAPI):** http://localhost:8000/docs
   * **Live Log Viewer (Dozzle):** http://localhost:8080

**Running the Custom Evaluation Harness:**
To trigger the 15-case evaluation suite (Baseline, Ambiguous, and Adversarial test cases):
```bash
python run_evals.py
```

### 💻 Running Locally (Without Docker)
While Docker is the intended deployment mechanism for this assessment, you can run the application directly on your host machine:

1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Start the FastAPI server:
   ```bash
   uvicorn app.api.main:app --reload
   ```
*(Note: Running without Docker requires you to have a local instance of PostgreSQL running to fully test the database-dependent tools).*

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

## ⚠️ Known Limitations & Honest Assessment

- **Infinite Loops & Tool Hallucination**: As seen during evaluation stress testing, if the Orchestrator does not fully understand a tool's required JSON schema, it will repeatedly pass malformed arguments. While we implemented a hardcoded `max_turns=15` abort limit to prevent infinite runaway, the model will occasionally waste tokens looping between the `Critique` agent and a failed tool when confused.
- **Compression Degradation**: The `CompressionAgent` simulates LLM summarization. Heavy lossy compression on deeply nuanced conversational threads will eventually cause context drift, causing later agents to forget early user constraints.
- **RAG Stubbing**: Currently, the vector database injection is simulated. Real multi-hop retrieval across millions of vectors requires scaling the PostgreSQL instance with `pgvector` indexing.

## 🔄 Self-Improving Loop

- **What it DOES**: It strictly filters eval runs for scores < 0.8. It correctly isolates the failing agent and proposes a rewrite with a generated diff. It isolates re-evaluation to ONLY previously failed cases.
- **What it DOES NOT do**: It does NOT automatically push code to production or apply the prompt rewrite automatically. It strictly relies on a human approval endpoint (`/api/prompts/approve`) to prevent catastrophic prompt drift and misalignment.

## 🔮 What I Would Build Next

1. **LangGraph Migration**: While I built a custom python loop to explicitly demonstrate deep understanding of state routing and failure modes, migrating this architecture to `LangGraph` would provide better visual observability via LangSmith.
2. **Streaming AST Parsing**: Currently, SSE simulates token streams. I would implement an Abstract Syntax Tree parser to stream partial JSON structures natively from Groq so the frontend can render incomplete reasoning steps live.
3. **Dedicated Vector Store**: Migrate the RAG implementation into `pgvector` within the existing Postgres container for true multi-hop cosine similarity checks.
