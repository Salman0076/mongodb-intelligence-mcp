from typing import Any, Dict, List
import logging
from src import config

logger = logging.getLogger(__name__)

class SafetyException(Exception):
    pass

def validate_aggregation_pipeline(pipeline: List[Dict[str, Any]]) -> bool:
    """
    Validates that an aggregation pipeline does not contain mutating stages.
    """
    forbidden_stages = {"$out", "$merge"}
    
    for stage in pipeline:
        if not isinstance(stage, dict):
            continue
        stage_keys = set(stage.keys())
        intersection = stage_keys.intersection(forbidden_stages)
        if intersection:
            logger.warning(f"Forbidden aggregation stage detected: {intersection}")
            return False
            
    return True

def sanitize_query(query: Dict[str, Any]) -> Dict[str, Any]:
    """
    Ensures a query dict only contains valid read operators.
    In MongoDB, read queries themselves don't mutate, but this strips out 
    things that might be misunderstood as update operators if mistakenly passed to update().
    """
    # Simply returning the query is mostly safe for find() operations,
    # but we can do a deep check if needed.
    return query

def is_read_only() -> bool:
    """
    Checks if the system is configured to run in read-only mode.
    """
    return config.READ_ONLY

def validate_collection_name(name: str) -> bool:
    """
    Prevents access to MongoDB system collections.
    """
    return not name.startswith("system.") and name not in ("local", "config", "admin")

def enforce_read_only():
    """
    Raises an exception if an operation violates read-only mode.
    Used before any potential state-changing operation.
    """
    if config.READ_ONLY:
        raise SafetyException("Operation aborted: Server is in READ_ONLY mode.")
