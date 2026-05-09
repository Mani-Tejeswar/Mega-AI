# app/agents/compression.py
from app.models.state import SharedContext
import json

class CompressionAgent:
    """
    Summarizes older context when the token budget is exceeded.
    Enforces the 'lossless vs lossy' requirement.
    """
    
    def compress(self, context: SharedContext) -> int:
        """
        Compresses the message history in place to free up budget.
        Returns the number of tokens saved.
        """
        tokens_saved = 0
        
        for msg in context.messages:
            # 1. Determine if it's structured data (lossless)
            is_structured = False
            try:
                json.loads(msg.content)
                is_structured = True
            except ValueError:
                pass
            
            # Also treat citations and scores as lossless
            if "CITATION:" in msg.content or "SCORE:" in msg.content:
                is_structured = True

            # 2. Compress based on type
            if is_structured:
                pass # Lossless retention (do nothing)
            else:
                # Lossy compression (Simulating an LLM summarization call)
                original_len = len(msg.content)
                
                # If it's already short, skip it
                if original_len < 100:
                    continue
                    
                summarized_content = f"[Summarized]: {msg.content[:50]}..."
                
                # Estimate new token count (roughly chars / 4)
                new_tokens = max(1, len(summarized_content) // 4)
                tokens_saved += (msg.tokens_used - new_tokens)
                
                # Update the message in-place
                msg.content = summarized_content
                msg.tokens_used = new_tokens

        # Give the saved tokens back to the budget
        context.current_budget += tokens_saved
        return tokens_saved
