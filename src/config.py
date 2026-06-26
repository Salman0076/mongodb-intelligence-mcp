import os
import re
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ── Database Configuration ──────────────────────────────────────────────
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "")  # Empty means auto-discover
DATA_BACKEND = os.getenv("DATA_BACKEND", "pymongo")
READ_ONLY = os.getenv("READ_ONLY", "true").lower() == "true"

# Database filter: comma-separated patterns to include or exclude databases.
# Prefix a pattern with '!' to exclude. Examples:
#   DATABASE_FILTER=myapp_*           → only databases matching 'myapp_*'
#   DATABASE_FILTER=!test_*,!staging  → exclude test_* and staging
DATABASE_FILTER = os.getenv("DATABASE_FILTER", "")

# ── Analysis Configuration ──────────────────────────────────────────────
SAMPLE_SIZE = int(os.getenv("SAMPLE_SIZE", "1000"))

class AnalysisMode:
    QUICK = "Quick"       # ~100 docs
    STANDARD = "Standard" # ~1000 docs
    DEEP = "Deep"         # ~10000+ docs

ANALYSIS_MODE = os.getenv("ANALYSIS_MODE", AnalysisMode.STANDARD)

# ── Cache Configuration ─────────────────────────────────────────────────
CACHE_TTL_HOURS = int(os.getenv("CACHE_TTL_HOURS", "24"))

# ── Logging ─────────────────────────────────────────────────────────────
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# ── Paths ───────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent.parent
CACHE_DIR = BASE_DIR / os.getenv("CACHE_DIR", ".cache")

# Run-specific output directory.
# Each execution writes into a timestamped subdirectory so that previous
# analyses are never overwritten.
OUTPUT_BASE_DIR = BASE_DIR / os.getenv("OUTPUT_DIR", "outputs")

def create_run_dir() -> Path:
    """Creates and returns a timestamped run directory under OUTPUT_BASE_DIR."""
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    run_dir = OUTPUT_BASE_DIR / f"run_{stamp}"
    for sub in ("charts", "docs"):
        (run_dir / sub).mkdir(parents=True, exist_ok=True)
    return run_dir

# Ensure base directories exist at import time
CACHE_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_BASE_DIR.mkdir(parents=True, exist_ok=True)

# ── Database Filter Logic ───────────────────────────────────────────────
def matches_database_filter(db_name: str) -> bool:
    """Returns True if db_name passes the DATABASE_FILTER rules."""
    raw = DATABASE_FILTER.strip()
    if not raw:
        return True  # No filter → everything passes

    patterns = [p.strip() for p in raw.split(",") if p.strip()]
    excludes = [p[1:] for p in patterns if p.startswith("!")]
    includes = [p for p in patterns if not p.startswith("!")]

    # Check excludes first
    for pat in excludes:
        if _glob_match(pat, db_name):
            return False

    # If there are explicit includes, db must match at least one
    if includes:
        return any(_glob_match(pat, db_name) for pat in includes)

    return True

def _glob_match(pattern: str, text: str) -> bool:
    """Simple glob matching: '*' matches any sequence of characters."""
    regex = "^" + re.escape(pattern).replace(r"\*", ".*") + "$"
    return bool(re.match(regex, text))
