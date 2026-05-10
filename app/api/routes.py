from fastapi import APIRouter, HTTPException, BackgroundTasks
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel
import asyncio
from typing import Dict, Any
import uuid

router = APIRouter()

class QueryRequest(BaseModel):
    query: str

@router.post("/query")
async def submit_query(request: QueryRequest):
    """Submit a query and receive a streaming SSE response with real-time agent activity."""
    job_id = str(uuid.uuid4())
    
    # In full production, this generator hooks into the Orchestrator's execution loop.
    # We yield structured events so the client UI can parse tokens, agent state, and budget separately.
    async def event_generator():
        yield {"event": "status", "data": f"Job {job_id} started."}
        
        # 1. Stream: Which agent is currently writing
        yield {"event": "agent_activity", "data": "Current Agent: decomposition"}
        
        # 2. Stream: Current context budget remaining
        yield {"event": "budget_update", "data": "Remaining Budget: 8000 tokens"}
        
        # 3. Stream: Token by token output
        sample_output = "Breaking down the query into sub-tasks to build the dependency graph..."
        for word in sample_output.split():
            yield {"event": "token", "data": word + " "}
            await asyncio.sleep(0.1) # Simulating LLM generation latency
            
        # 4. Stream: Tool calls in flight
        yield {"event": "tool_call", "data": "In-flight tool: web_search (Waiting for response...)"}
        await asyncio.sleep(0.5)
        
        yield {"event": "complete", "data": "Pipeline execution finished."}

    # EventSourceResponse handles formatting this generator into the proper SSE text/event-stream HTTP protocol.
    return EventSourceResponse(event_generator())

@router.get("/traces/{job_id}")
async def get_trace(job_id: str):
    """Retrieve the full execution trace for a completed job by job ID."""
    # TODO: Phase 7/8 - Fetch exact sequence of agent decisions from PostgreSQL
    return {
        "job_id": job_id,
        "status": "completed",
        "trace": [
            {"turn": 1, "agent": "orchestrator", "decision": "call decomposition", "budget": 8000},
            {"turn": 2, "tool": "web_search", "status": "success", "latency_ms": 450}
        ]
    }

@router.get("/evals/latest")
async def get_latest_eval():
    """Retrieve the latest eval run summary broken down by category and dimension."""
    # TODO: Phase 7 - Fetch scoring from DB
    return {"status": "success", "data": "Eval summary dashboard data."}

@router.post("/prompts/approve")
async def approve_prompt_rewrite(approval: Dict[str, Any]):
    """Submit a human approval or rejection for a pending prompt rewrite."""
    # TODO: Phase 8 - Update Meta-Agent proposals in DB
    return {"status": "success", "message": "Prompt rewrite accepted. Delta logged."}

@router.post("/evals/re-eval")
async def trigger_reeval():
    """Trigger a targeted re-eval on previously failed cases using the latest approved prompts."""
    # TODO: Phase 8 - Trigger Celery background worker
    return {"status": "processing", "message": "Targeted re-evaluation started."}
