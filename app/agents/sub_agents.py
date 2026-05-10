from app.agents.base import BaseAgent
from app.models.state import SharedContext
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from typing import List

# ==========================================
# 1. DECOMPOSITION AGENT
# ==========================================
class SubTask(BaseModel):
    task_id: int
    description: str
    dependencies: List[int] = Field(description="List of task_ids that must be completed before this one")

class DecompositionOutput(BaseModel):
    tasks: List[SubTask]

class DecompositionAgent(BaseAgent):
    def execute(self, context: SharedContext) -> str:
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are a Decomposition Agent. Break the user query into typed sub-tasks with explicit dependency graphs. Dependent tasks must not execute until dependencies resolve. Output valid JSON."),
            ("user", "{query}")
        ])
        
        # Binds the LLM to output our exact Pydantic schema
        structured_llm = self.llm.with_structured_output(DecompositionOutput)
        chain = prompt | structured_llm
        
        result = chain.invoke({"query": context.original_query})
        return result.model_dump_json()

# ==========================================
# 2. RAG AGENT
# ==========================================
class RAGAgent(BaseAgent):
    def execute(self, context: SharedContext) -> str:
        # Prompt enforces the multi-hop and citation requirements
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a RAG Agent. You perform multi-hop reasoning.
            You will be provided with retrieved context chunks. 
            You MUST cite which chunk contributed to which part of your answer using the format [Chunk ID].
            Example: 'The sky is blue [Chunk 1], because of Rayleigh scattering [Chunk 2].'"""),
            ("user", "Query: {query}\n\nContext History:\n{context_history}")
        ])
        
        chain = prompt | self.llm
        history_str = "\n".join([m.content for m in context.messages])
        result = chain.invoke({"query": context.original_query, "context_history": history_str})
        
        return result.content

# ==========================================
# 3. CRITIQUE AGENT
# ==========================================
class ClaimCritique(BaseModel):
    claim_span: str = Field(description="The exact span of text you are critiquing")
    confidence_score: float = Field(description="Score from 0.0 to 1.0")
    disagreement_flag: bool = Field(description="True if you disagree with this claim")
    reasoning: str

class CritiqueOutput(BaseModel):
    critiques: List[ClaimCritique]

class CritiqueAgent(BaseAgent):
    def execute(self, context: SharedContext) -> str:
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You review the output of other agents. Assign a structured confidence score per claim. Flag specific spans of text you disagree with. Do NOT critique the output as a whole, only specific spans."),
            ("user", "Recent Agent History to critique:\n{history}")
        ])
        
        structured_llm = self.llm.with_structured_output(CritiqueOutput)
        chain = prompt | structured_llm
        
        # Grab the last message to critique
        last_msg = context.messages[-1].content if context.messages else ""
        # If there's nothing to critique, return empty JSON
        if not last_msg:
            return '{"critiques": []}'
            
        result = chain.invoke({"history": last_msg})
        return result.model_dump_json()

# ==========================================
# 4. SYNTHESIS AGENT
# ==========================================
class SynthesisAgent(BaseAgent):
    def execute(self, context: SharedContext) -> str:
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are the Synthesis Agent. Merge outputs from all sub-agents.
            Resolve any contradictions flagged by the Critique Agent.
            Produce a final answer with a provenance map linking each sentence to its source agent/chunk.
            Format: Sentence. [Source: AgentName]"""),
            ("user", "Query: {query}\n\nAgent Context History:\n{history}")
        ])
        
        chain = prompt | self.llm
        history_str = "\n".join([f"[{m.agent_name}]: {m.content}" for m in context.messages])
        result = chain.invoke({"query": context.original_query, "history": history_str})
        
        return result.content
