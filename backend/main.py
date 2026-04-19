from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import shutil
from pathlib import Path
import uuid
from typing import Optional
import pickle

from config import config
from models import AnalysisRequest, AnalysisResponse, FileInfo
from agents import FinancialAnalystAgent
from data_processor import DataProcessor
from prompts import SUGGESTED_QUESTIONS
from langcache_store import LangCacheStore

app = FastAPI(
    title="AI Financial Data Analyst",
    description="Upload financial data and get AI-powered insights",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

cache_client = LangCacheStore(api_key=config.LANGCACHE)

sessions = {}

@app.get("/")
async def root():
    return {
        "message": "AI Financial Data Analyst API",
        "endpoints": {
            "/upload": "Upload CSV or Excel file",
            "/analyze": "Analyze data with natural language",
            "/insights": "Get automatic insights",
            "/predict": "Make predictions",
            "/suggestions": "Get question suggestions"
        }
    }

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload and process financial data file"""
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in config.ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"File type {file_ext} not supported. Use CSV or Excel.")
    
    file.file.seek(0, 2)
    file_size = file.file.tell()
    if file_size > config.MAX_FILE_SIZE:
        raise HTTPException(400, f"File too large. Maximum size is {config.MAX_FILE_SIZE / 1024 / 1024}MB")
    file.file.seek(0)
    
    session_id = str(uuid.uuid4())
    
    file_path = config.UPLOAD_DIR / f"{session_id}_{file.filename}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    processor = DataProcessor()
    result = processor.load_file(file_path)
    
    if not result["success"]:
        raise HTTPException(400, f"Error processing file: {result['error']}")
    
    agent = FinancialAnalystAgent()
    agent.setup_agent(processor.df)
    
    sessions[session_id] = {
        "agent": agent,
        "processor": processor,
        "file_info": result["info"]
    }
    
    try:
        cache_client.setex(
            f"session:{session_id}",
            3600,
            pickle.dumps(sessions[session_id])
        )
    except Exception:
        pass
    
    return {
        "session_id": session_id,
        "file_info": result["info"],
        "insights": result["insights"],
        "suggested_questions": SUGGESTED_QUESTIONS[:5]
    }

@app.post("/analyze/{session_id}")
async def analyze_data(session_id: str, request: AnalysisRequest):
    """Analyze data with natural language query"""
    if session_id not in sessions:
        try:
            cached = cache_client.get(f"session:{session_id}")
            if cached:
                sessions[session_id] = pickle.loads(cached)
        except Exception:
            pass
        
        if session_id not in sessions:
            raise HTTPException(404, "Session not found. Please upload data first.")
    
    session = sessions[session_id]
    agent = session["agent"]
    processor = session["processor"]
    
    result = agent.analyze(request.question, request.context)
    
    if not result["success"]:
        raise HTTPException(500, f"Analysis failed: {result.get('error', 'Unknown error')}")
    
    chart = None
    if request.output_format == "chart":
        chart = processor.create_visualization(request.question)
    
    response = AnalysisResponse(
        answer=result["answer"],
        sql_equivalent=result.get("sql_equivalent"),
        chart=chart or result.get("chart"),
        confidence=result.get("confidence", 0.8),
        processing_time=result["processing_time"],
        suggestions=result.get("suggestions", [])
    )
    
    return response

@app.get("/insights/{session_id}")
async def get_insights(session_id: str):
    """Get automatic insights from the data"""
    if session_id not in sessions:
        raise HTTPException(404, "Session not found")
    
    processor = sessions[session_id]["processor"]
    return processor.get_initial_insights()

@app.post("/predict/{session_id}")
async def make_prediction(
    session_id: str,
    target: str,
    timeframe: str = "next month"
):
    """Make predictions based on historical data"""
    if session_id not in sessions:
        raise HTTPException(404, "Session not found")
    
    agent = sessions[session_id]["agent"]
    result = agent.predict(target, timeframe)
    
    if not result["success"]:
        raise HTTPException(500, f"Prediction failed: {result.get('error')}")
    
    return result

@app.get("/suggestions/{session_id}")
async def get_suggestions(session_id: str):
    """Get suggested questions for the data"""
    if session_id not in sessions:
        raise HTTPException(404, "Session not found")
    
    file_info = sessions[session_id]["file_info"]
    
    suggestions = SUGGESTED_QUESTIONS.copy()
    
    if "revenue" in str(file_info.get("column_names", [])).lower():
        suggestions.insert(0, "What's the monthly recurring revenue (MRR)?")
    
    if "customer" in str(file_info.get("column_names", [])).lower():
        suggestions.insert(0, "Who are the top 10 customers by revenue?")
    
    return {"suggestions": suggestions[:10]}

@app.delete("/session/{session_id}")
async def cleanup_session(session_id: str):
    """Clean up session data"""
    if session_id in sessions:
        del sessions[session_id]
    
    try:
        cache_client.delete(f"session:{session_id}")
    except Exception:
        pass
    
    return {"message": "Session cleaned up"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)