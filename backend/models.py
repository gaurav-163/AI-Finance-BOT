from pydantic import BaseModel, Field
from typing import Optional, List, Literal, Dict, Any
from datetime import datetime
from enum import Enum

class QueryType(str, Enum):
    ANALYSIS = "analysis"
    VISUALIZATION = "visualization"
    PREDICTION = "prediction"
    SUMMARY = "summary"

class AnalysisRequest(BaseModel):
    question: str = Field(..., description="Natural language question about the data")
    query_type: Optional[QueryType] = QueryType.ANALYSIS
    context: Optional[Dict[str, Any]] = Field(default={}, description="Previous conversation context")
    output_format: Literal["text", "chart", "table", "json"] = "text"
    
class AnalysisResponse(BaseModel):
    answer: str
    data: Optional[Dict[str, Any]] = None
    chart: Optional[Dict[str, Any]] = None
    sql_equivalent: Optional[str] = None
    confidence: float = Field(ge=0, le=1)
    processing_time: float
    suggestions: List[str] = []

class FileInfo(BaseModel):
    filename: str
    size: int
    rows: int
    columns: int
    column_names: List[str]
    data_types: Dict[str, str]
    upload_time: datetime
    file_id: str

class DataInsights(BaseModel):
    summary_statistics: Dict[str, Any]
    missing_values: Dict[str, int]
    correlations: Optional[Dict[str, float]]
    anomalies: List[Dict[str, Any]]
    trends: List[Dict[str, Any]]