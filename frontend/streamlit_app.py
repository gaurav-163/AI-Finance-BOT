import os
from datetime import datetime

import plotly.graph_objects as go
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")
REQUEST_TIMEOUT = 90


def api_request(method: str, endpoint: str, **kwargs):
    """Safely call backend API and show user-friendly errors in the UI."""
    try:
        return requests.request(
            method=method,
            url=f"{API_URL}{endpoint}",
            timeout=REQUEST_TIMEOUT,
            **kwargs,
        )
    except requests.exceptions.RequestException as exc:
        st.error(
            "Cannot connect to backend API. Start FastAPI server on port 8000 and retry."
        )
        st.caption(f"Connection details: {exc}")
        return None

st.set_page_config(
    page_title="AI Finance Chat",
    page_icon="📊",
    layout="centered",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;700&display=swap');

    :root {
        --bg: #050505;
        --panel: #0f0f10;
        --panel-2: #151517;
        --text: #f5f5f5;
        --muted: #a1a1aa;
        --border: #2a2a2e;
        --accent: #ffffff;
        --accent-soft: #1a1a1d;
    }

    .stApp {
        font-family: 'Manrope', sans-serif;
        background:
            radial-gradient(circle at 20% 20%, rgba(255, 255, 255, 0.06), transparent 30%),
            radial-gradient(circle at 80% 0%, rgba(255, 255, 255, 0.04), transparent 25%),
            var(--bg);
        color: var(--text);
    }

    .main {
        padding-top: 1.2rem;
    }

    .block-container {
        max-width: 860px;
    }

    .hero {
        background: linear-gradient(120deg, #0f0f10 0%, #1a1a1d 100%);
        color: var(--text);
        border-radius: 14px;
        padding: 16px 18px;
        margin-bottom: 14px;
        border: 1px solid var(--border);
    }

    .chip-title {
        font-size: 0.9rem;
        color: var(--muted);
        margin: 0.5rem 0 0.3rem 0;
        font-weight: 600;
    }

    div[data-testid="stChatMessage"] {
        border-radius: 14px;
        border: 1px solid var(--border);
        background: var(--panel);
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
        margin-bottom: 0.6rem;
        padding: 0.15rem 0.25rem;
    }

    div[data-testid="stChatMessage"] p,
    div[data-testid="stChatMessage"] li,
    div[data-testid="stChatMessage"] span {
        color: var(--text) !important;
        line-height: 1.55;
    }

    div[data-testid="stChatMessageAvatarUser"] + div[data-testid="stChatMessageContent"] {
        background: var(--accent-soft);
        border-radius: 10px;
        padding: 0.35rem 0.45rem;
    }

    .stButton > button {
        border-radius: 10px;
        border: 1px solid var(--border);
        background: #111113;
        color: var(--text);
        font-weight: 600;
    }

    .stButton > button:hover {
        border-color: #4b4b52;
        color: #ffffff;
        background: #1a1a1d;
    }

    .stTextInput input,
    .stSelectbox div[data-baseweb="select"] > div,
    .stFileUploader,
    .stNumberInput input {
        background-color: var(--panel-2) !important;
        color: var(--text) !important;
        border-color: var(--border) !important;
    }

    .stChatInput textarea {
        background-color: var(--panel-2) !important;
        color: var(--text) !important;
        border-color: var(--border) !important;
    }

    .stMetric {
        background: var(--panel-2);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 0.5rem 0.65rem;
    }

    .stExpander {
        border-color: var(--border) !important;
    }

    .meta-row {
        color: var(--muted);
        font-size: 0.82rem;
        margin-top: 0.25rem;
    }
</style>
""",
    unsafe_allow_html=True,
)

if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "file_info" not in st.session_state:
    st.session_state.file_info = None
if "suggestions" not in st.session_state:
    st.session_state.suggestions = []
if "messages" not in st.session_state:
    st.session_state.messages = []
if "output_format" not in st.session_state:
    st.session_state.output_format = "text"


def reset_session() -> None:
    """Clear frontend and backend session state."""
    if st.session_state.session_id:
        api_request("DELETE", f"/session/{st.session_state.session_id}")
    st.session_state.session_id = None
    st.session_state.file_info = None
    st.session_state.suggestions = []
    st.session_state.messages = []


def run_analysis(question: str) -> None:
    """Send user question to backend and append assistant response."""
    st.session_state.messages.append({"role": "user", "content": question})

    request_data = {
        "question": question,
        "output_format": st.session_state.output_format,
        "context": {},
    }

    with st.spinner("Thinking..."):
        response = api_request(
            "POST",
            f"/analyze/{st.session_state.session_id}",
            json=request_data,
        )

    if response is None:
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": "I couldn't connect to the backend API. Please check if FastAPI is running on port 8000.",
            }
        )
        return

    if response.status_code != 200:
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": f"Analysis failed: {response.text}",
            }
        )
        return

    result = response.json()
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": result.get("answer", "No answer returned."),
            "chart": result.get("chart"),
            "processing_time": result.get("processing_time", 0),
            "timestamp": datetime.now().strftime("%H:%M:%S"),
        }
    )


with st.sidebar:
    st.header("Finance Chat")

    st.caption("1) Upload data  2) Ask questions  3) Get insights")

    uploaded_file = st.file_uploader(
        "Upload CSV or Excel",
        type=["csv", "xlsx", "xls"],
        help="Maximum 10MB",
    )

    if uploaded_file is not None and st.session_state.session_id is None:
        with st.spinner("Processing your file..."):
            files = {
                "file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)
            }
            response = api_request("POST", "/upload", files=files)
            if response is None:
                st.stop()

            if response.status_code == 200:
                data = response.json()
                st.session_state.session_id = data["session_id"]
                st.session_state.file_info = data["file_info"]
                st.session_state.suggestions = data.get("suggested_questions", [])[:6]
                st.session_state.messages = [
                    {
                        "role": "assistant",
                        "content": (
                            "File uploaded successfully. Ask me anything about your data, "
                            "for example: top expenses, revenue trend, outliers, or forecasts."
                        ),
                    }
                ]
                st.success("Upload complete")
                st.rerun()
            else:
                st.error(f"❌ Error: {response.text}")

    st.selectbox(
        "Response mode",
        ["text", "chart", "table"],
        index=["text", "chart", "table"].index(st.session_state.output_format),
        key="output_format",
    )

    if st.session_state.file_info:
        st.subheader("Dataset")
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Rows", f"{st.session_state.file_info['rows']:,}")
            st.metric("Columns", st.session_state.file_info['columns'])
        with col2:
            st.metric("Memory", f"{st.session_state.file_info.get('memory_usage', 0):.2f} MB")
            st.metric(
                "Missing",
                sum(st.session_state.file_info.get("missing_values", {}).values()),
            )

        with st.expander("Columns"):
            for col_name in st.session_state.file_info["column_names"]:
                dtype = st.session_state.file_info["data_types"].get(col_name, "unknown")
                st.write(f"- {col_name} ({dtype})")

    if st.button("Clear Session", use_container_width=True):
        reset_session()
        st.rerun()

st.markdown(
    """
<div class="hero">
    <h3 style="margin:0;">AI Finance Chat</h3>
    <p style="margin:6px 0 0 0; opacity:0.85;">Black theme, clean chat layout, finance insights in plain English.</p>
</div>
""",
    unsafe_allow_html=True,
)

if not st.session_state.session_id:
    st.info("Upload a CSV/XLSX from the sidebar to start chatting.")

    st.markdown("### Example prompts")
    prompt_cols = st.columns(2)
    examples = [
        "What are the top 5 expense categories?",
        "Show monthly revenue trend.",
        "Find unusual transactions above 10,000.",
        "Compare this month vs last month performance.",
        "Who are top customers by revenue?",
        "Forecast next quarter revenue.",
    ]
    for i, example in enumerate(examples):
        with prompt_cols[i % 2]:
            st.write(f"- {example}")
else:
    st.markdown('<div class="chip-title">Quick prompts</div>', unsafe_allow_html=True)
    if st.session_state.suggestions:
        button_cols = st.columns(2)
        for i, suggestion in enumerate(st.session_state.suggestions[:6]):
            with button_cols[i % 2]:
                if st.button(suggestion, key=f"sugg_{i}", use_container_width=True):
                    run_analysis(suggestion)
                    st.rerun()

    for msg in st.session_state.messages:
        avatar = "🧑" if msg["role"] == "user" else "🤖"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])

            if msg.get("chart"):
                try:
                    fig = go.Figure(msg["chart"])
                    st.plotly_chart(fig, use_container_width=True)
                except Exception:
                    st.caption("Chart returned but could not be rendered.")

            if msg.get("processing_time") is not None:
                st.markdown(
                    f'<div class="meta-row">{msg["processing_time"]:.2f}s • {msg.get("timestamp", "")}</div>',
                    unsafe_allow_html=True,
                )

    user_prompt = st.chat_input("Ask anything about your finance data...")
    if user_prompt:
        run_analysis(user_prompt)
        st.rerun()

st.divider()
