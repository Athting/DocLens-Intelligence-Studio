import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.getenv("DOCLENS_DATA", str(ROOT / "data"))).resolve()
DATA.mkdir(parents=True, exist_ok=True)
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA / 'doclens.db'}")
REDIS_URL = os.getenv("REDIS_URL", "")
GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_KEY = os.getenv("OPENAI_API_KEY", "")
MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "openai" if OPENAI_KEY and not GEMINI_KEY else "gemini").lower()
MODEL_KEY = GEMINI_KEY if MODEL_PROVIDER == "gemini" else OPENAI_KEY if MODEL_PROVIDER == "openai" else ""
MODEL_URL = os.getenv("MODEL_BASE_URL", "https://api.openai.com/v1").rstrip("/")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite") if MODEL_PROVIDER == "gemini" else os.getenv("MODEL_NAME", "gpt-4o")
MAX_BYTES = int(os.getenv("MAX_PDF_MB", "50")) * 1024 * 1024
MAX_PAGES = int(os.getenv("MAX_PDF_PAGES", "300"))
MAX_STEPS = 8
INPUT_PRICE = float(os.getenv("INPUT_USD_PER_MILLION", "0.25" if MODEL_PROVIDER == "gemini" else "2.50"))
OUTPUT_PRICE = float(os.getenv("OUTPUT_USD_PER_MILLION", "1.50" if MODEL_PROVIDER == "gemini" else "10.00"))
GEMINI_FREE_TIER = os.getenv("GEMINI_FREE_TIER", "false").lower() == "true"
