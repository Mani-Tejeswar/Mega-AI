from abc import ABC, abstractmethod
from app.models.state import SharedContext
from langchain_groq import ChatGroq
import os

class BaseAgent(ABC):
    def __init__(self):
        # We use Llama3-70b via Groq. It's free and insanely fast.
        self.llm = ChatGroq(
            model="llama-3.1-8b-instant", 
            temperature=0, 
            # It will automatically look for GROQ_API_KEY in environment variables
        )

    @abstractmethod
    def execute(self, context: SharedContext) -> str:
        """Runs the agent and returns its text output/decision"""
        pass
