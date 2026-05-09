# app/models/state.py
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime

class ToolCallLog(BaseModel):
    tool_name: str
    input_data: Dict[str, Any]
    output_data: Optional[Any] = None
    latency_ms: Optional[float] = None
    status: str # "success", "failed", "timeout"
    retry_count: int = 0
    accepted: bool = False

class AgentMessage(BaseModel):
    agent_name: str
    content: str
    tokens_used: int
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class SharedContext(BaseModel):
    original_query: str
    current_budget: int = 8000  # Example starting budget
    messages: List[AgentMessage] = []
    tool_logs: List[ToolCallLog] = []
    is_resolved: bool = False
    final_answer: Optional[str] = None
    
    def add_message(self, message: AgentMessage):
        """Helper to append a message and decrement the budget"""
        self.messages.append(message)
        self.current_budget -= message.tokens_used
