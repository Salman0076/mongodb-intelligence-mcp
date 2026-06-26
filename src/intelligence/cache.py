import os
import json
import hashlib
import time
import logging
from pathlib import Path
from typing import Optional, Dict, Any, Tuple

from src import config
from src.models import DatabaseProfile
from src.data_access.base import DatabaseAccessor

logger = logging.getLogger(__name__)


def _human_duration(seconds: int) -> str:
    """Formats seconds into a human-readable string like '2h 13m'."""
    if seconds < 60:
        return f"{seconds}s"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes}m"
    hours = minutes // 60
    remaining_minutes = minutes % 60
    return f"{hours}h {remaining_minutes}m"


class CacheResult:
    """Rich cache metadata returned alongside every profile lookup."""

    def __init__(
        self,
        used: bool,
        reason: str,
        age_seconds: int = 0,
        ttl_seconds: int = 0,
    ):
        self.used = used
        self.reason = reason
        self.age_seconds = age_seconds
        self.ttl_seconds = ttl_seconds

    @property
    def ttl_remaining_seconds(self) -> int:
        return max(0, self.ttl_seconds - self.age_seconds)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cache_used": self.used,
            "cache_reason": self.reason,
            "cache_age": _human_duration(self.age_seconds),
            "cache_age_seconds": self.age_seconds,
            "cache_ttl_remaining": _human_duration(self.ttl_remaining_seconds),
            "cache_ttl_remaining_seconds": self.ttl_remaining_seconds,
        }


class IntelligenceCache:
    """
    Hybrid fingerprint & TTL based caching system for the Intelligence Platform.
    """

    def __init__(self, ttl_hours: int | None = None):
        self.cache_dir = config.CACHE_DIR
        self.ttl_seconds = (ttl_hours or config.CACHE_TTL_HOURS) * 3600

    # ── Fingerprinting ──────────────────────────────────────────────────

    def generate_fingerprint(self, accessor: DatabaseAccessor, db_name: str) -> str:
        """
        Generates a unique fingerprint based on collection names and
        approximate document counts (rounded to avoid churn on minor inserts).
        """
        collections = accessor.list_collections(db_name)
        collections.sort()

        parts: list[str] = []
        for coll in collections:
            count = accessor.count_documents(db_name, coll)
            rounded = round(count, -2) if count > 1000 else count
            parts.append(f"{coll}:{rounded}")

        raw = f"{db_name}|" + "|".join(parts)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    # ── Read ────────────────────────────────────────────────────────────

    def _cache_path(self, fingerprint: str) -> Path:
        return self.cache_dir / f"profile_{fingerprint}.json"

    def get(
        self,
        accessor: DatabaseAccessor,
        db_name: str,
        force_refresh: bool = False,
    ) -> Tuple[Optional[DatabaseProfile], CacheResult]:
        """
        Retrieves the profile from cache if valid.
        Returns (profile | None, CacheResult).
        """
        if force_refresh:
            return None, CacheResult(False, "User requested refresh", ttl_seconds=self.ttl_seconds)

        try:
            fingerprint = self.generate_fingerprint(accessor, db_name)
            path = self._cache_path(fingerprint)

            if not path.exists():
                return None, CacheResult(False, "Cache miss — no matching fingerprint", ttl_seconds=self.ttl_seconds)

            mtime = os.path.getmtime(path)
            age = int(time.time() - mtime)

            if age > self.ttl_seconds:
                return None, CacheResult(False, "Cache expired (TTL exceeded)", age_seconds=age, ttl_seconds=self.ttl_seconds)

            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            profile = DatabaseProfile(**data)
            return profile, CacheResult(True, "Fingerprint matched", age_seconds=age, ttl_seconds=self.ttl_seconds)

        except Exception as e:
            logger.error(f"Cache read error: {e}")
            return None, CacheResult(False, f"Cache read error: {e}", ttl_seconds=self.ttl_seconds)

    # ── Write ───────────────────────────────────────────────────────────

    def set(self, profile: DatabaseProfile) -> None:
        """Persists the database profile to the fingerprint-keyed cache file."""
        try:
            from bson import json_util
            import json
            
            path = self._cache_path(profile.fingerprint)
            
            # Pre-sanitize the entire profile to convert BSON types into JSON-safe formats
            safe_dict = json.loads(json_util.dumps(profile.model_dump()))
            
            with open(path, "w", encoding="utf-8") as f:
                json.dump(safe_dict, f, indent=2)
            logger.info(f"Cached profile for {profile.name} (fingerprint: {profile.fingerprint[:12]}…)")
        except Exception as e:
            logger.error(f"Cache write error: {e}")
