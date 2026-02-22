# Conversational Analytics Copilot

A natural language analytics interface for contact centre data. Ask questions in plain English and get SQL-backed answers drawn from estate, queue, and agent performance datasets.

## How It Works

The application uses a four-node [LangGraph](https://github.com/langchain-ai/langgraph) agent pipeline:

```
User Query → Planner → SQL Generator → Executor → Synthesizer → Answer
```

1. **Planner** – Parses the query intent, identifies the target dataset, and extracts the date range and any filters (e.g. business hours only).
2. **SQL Generator** – Uses the plan plus the data dictionary to write a DuckDB SQL query.
3. **Executor** – Runs the SQL against an in-memory DuckDB database loaded from the CSV files.
4. **Synthesizer** – Formats the raw query results into a plain-English response.

The UI is built with [Streamlit](https://streamlit.io). The LLM backend supports **OpenAI** (default: `gpt-4o-mini`) or **Google Gemini**, configured via environment variables.

## Data

Three CSV files are required in the `data/` directory:

| File | Description |
|---|---|
| `data/estate.csv` | Hourly estate-level call centre metrics |
| `data/group_queues.csv` | Hourly queue-level metrics |
| `data/agents.csv` | Hourly agent-level metrics |

These files are not included in the repository (excluded via `.gitignore`). See `data/data_dict.txt` for the full column reference.

## Setup

### Prerequisites

- Python 3.12+
- [`uv`](https://github.com/astral-sh/uv) package manager

### 1. Clone the repository

```bash
git clone <repo-url>
cd conversational-analytics
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
# Required: choose one (or both)
OPENAI_API_KEY=your-openai-api-key
GOOGLE_API_KEY=your-google-api-key

# Optional: LangSmith tracing
LANGSMITH_TRACING=true
LANGSMITH_ENDPOINT="your-enport"
LANGCHAIN_API_KEY=your-langsmith-api-key
LANGSMITH_PROJECT="your-project"
```

### 4. Add your data

Place the three CSV files in the `data/` directory:

```
data/
  estate.csv
  group_queues.csv
  agents.csv
```

### 5. Select LLM provider (optional)

The provider is set in `src/graph.py`. Edit the `ModelProvider` initialisation to switch between OpenAI and Google Gemini:

```python
# OpenAI (default)
model_factory = ModelProvider(provider="openai")

# Google Gemini
model_factory = ModelProvider(provider="google")
```

## Running the Application

```bash
uv run streamlit run app.py
```

The app will open in your browser. Use the chat input or select a sample question from the dropdown to get started.

## Project Structure

```
conversational-analytics/
├── app.py               # Streamlit UI (main entry point)
├── src/
│   ├── graph.py         # LangGraph agent pipeline
│   ├── database.py      # DuckDB data loader and query interface
│   └── llm.py           # LLM provider abstraction (OpenAI / Gemini)
├── data/
│   ├── data_dict.txt    # Column reference for all datasets
│   ├── estate.csv       # (not in repo)
│   ├── group_queues.csv # (not in repo)
│   └── agents.csv       # (not in repo)
├── test/
│   └── test_nodes.py    # Node-level tests
└── pyproject.toml
```
