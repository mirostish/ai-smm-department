import os

from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


LLM_MODEL = os.getenv(
    "LLM_MODEL", "qwen3:8b"
)

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL", "http://localhost:11434"
)

TEMPERATURE = float(
    os.getenv("TEMPERATURE", "0.3")
)

NUM_CTX = int(
    os.getenv("NUM_CTX", "8192")
)

MAX_REVISIONS = int(
    os.getenv("MAX_REVISIONS", "3")
)

LANGFUSE_ENABLED = (
    os.getenv("LANGFUSE_ENABLED", "false").lower()
    == "true"
)

RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(exist_ok=True)