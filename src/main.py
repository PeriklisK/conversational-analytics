import os
import json
from src.llm import ModelProvider
from src.database import AnalyticsDB  
from src.graph import planner_node, sql_generator_node, QueryPlan


from src.graph import agent_executor

# png_data = agent_executor.get_graph().draw_mermaid_png()
# with open("graph_structure.png", "wb") as f:
#     f.write(png_data)

# mock_state = {"user_query": "What was the abandonment rate in the first half of January?"}    
# result = planner_node(mock_state)
# plan = result["plan"]
# print(plan)


# mock_plan = QueryPlan(
#         dataset="group_queues",
#         start_date="2026-01-01",
#         end_date="2026-01-07",
#         business_hours_only=True,
#         metric_logic="Average Abandonment Rate (Abandoned / Offered)"
#     )

#     # 2. Construct the Mock State
# mock_state = {
#     "user_query": "What was the abandonment rate for group queues in the first week of Jan during business hours?",
#     "plan": mock_plan,
#     "trace_logs": ["📍 Mock Planner: Generated plan for group_queues"]
# }
# result = sql_generator_node(mock_state)

# print("\n--- [ GENERATED SQL ] ---")
# print(result["sql"])
# print("-------------------------\n")


q = """ SELECT 
        SUM("In Abnd") * 0.2 AS "In Abnd Increase",
        SUM("In") AS "Total Inbound Calls",
        SUM("In Ans") AS "Total Answered Calls",
        SUM("In Abnd") AS "Total Abandoned Calls",
        SUM("In Ans") / NULLIF(SUM("In"), 0) AS "Current Service Level"
    FROM 
        agents
    WHERE 
        "timestamp" >= '2026-01-01' AND "timestamp" < '2026-02-01'
        AND date_part('hour', "timestamp") BETWEEN 8 AND 18
"""
db = AnalyticsDB(data_dir="data")
results_df = db.query(q)
print(results_df)

# Initialize Gemini
# model_factory = ModelProvider()
# model = model_factory.get_model()
# response = model.invoke("Hi")
# print(response)