# app/core/context.py
from app.models.state import SharedContext, AgentMessage

class ContextManager:
    def __init__(self, state: SharedContext):
        self.state = state
        self.policy_violations = []

    def check_remaining_budget(self) -> int:
        """Agents call this method to see how much context room they have left."""
        return self.state.current_budget

    def declare_budget(self, agent_name: str, required_tokens: int) -> bool:
        """
        Agent declares required budget before execution.
        If required exceeds remaining, returns False (signaling orchestrator to run Compression).
        """
        if required_tokens > self.state.current_budget:
            return False
        return True

    def commit_agent_output(self, agent_name: str, output_text: str, token_count: int):
        """
        Commits an agent's message.
        If the agent ignored constraints and overflowed, we catch the violation.
        """
        if token_count > self.state.current_budget:
             # Policy Violation! The prompt requires this to be caught and logged.
             violation = f"POLICY VIOLATION: {agent_name} consumed {token_count} tokens, but only {self.state.current_budget} were available."
             self.policy_violations.append(violation)
             
        message = AgentMessage(
            agent_name=agent_name,
            content=output_text,
            tokens_used=token_count
        )
        self.state.add_message(message)
