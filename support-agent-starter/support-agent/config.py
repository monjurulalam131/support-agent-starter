"""Settings. Reads a .env file if present."""
import os
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent


def _load_env():
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_env()

API_KEY = os.getenv("LLM_API_KEY", "")
BASE_URL = os.getenv("LLM_BASE_URL") or None
MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")

DB_PATH = ROOT / "data" / "shop.db"
FAQ_PATH = ROOT / "data" / "faq.md"

# Fixed "today" so every run gives the same results (refund deadlines depend on it).
TODAY = date(2026, 11, 16)

MAX_STEPS = 6          # max tool-calling rounds per customer message
SHOP_NAME = "NestMart"
