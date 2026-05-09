# app/tools/web_search.py
from app.tools.base import BaseTool

class WebSearchStubTool(BaseTool):
    name = "web_search"
    description = "Searches the web and returns structured results with URLs and relevance scores."

    def validate_input(self, kwargs):
        return "query" in kwargs and isinstance(kwargs["query"], str)

    def _run(self, **kwargs):
        query = kwargs["query"]
        
        # Artificial triggers to test our Orchestrator's error handling later
        if "timeout" in query.lower():
            raise TimeoutError("Simulated API timeout")
        if "empty" in query.lower():
            return [] # Triggers the 'empty' contract in BaseTool
            
        return [
            {"url": "https://example.com/1", "snippet": f"Top result for {query}", "score": 0.95},
            {"url": "https://example.com/2", "snippet": "Secondary related information", "score": 0.80}
        ]
