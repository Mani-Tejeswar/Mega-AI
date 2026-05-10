from app.models.state import SharedContext, AgentMessage, ToolCallLog
from app.core.context import ContextManager
from app.core.compression import CompressionAgent
from app.agents.sub_agents import DecompositionAgent, RAGAgent, CritiqueAgent, SynthesisAgent
from app.tools.sandbox import CodeSandboxTool
from app.tools.web_search import WebSearchStubTool
from app.tools.db_lookup import DatabaseLookupTool
from app.tools.self_reflection import SelfReflectionTool
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any

class RoutingDecision(BaseModel):
    next_action: str = Field(description="Must be one of: 'agent', 'tool', 'finish'")
    target_name: Optional[str] = Field(description="Name of agent (decomposition, rag, critique, synthesis) or tool (code_sandbox, web_search, db_lookup, self_reflection)")
    tool_inputs: Optional[Dict[str, Any]] = Field(description="Inputs for the tool if next_action is 'tool'")
    budget_allocation: int = Field(description="Tokens to allocate for the next step")
    justification: str = Field(description="Structured reasoning for WHY you made this routing decision")

class Orchestrator:
    def __init__(self):
        self.llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
        self.compression_agent = CompressionAgent()
        
        self.agents = {
            "decomposition": DecompositionAgent(),
            "rag": RAGAgent(),
            "critique": CritiqueAgent(),
            "synthesis": SynthesisAgent()
        }
        self.tools = {
            "code_sandbox": CodeSandboxTool(),
            "web_search": WebSearchStubTool(),
            "db_lookup": DatabaseLookupTool(),
            "self_reflection": SelfReflectionTool()
        }
        
    def get_routing_decision(self, context: SharedContext) -> RoutingDecision:
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are the Master Orchestrator. 
            You dynamically route execution to sub-agents or tools based on the context.
            Available Agents: decomposition, rag, critique, synthesis.
            Available Tools: 
            - code_sandbox (requires input: 'code' as string)
            - web_search (requires input: 'query' as string)
            - db_lookup (requires input: 'sql_query' as string)
            - self_reflection (requires input: 'agent_name' and 'context_history')
            Decide the next step to fulfill the user's original query.
            If the query is fully answered and verified by critique, choose 'finish'."""),
            ("user", "Original Query: {query}\n\nRecent Context:\n{history}\n\nRemaining Budget: {budget}")
        ])
        
        # Build a compressed string of recent history for the orchestrator to decide
        history_lines = []
        for msg in context.messages[-5:]:
            history_lines.append(f"[Agent {msg.agent_name}]: {msg.content[:200]}...")
        for tool in context.tool_logs[-3:]:
            history_lines.append(f"[Tool {tool.tool_name}]: Status={tool.status}")
            
        history_str = "\n".join(history_lines)
        
        structured_llm = self.llm.with_structured_output(RoutingDecision)
        chain = prompt | structured_llm
        
        return chain.invoke({
            "query": context.original_query,
            "history": history_str,
            "budget": context.current_budget
        })

    def run(self, query: str) -> str:
        # 1. Initialize Context
        context = SharedContext(original_query=query, current_budget=8000)
        context_manager = ContextManager(context)
        
        turns = 0
        while turns < 15:
            turns += 1
            
            # 2. Get Decision
            decision = self.get_routing_decision(context)
            print(f"\n[TURN {turns}] Orchestrator routes to: {decision.target_name}")
            print(f"Reason: {decision.justification}")
            
            if decision.next_action == "finish":
                return context.messages[-1].content if context.messages else "Done."
                
            # 3. Route to Agent
            if decision.next_action == "agent" and decision.target_name in self.agents:
                # Check Budget First
                if not context_manager.declare_budget(decision.target_name, decision.budget_allocation):
                    print("Budget exceeded! Running Compression Agent...")
                    self.compression_agent.compress(context)
                
                output = self.agents[decision.target_name].execute(context)
                estimated_tokens = len(output) // 4
                context_manager.commit_agent_output(decision.target_name, output, estimated_tokens)
                
            # 4. Route to Tool (With EXPLICIT Failure Contracts and Retries)
            elif decision.next_action == "tool" and decision.target_name in self.tools:
                tool = self.tools[decision.target_name]
                inputs = decision.tool_inputs or {}
                
                retry_count = 0
                tool_success = False
                
                while retry_count <= 2 and not tool_success:
                    result, latency = tool.execute(**inputs)
                    
                    log = ToolCallLog(
                        tool_name=decision.target_name,
                        input_data=inputs,
                        output_data=result.data or result.error_message,
                        status=result.status,
                        latency_ms=latency * 1000,
                        retry_count=retry_count
                    )
                    
                    if result.status == "success":
                        tool_success = True
                        log.accepted = True
                        context.tool_logs.append(log)
                    else:
                        print(f"  [Tool Failed] {result.status}: {result.error_message}")
                        log.accepted = False
                        context.tool_logs.append(log)
                        
                        # EXPLICIT FALLBACK LOGIC (Not in prompt!)
                        if result.status == "timeout":
                            print("  -> explicit fallback: retrying with simplified inputs")
                            inputs = {k: v[:len(v)//2] if isinstance(v, str) else v for k, v in inputs.items()}
                        elif result.status == "empty":
                            print("  -> explicit fallback: relaxing constraints")
                            if "query" in inputs: inputs["query"] = "general " + inputs["query"]
                        elif result.status == "malformed":
                            print("  -> explicit fallback: aborting retries for malformed input")
                            break
                            
                    retry_count += 1
                    
        return "Max turns reached."
