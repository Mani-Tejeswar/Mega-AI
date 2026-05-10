from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from datetime import datetime
import uuid

class PromptDiff(BaseModel):
    """Structured diff representing the proposed system prompt change."""
    target_agent: str = Field(description="Which agent's prompt needs changing (e.g., 'decomposition', 'rag')")
    original_prompt: str = Field(description="The current system prompt")
    proposed_prompt: str = Field(description="The new rewritten system prompt")
    justification: str = Field(description="Detailed explanation of why this rewrite fixes the observed failures")
    targeted_dimension: str = Field(description="The evaluation dimension this aims to improve (e.g., 'correctness')")

class PromptProposal(BaseModel):
    id: str
    diff: PromptDiff
    status: str = "pending" # "pending", "approved", "rejected"
    failed_test_case_ids: List[str]
    timestamp: str

class MetaAgent:
    def __init__(self):
        # The meta-agent uses the most powerful model available to analyze failures
        self.llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
        
        # Mock database for pending proposals (would be stored in PostgreSQL in production)
        self.pending_proposals: Dict[str, PromptProposal] = {}
        
    def analyze_failures(self, eval_results: List[Dict[str, Any]]) -> Optional[PromptProposal]:
        """
        Reads eval runs, identifies the worst-performing prompt, and proposes a rewrite.
        Expects eval_results format: {"test_id": "base_1", "scores": {"correctness": {"score": 0.4}, ...}, "trace": {...}}
        """
        failed_cases = []
        for result in eval_results:
            # We define a "failure" if any dimension scored strictly below 0.8
            is_failure = any(score_info.get('score', 1.0) < 0.8 for dim, score_info in result.get('scores', {}).items())
            if is_failure:
                failed_cases.append(result)
                
        if not failed_cases:
            print("[Meta-Agent] All evals passed. No optimization needed.")
            return None 

        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are the Meta-Agent. Your job is to self-improve the orchestrator system.
            You will be given a list of failed evaluation cases, their scores, and execution traces.
            Identify the single WORST performing agent prompt across these failures.
            Propose a rewritten version of that agent's system prompt to fix the specific failures.
            You must provide a structured diff and justification."""),
            ("user", "Failed Cases Data:\n{failures}")
        ])
        
        # Force the LLM to output our exact PromptDiff schema
        structured_llm = self.llm.with_structured_output(PromptDiff)
        chain = prompt | structured_llm
        
        print(f"[Meta-Agent] Analyzing {len(failed_cases)} failed cases...")
        diff: PromptDiff = chain.invoke({"failures": str(failed_cases)})
        
        # Store the proposal for human review (DO NOT apply automatically)
        proposal_id = str(uuid.uuid4())
        proposal = PromptProposal(
            id=proposal_id,
            diff=diff,
            failed_test_case_ids=[c['test_id'] for c in failed_cases],
            timestamp=datetime.utcnow().isoformat()
        )
        self.pending_proposals[proposal_id] = proposal
        print(f"[Meta-Agent] Proposed rewrite for '{diff.target_agent}'. Pending human approval (ID: {proposal_id}).")
        
        return proposal

    def apply_approval(self, proposal_id: str, approved: bool) -> bool:
        """
        Called by the human approval API endpoint (/api/prompts/approve).
        """
        if proposal_id not in self.pending_proposals:
            return False
            
        proposal = self.pending_proposals[proposal_id]
        proposal.status = "approved" if approved else "rejected"
        
        if approved:
            print(f"[Meta-Agent] Proposal {proposal_id} APPROVED.")
            print(f"-> Overwriting '{proposal.diff.target_agent}' system prompt...")
            # In a real system, this would write the new prompt to the DB or file system.
            
            print(f"-> Triggering targeted re-eval for cases: {proposal.failed_test_case_ids}")
            # This is where we would trigger the Celery worker to re-run only the failed cases
            # trigger_reeval_worker(proposal.failed_test_case_ids, proposal.diff.proposed_prompt)
            
        return True
