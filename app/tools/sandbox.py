# app/tools/sandbox.py
import subprocess
from app.tools.base import BaseTool, ToolResult

class CodeSandboxTool(BaseTool):
    name = "code_sandbox"
    description = "Runs Python snippets and returns stdout, stderr, and exit code."
    
    def validate_input(self, kwargs):
        # Contract: Must contain 'code' and it must be a string
        return "code" in kwargs and isinstance(kwargs["code"], str)

    def _run(self, **kwargs):
        code = kwargs["code"]
        try:
            # Runs code in a separate process. The 5.0s timeout satisfies the Timeout contract.
            process = subprocess.run(
                ['python', '-c', code],
                capture_output=True,
                text=True,
                timeout=5.0 
            )
            return {
                "stdout": process.stdout,
                "stderr": process.stderr,
                "exit_code": process.returncode
            }
        except subprocess.TimeoutExpired:
            # Handled gracefully by the BaseTool wrapper
            raise TimeoutError("Code execution exceeded 5 seconds.")
