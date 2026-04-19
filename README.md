# AI Finance BOT

AI Finance BOT is a full-stack financial data analysis app that lets you upload CSV or Excel files and ask natural-language questions about the data. It combines a FastAPI backend, a Streamlit frontend, pandas-based data processing, and LangChain-powered LLM analysis.

## Features

- Upload CSV, XLSX, or XLS files
- Automatic data profiling and initial insights
- Natural-language analysis over tabular financial data
- Suggested follow-up questions based on uploaded columns
- Optional chart output with Plotly
- Session-based analysis with TTL caching
- Support for Cohere or OpenAI models

## Project Structure

```text
AI Finance BOT/
├── backend/
│   ├── agents.py
│   ├── config.py
│   ├── data_processor.py
│   ├── langcache_store.py
│   ├── main.py
│   ├── models.py
│   ├── prompts.py
│   └── uploads/
├── frontend/
│   └── streamlit_app.py
├── test_data/
│   ├── finance_kpi_dummy.csv
│   └── transaction_dummy.csv
├── pyproject.toml
├── requirements.txt
└── README.md
```

## How It Works

1. The user uploads a financial dataset in the Streamlit app.
2. The frontend sends the file to the FastAPI backend.
3. The backend validates the file, loads it into pandas, and generates metadata.
4. A LangChain dataframe agent is created for the uploaded data.
5. The session is cached with a session ID.
6. The user asks questions in natural language.
7. The backend uses the agent to analyze the data and returns answers, charts, or suggestions.

## Technology Stack

- **Frontend:** Streamlit, Plotly
- **Backend:** FastAPI, Uvicorn
- **Data Processing:** pandas, NumPy, scikit-learn, OpenPyXL
- **LLM Integration:** LangChain, Cohere, OpenAI
- **Configuration:** python-dotenv, Pydantic
- **File Uploads:** python-multipart

## Requirements

- Python 3.12 or newer
- A Cohere API key or OpenAI API key
- A working virtual environment is recommended

## Installation

Install dependencies with either of the following:

```bash
pip install -r requirements.txt
```

or

```bash
uv sync
```

## Environment Variables

Create a `.env` file in the project root:

```env
COHERE_API_KEY=your-cohere-api-key
OPENAI_API_KEY=your-openai-api-key
UPLOAD_DIR=backend/uploads
MAX_FILE_SIZE=10485760
LANGCACHE=
API_URL=http://localhost:8000
```

Notes:

- `COHERE_API_KEY` is used by default if available.
- `OPENAI_API_KEY` is used if you switch the agent to OpenAI.
- `MAX_FILE_SIZE` defaults to 10 MB.
- `API_URL` is used by the Streamlit frontend.

## Running the App

Run the backend from the `backend/` directory because the code uses local imports.

### 1. Start the FastAPI backend

```bash
cd backend
uvicorn main:app --reload --port 8000
```

### 2. Start the Streamlit frontend

Open a second terminal from the project root and run:

```bash
streamlit run frontend/streamlit_app.py
```

## Backend API

### `GET /`
Returns a basic API status message and the available endpoints.

### `POST /upload`
Uploads a CSV or Excel file, processes it, and creates a new session.

### `POST /analyze/{session_id}`
Runs natural-language analysis on the uploaded data.

Request body example:

```json
{
  "question": "What are my top 5 expenses?",
  "query_type": "analysis",
  "context": {},
  "output_format": "text"
}
```

### `GET /insights/{session_id}`
Returns automatic insights for the uploaded dataset.

### `POST /predict/{session_id}`
Generates predictions for a target field over a given timeframe.

### `GET /suggestions/{session_id}`
Returns suggested questions tailored to the uploaded columns.

### `DELETE /session/{session_id}`
Clears the stored session data.

## Frontend Usage

1. Upload a CSV or Excel file in the sidebar.
2. Review the data overview and automatic insights.
3. Use the suggested questions or type your own question.
4. Choose the output format and click Analyze.
5. View conversation history, insights, predictions, and charts in the tabs.

## Sample Data

You can test the app using files in `test_data/`:

- `finance_kpi_dummy.csv`
- `transaction_dummy.csv`

## Configuration Details

Important settings live in `backend/config.py`:

- Allowed file types: `.csv`, `.xlsx`, `.xls`
- Default upload directory: `backend/uploads`
- Default file size limit: 10 MB
- LLM temperature: `0.1`
- Maximum agent iterations: `10`

## Notes

- Sessions are cached in memory with a TTL-based store.
- The backend and frontend communicate over HTTP.
- The LangChain agent is configured for dataframe-based analysis.
- If you use OpenAI instead of Cohere, update the agent configuration in `backend/agents.py`.

## Troubleshooting

### Backend will not start
- Make sure you are running `uvicorn` from the `backend/` directory.
- Verify that the `.env` file exists and contains valid keys if needed.

### Upload fails
- Check that the file is a supported type.
- Confirm the file is under the configured size limit.

### Frontend cannot connect
- Confirm the backend is running on port `8000`.
- Check the `API_URL` environment variable.

## License

No license file is currently included in the repository.
