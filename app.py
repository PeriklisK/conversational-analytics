import streamlit as st
import pandas as pd
from src.graph import agent_executor
from src.database import AnalyticsDB

# 1. Page Configuration
st.set_page_config(
    page_title="Contact Centre AI Analytics",
    page_icon="📞",
    layout="wide"
)

# Initialize Database
if "db" not in st.session_state:
    st.session_state.db = AnalyticsDB(data_dir="data")

# 2. Sidebar: Traceability
with st.sidebar:
    st.title("🛠️ Traceability Log")
    st.info("Today's Date: **January 31, 2026**")
    
    if st.button("Reset Session"):
        st.session_state.clear()
        st.rerun()
    
    st.divider()
    # "System Architecture" removed as requested

# 3. Main UI
st.title("📞 Conversational Analytics Copilot")
st.markdown("Ask natural language questions about **Estate**, **Queue**, or **Agent** hourly performance.")

# --- IMPROVED SAMPLE QUESTIONS ---
st.markdown("### 💡 Try these examples:")
# example_cols = st.columns(3)
examples = [
    "What was the busiest hour across the entire estate in January?",
    "Compare the first half of January to the second half in terms of total inbound volume and abandonment rate.",
    "Which 3 queues had the highest average wait time during business hours (08:00–18:00)?",
    "Which queue had the lowest service level (% answered within 15 seconds) in the last week of January?",
    "Which 5 agents handled the most calls in January, and what was their average talk time?",    
    "Did any agents show significantly higher abandonment during peak hours compared to off-peak?",
    "If abandonment increases by 20% during peak hours, how many additional agents would likely be required to bring service level back above 80%?",
    "What was the average abandonment rate in the first half of January?",
    "Show me total calls handled by agents last week during business hours.",
    "Compare estate costs between the first week and the last week of January."
]

col_ex, col_btn = st.columns([4, 1])
with col_ex:
    selected_dropdown = st.selectbox("Choose a sample question:", examples, label_visibility="collapsed")
with col_btn:
    run_example = st.button("Run Example", use_container_width=True)
# selected_example = None
# for i, ex in enumerate(examples):
#     if example_cols[i].button(ex, key=f"ex_{i}"):
#         selected_example = ex

# Handle input from either the chat bar or a clicked button
user_input = st.chat_input("Enter your analytics question here...")
# active_query = user_input or selected_example
active_query = None
if user_input:
    active_query = user_input
elif run_example and selected_dropdown != "--- Select an example ---":
    active_query = selected_dropdown

if active_query:
    with st.chat_message("user"):
        st.markdown(active_query)

    with st.chat_message("assistant"):
        with st.spinner("Analyzing datasets..."):
            inputs = {"user_query": active_query, "trace_logs": []}
            
            try:
                result = agent_executor.invoke(inputs)
                
                # Update Sidebar Logs
                with st.sidebar:
                    for log in result.get("trace_logs", []):
                        st.write(log)
                
                # 1. The Natural Language Answer
                st.markdown(result["final_response"])
                
                # 2. Data & SQL Display
                # col1, col2 = st.columns(2)
                # with col1:
                with st.expander("📊 View Raw Data Result", expanded=False):
                    try:
                        df_display = st.session_state.db.query(result["sql"])
                        st.dataframe(df_display, width="stretch")
                    except:
                        st.text(result.get("data_results", "No data results found."))
                
                # with col2:
                with st.expander("🔍 View Generated SQL Query", expanded=False):
                    st.code(result["sql"], language="sql")

                # --- NEW: FULL STATE INSPECTOR ---
                st.divider()
                with st.expander("🛠️ Debug: View Full LangGraph State"):
                    st.json(result)
                    
            except Exception as e:
                st.error(f"An error occurred: {str(e)}")

# 4. Footer
st.divider()
st.caption("Proof of Concept | Built with Gemini, LangGraph, and DuckDB.")