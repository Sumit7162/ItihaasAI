"""
Application Configuration Module
Handles environment variables and app settings
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
FAISS_INDEX_DIR = BASE_DIR / "faiss_index"
HISTORY_DOCS_DIR = DATA_DIR / "history_docs"

# Hugging Face Settings
HF_MODEL_NAME = os.getenv("HF_MODEL_NAME", "Sumit67/llama-indian-history-v4")
HF_TOKEN = os.getenv("HF_TOKEN", "")
HF_CACHE_DIR = os.getenv("HF_CACHE_DIR", str(BASE_DIR / "model_cache"))

# Server Settings
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

# CORS Settings
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")

# Model Settings
MAX_NEW_TOKENS = int(os.getenv("MAX_NEW_TOKENS", "512"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.2"))
TOP_P = float(os.getenv("TOP_P", "0.9"))
REPETITION_PENALTY = float(os.getenv("REPETITION_PENALTY", "1.1"))

# RAG Settings
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "900"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "120"))
TOP_K_RETRIEVAL = int(os.getenv("TOP_K_RETRIEVAL", "7"))
# Shorter passages are joined with the text after them
MIN_PASSAGE_CHARS = int(os.getenv("MIN_PASSAGE_CHARS", "1200"))
# Passages passed from hybrid search to the reranker
CANDIDATES = int(os.getenv("CANDIDATES", "40"))
# Passages scoring below this are treated as not relevant
MIN_RERANK_SCORE = float(os.getenv("MIN_RERANK_SCORE", "0.0"))
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
RERANKER_MODEL = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")

# Memory Settings
MAX_HISTORY_LENGTH = int(os.getenv("MAX_HISTORY_LENGTH", "10"))
SESSION_EXPIRY_MINUTES = int(os.getenv("SESSION_EXPIRY_MINUTES", "60"))

# Ensure directories exist
for dir_path in [DATA_DIR, FAISS_INDEX_DIR, HISTORY_DOCS_DIR, Path(HF_CACHE_DIR)]:
    dir_path.mkdir(parents=True, exist_ok=True)
