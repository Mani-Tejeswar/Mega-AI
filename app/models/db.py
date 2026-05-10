# app/models/db.py
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import declarative_base
from datetime import datetime

Base = declarative_base()

class ExecutionTrace(Base):
    """Stores the overarching Job ID and final output"""
    __tablename__ = 'execution_traces'
    
    id = Column(String, primary_key=True, index=True) # The Job ID
    query = Column(String, nullable=False)
    final_output = Column(String, nullable=True)
    total_tokens = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
class AgentLog(Base):
    """Stores the specific trace logs required by the problem statement"""
    __tablename__ = 'agent_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    trace_id = Column(String, ForeignKey('execution_traces.id'))
    timestamp = Column(DateTime, default=datetime.utcnow)
    agent_id = Column(String, nullable=False)
    event_type = Column(String, nullable=False) # e.g., "tool_call", "routing_decision"
    input_hash = Column(String)
    output_hash = Column(String)
    latency = Column(Float)
    token_count = Column(Integer)
    policy_violations = Column(String, nullable=True) # JSON string of violations

class EvalRun(Base):
    """Stores every eval run for full reproducibility and diff-ability as required."""
    __tablename__ = 'eval_runs'
    
    id = Column(String, primary_key=True, index=True) 
    test_case_id = Column(String, nullable=False)
    query = Column(String, nullable=False)
    prompt_used = Column(String, nullable=False)
    outputs_received = Column(String, nullable=False)
    scores = Column(JSON, nullable=False) # Stores our 6 custom dimensions
    timestamp = Column(DateTime, default=datetime.utcnow)
