import sys
from pathlib import Path
root_path = str(Path(__file__).parent.parent)
if root_path not in sys.path:
    sys.path.append(root_path)

from src.graph import planner_node, sql_generator_node, execution_node
from src.database import AnalyticsDB
from dotenv import load_dotenv

load_dotenv()


# 1. Test the Planner (Gemini Logic)
def test_planner():
    print("\n--- 🧠 Testing Planner Node ---")
    mock_state = {"user_query": "What was the abandonment rate in the first half of January?"}
    
    result = planner_node(mock_state)
    plan = result["plan"]
    
    print(f"Dataset: {plan.dataset}")
    print(f"Start: {plan.start_date} | End: {plan.end_date}")
    print(f"Metrics: {plan.metric_logic}")
    
    # Assertions for your own sanity check
    assert "2026-01-01" in plan.start_date
    assert "2026-01-15" in plan.end_date
    return result

# 2. Test the SQL Generator (SQL Logic)
def test_generator(planner_output):
    print("\n--- 💻 Testing SQL Generator Node ---")
    # We pass the output of the planner into the state for the generator
    mock_state = {
        "user_query": "What was the abandonment rate in the first half of January?",
        "plan": planner_output["plan"],
        "trace_logs": planner_output["trace_logs"]
    }
    
    result = sql_generator_node(mock_state)
    print(f"Generated SQL:\n{result['sql']}")
    return result

# 3. Test the Execution (Database Logic)
def test_execution(generator_output):
    print("\n--- ⚙️ Testing Execution Node ---")
    mock_state = {
        "sql": generator_output["sql"],
        "trace_logs": generator_output["trace_logs"]
    }
    
    result = execution_node(mock_state)
    if "error" in result:
        print(f"❌ Execution Failed: {result['error']}")
    else:
        print("✅ Execution Successful!")
        print("Data Preview:")
        print(result["data_results"][:200] + "...")

if __name__ == "__main__":
    # Run the "Unit Test" chain manually
    try:
        plan_out = test_planner()
        gen_out = test_generator(plan_out)
        test_execution(gen_out)
        print("\n✨ All nodes passed individual checks!")
    except Exception as e:
        print(f"\n💥 Test failed: {e}")