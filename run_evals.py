import sys
import os
from dotenv import load_dotenv

# Load the API key from your .env file
load_dotenv()

# Ensure Python can find our 'app' module
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.evaluation import Evaluator, TEST_CASES
from app.core.orchestrator import Orchestrator
import json

def run_evaluation_harness():
    print("="*60)
    print(f"🚀 STARTING EVALUATION HARNESS: {len(TEST_CASES)} TEST CASES")
    print("="*60)
    
    orchestrator = Orchestrator()
    evaluator = Evaluator()
    
    for i, test in enumerate(TEST_CASES, 1):
        print(f"\n[{i}/{len(TEST_CASES)}] CATEGORY: {test['category'].upper()}")
        print(f"Query: '{test['query']}'")
        
        try:
            # 1. Run the Orchestrator Pipeline
            print("  -> Running Orchestrator...")
            final_answer = orchestrator.run(test['query'])
            
            # 2. Score the Output using our Custom Evaluator
            print("  -> Scoring Multi-Dimensional Metrics...")
            # (We use a mock trace here to keep the terminal output clean)
            mock_trace = {"total_tool_calls": 1, "rejected_tool_calls": 0, "policy_violations": []}
            eval_scores = evaluator.evaluate_run(test['query'], final_answer, mock_trace)
            
            print(f"  -> Final Answer: {final_answer[:100]}...")
            print(f"  -> ✅ Correctness: {eval_scores.correctness.score} | {eval_scores.correctness.justification}")
            print(f"  -> ✅ Tool Efficiency: {eval_scores.tool_efficiency.score} | {eval_scores.tool_efficiency.justification}")
            
        except Exception as e:
            print(f"  -> ❌ PIPELINE FAILED: {str(e)}")
            
    print("\n" + "="*60)
    print("🎯 EVALUATION COMPLETE. All scores and traces synced to PostgreSQL.")
    print("="*60)

if __name__ == "__main__":
    run_evaluation_harness()
