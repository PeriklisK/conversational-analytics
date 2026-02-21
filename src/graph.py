import os
from typing import TypedDict, Optional, List
from langgraph.graph import StateGraph, END
# from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from src.database import AnalyticsDB
from src.llm import ModelProvider

# 1. Define the Structured Output for the Planner
class QueryPlan(BaseModel):
    dataset: str = Field(description="Must be 'estate', 'queue', or 'agent'")
    start_date: str = Field(description="Start date in YYYY-MM-DD format")
    end_date: str = Field(description="End date in YYYY-MM-DD format")
    business_hours_only: bool = Field(description="True if filtering for 08:00-18:00")
    metric_logic: str = Field(description="Briefly describe the math (e.g., Abandonment Rate)")

# 2. Define the State
class AgentState(TypedDict):
    user_query: str
    plan: Optional[QueryPlan]
    sql: Optional[str]
    data_results: Optional[str]
    final_response: Optional[str]
    error: Optional[str]
    trace_logs: List[str]

# 3. Initialize Components
# llm = ChatOpenAI(model="gpt-4o", temperature=0)
model_factory = ModelProvider(provider="openai")
llm = model_factory.get_model()
db = AnalyticsDB(data_dir="data")

# --- NODE 1: PLANNER ---
def planner_node(state: AgentState):
    """Parses intent and normalizes time relative to Jan 31, 2026."""
    structured_llm = llm.with_structured_output(QueryPlan)
    prompt = f"""
    Today is Jan 31, 2026. 
    User Query: {state['user_query']}
    
    Available datasets: 'estate', 'group_queues', 'agents'.

    TASK: Identify the required dataset and the FULL time range needed to answer the query.
    
    STRATEGY FOR COMPARISONS:
    - If the user asks to compare two periods (e.g., 'this week vs last week' or 'start of month vs end of month'), you MUST set the start_date to the beginning of the EARLIEST period and the end_date to the end of the LATEST period.
    - Example: "Compare first half of Jan to second half" -> start_date: 2026-01-01, end_date: 2026-01-31.
    
    Output a JSON object with:
    - dataset: (must be one of the available datasets)
    - start_date: YYYY-MM-DD
    - end_date: YYYY-MM-DD
    - business_hours_only: boolean
    - metric_logic: brief description of what to calculate
    """
    plan = structured_llm.invoke(prompt)
    log = f"Planner: Targeted '{plan.dataset}' from {plan.start_date} to {plan.end_date}."
    return {"plan": plan, "trace_logs": [log]}

# --- NODE 2: SQL GENERATOR ---
def sql_generator_node(state: AgentState):
    with open("data/data_dict.txt", "r", encoding="utf-8") as f:
        data_dict = f.read()

    plan = state['plan']

    actual_columns = db.con.execute(f"PRAGMA table_info('{plan.dataset}')").df()['name'].tolist()
    col_list_str = ", ".join([f'"{c}"' for c in actual_columns])

    prompt = f"""
    You are a DuckDB expert. Write a SELECT statement to answer the user's question.
    
    ### USER QUESTION:
    "{state['user_query']}"

    ### PHYSICAL DATABASE SCHEMA (TRUTH):
    The table '{plan.dataset}' ONLY contains these literal columns:
    {col_list_str}

    ### DATA DICTIONARY:
    {data_dict}
    
    ### QUERY PARAMETERS:
    - Table Name: {plan.dataset}
    - Date Range: {plan.start_date} to {plan.end_date}
    - Business Hours Only (08:00-18:00): {plan.business_hours_only}
    - Metric Logic: {plan.metric_logic}
    
    ### RULES:
    1. ONLY use column names found in the DATA DICTIONARY above. 
    2. ALWAYS wrap column names in double quotes (e.g., "In", "In Ans").
    3. Use the 'timestamp' column for all time filtering.
    4. If business_hours_only is True, add: AND date_part('hour', timestamp) BETWEEN 8 AND 18
    5. Ensure the query is valid DuckDB SQL.
    6. Return ONLY the SQL query. No backticks, no markdown, no explanation.

    ### AGGREGATION LOGIC:
    1. For VOLUME & DURATION: Use SUM(). (e.g., "In", "In Ans", "Tot Tlk"). 
       Each row is 1 hour; to get the total for a day, you must SUM these values.
    2. For CAPACITY/ACTIVITY: Use COUNT() or DISTINCT. 
       Use COUNT(*) if the user specifically asks for the "number of hours," "intervals," or "shifts."
    3. For RATIOS: Always use SUM(numerator) / NULLIF(SUM(denominator), 0) to maintain weighted accuracy across different hours.
    4. For "Average" columns (e.g., "Avg Tlk", "Avg Wait"):
       - To get a true average over time, use: SUM("Tot Tlk (Seconds Value)") / NULLIF(SUM("In Ans"), 0)
       - If you must use the "Avg" column directly, use AVG("Avg Tlk (Seconds Value)").
    """
    sql_response = llm.invoke(prompt).content.strip().replace("```sql", "").replace("```", "")
    log = f"💻 SQL Generator: Created query for {plan.dataset}."
    return {"sql": sql_response, "trace_logs": state['trace_logs'] + [log]}

# --- NODE 3: EXECUTOR ---
def execution_node(state: AgentState):
    """Runs the SQL against our in-memory DuckDB."""
    try:
        df = db.query(state['sql'])
        if df.empty:
            return {"data_results": "No data found for this period.", "error": "Empty set"}
        return {"data_results": df.to_string(), "trace_logs": state['trace_logs'] + ["⚙️ Executor: Query successful."]}
    except Exception as e:
        return {"error": str(e), "trace_logs": state['trace_logs'] + [f"❌ Error: {str(e)}"]}

# --- NODE 4: SYNTHESIZER ---
def synthesizer_node(state: AgentState):
    """Formats the final answer for the user."""
    prompt = f"""
    User Query: {state['user_query']}
    Data: {state['data_results']}
    SQL: {state['sql']}
    
    Summarize the findings clearly. Mention the specific date range used.
    """
    response = llm.invoke(prompt).content
    return {"final_response": response}

# 4. Define the Graph Logic
workflow = StateGraph(AgentState)

workflow.add_node("planner", planner_node)
workflow.add_node("generator", sql_generator_node)
workflow.add_node("executor", execution_node)
workflow.add_node("synthesizer", synthesizer_node)

workflow.set_entry_point("planner")
workflow.add_edge("planner", "generator")
workflow.add_edge("generator", "executor")

# Conditional Edge: If SQL fails, go to end; otherwise synthesize
workflow.add_conditional_edges(
    "executor",
    lambda x: "synthesizer" if not x.get("error") else END
)
workflow.add_edge("synthesizer", END)

# Compile
agent_executor = workflow.compile()