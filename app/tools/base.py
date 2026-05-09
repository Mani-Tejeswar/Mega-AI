# app/tools/base.py
import time
from typing import Any, Dict, Tuple
from abc import ABC, abstractmethod

class ToolResult:
    """Standardized output for every tool call to satisfy the failure contract."""
    def __init__(self, data: Any, status: str, error_message: str = None):
        # status must be: "success", "timeout", "empty", or "malformed"
        self.data = data
        self.status = status 
        self.error_message = error_message

    def to_dict(self):
        return {
            "data": self.data,
            "status": self.status,
            "error": self.error_message
        }

class BaseTool(ABC):
    name: str
    description: str

    @abstractmethod
    def _run(self, **kwargs) -> Any:
        """The actual tool logic goes here."""
        pass

    def validate_input(self, kwargs: Dict[str, Any]) -> bool:
        """Override this to provide specific validation logic."""
        return True

    def execute(self, **kwargs) -> Tuple[ToolResult, float]:
        """
        Wraps tool execution. Enforces the strict contract for timeouts, 
        malformed inputs, and empty results. Returns (Result, Latency).
        """
        start_time = time.time()
        try:
            # 1. Contract: Malformed Input
            if not self.validate_input(kwargs):
                latency = time.time() - start_time
                return ToolResult(None, "malformed", "Invalid or malformed input parameters"), latency

            # 2. Execute
            result = self._run(**kwargs)
            latency = time.time() - start_time
            
            # 3. Contract: Empty Results
            if not result or (isinstance(result, list) and len(result) == 0):
                 return ToolResult(None, "empty", "Tool executed successfully but returned no results"), latency
                 
            return ToolResult(result, "success"), latency
            
        except TimeoutError:
            latency = time.time() - start_time
            return ToolResult(None, "timeout", "Tool execution timed out"), latency
        except Exception as e:
            latency = time.time() - start_time
            return ToolResult(None, "malformed", f"Tool execution failed: {str(e)}"), latency
