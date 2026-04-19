import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class Config:
    COHERE_API_KEY = os.getenv("COHERE_API_KEY")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    
    UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))
    MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", 10485760))
    ALLOWED_EXTENSIONS = {'.csv', '.xlsx', '.xls'}
    
    LANGCACHE = os.getenv("LANGCACHE", "")
    
    LLM_TEMPERATURE = 0.1
    MAX_ITERATIONS = 10
    
    UPLOAD_DIR.mkdir(exist_ok=True, parents=True)

config = Config()