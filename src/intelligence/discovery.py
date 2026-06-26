import logging
from typing import Any, Dict, List
from bson import ObjectId
import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from src import config
from src.data_access.base import DatabaseAccessor
from src.models import CollectionSchema, FieldInfo, ConfidenceScore, InferredProperty

logger = logging.getLogger(__name__)

# Heuristics for potential specific field types
PII_KEYWORDS = {"email", "phone", "ssn", "password", "address", "name", "dob", "credit_card", "card_number"}
ID_KEYWORDS = {"_id", "id", "uuid", "ref", "key"}
TIMESTAMP_KEYWORDS = {"created", "updated", "deleted", "archived", "time", "date"}

def is_potential_pii(field_name: str) -> bool:
    lower_name = field_name.lower()
    return any(keyword in lower_name for keyword in PII_KEYWORDS)

def is_potential_id(field_name: str, sample_values: List[Any]) -> bool:
    if any(isinstance(v, ObjectId) for v in sample_values):
        return True
    lower_name = field_name.lower()
    return any(keyword in lower_name for keyword in ID_KEYWORDS)

def infer_field_info(documents: List[Dict[str, Any]], prefix: str = "") -> List[FieldInfo]:
    """
    Recursively walks documents to infer schema and field metadata.
    """
    fields_data: Dict[str, Dict[str, Any]] = {}
    doc_count = len(documents)
    if doc_count == 0:
        return []

    # 1. Walk documents and aggregate stats
    def walk(doc: Dict[str, Any], current_path: str):
        for k, v in doc.items():
            path = f"{current_path}.{k}" if current_path else k
            if path not in fields_data:
                fields_data[path] = {
                    "name": k,
                    "path": path,
                    "types": {},
                    "null_count": 0,
                    "is_array": False,
                    "is_nested": False,
                    "sample_values": [],
                    "present_count": 0
                }
            
            fdata = fields_data[path]
            fdata["present_count"] += 1
            
            if v is None:
                fdata["null_count"] += 1
                type_name = "null"
            else:
                type_name = type(v).__name__
                if len(fdata["sample_values"]) < 5 and v != "":
                    if v not in fdata["sample_values"]:
                        fdata["sample_values"].append(v)
                        
            fdata["types"][type_name] = fdata["types"].get(type_name, 0) + 1
            
            if isinstance(v, list):
                fdata["is_array"] = True
                # If array of dicts, recurse (simplification: only check first item)
                if len(v) > 0 and isinstance(v[0], dict):
                    walk(v[0], path)
            elif isinstance(v, dict):
                fdata["is_nested"] = True
                walk(v, path)

    for doc in documents:
        walk(doc, prefix)

    # 2. Build FieldInfo objects
    results = []
    for path, fdata in fields_data.items():
        nullable_pct = (fdata["null_count"] + (doc_count - fdata["present_count"])) / doc_count
        
        pii_flag = is_potential_pii(fdata["name"])
        pii_confidence = ConfidenceScore(
            score=0.9 if pii_flag else 1.0,
            evidence=[f"Field name matches PII keyword"] if pii_flag else [],
            explanation="Field name heuristic matched known PII patterns." if pii_flag else "No PII patterns detected.",
            assumptions=["Field naming conventions reflect content."]
        )
        pii_prop = InferredProperty(value=pii_flag, confidence=pii_confidence)
        
        # Enums detection (low cardinality strings)
        enum_values = None
        if "str" in fdata["types"] and len(fdata["types"]) == 1:
            # Re-pass to check distinct if it were a real DB query, but here we just check sample length vs diversity
            pass # A proper enum check would require all values, we skip for sample-based quick check unless we query distinct

        # Anonymize PII sample values
        if pii_flag:
            masked_samples = ["***MASKED***" if isinstance(v, str) else v for v in fdata["sample_values"]]
        else:
            masked_samples = fdata["sample_values"]

        results.append(FieldInfo(
            name=fdata["name"],
            path=path,
            types=fdata["types"],
            nullable_pct=nullable_pct,
            is_array=fdata["is_array"],
            is_nested=fdata["is_nested"],
            sample_values=masked_samples,
            is_potential_id=is_potential_id(fdata["name"], fdata["sample_values"]),
            is_potential_pii=pii_prop,
            enum_values=None
        ))
        
    return results

def detect_timestamp_fields(fields: List[FieldInfo]) -> Dict[str, str]:
    timestamps = {}
    for f in fields:
        lower_name = f.name.lower()
        if "datetime" in f.types or any(k in lower_name for k in TIMESTAMP_KEYWORDS):
            if "create" in lower_name:
                timestamps["created_at"] = f.path
            elif "update" in lower_name:
                timestamps["updated_at"] = f.path
            elif "delete" in lower_name:
                timestamps["deleted_at"] = f.path
    return timestamps

def calculate_consistency(fields: List[FieldInfo]) -> float:
    if not fields:
        return 0.0
    # Average presence: 1.0 - nullable_pct
    return sum(1.0 - f.nullable_pct for f in fields) / len(fields)

def build_collection_schema(accessor: DatabaseAccessor, db_name: str, coll: str, sample_size: int) -> CollectionSchema:
    logger.info(f"Discovering schema for {db_name}.{coll} (target sample: {sample_size})")
    doc_count = accessor.count_documents(db_name, coll)
    samples = accessor.sample_documents(db_name, coll, sample_size)
    sampled_count = len(samples)
    
    fields = infer_field_info(samples)
    consistency = calculate_consistency(fields)
    
    stats = accessor.get_collection_stats(db_name, coll)
    avg_size = stats.get("avgObjSize", 0)
    
    indexes = accessor.get_indexes(db_name, coll)
    timestamps = detect_timestamp_fields(fields)
    
    # Placeholders for Reverse Engineer pass
    blank_prop = InferredProperty(
        value="Unknown", 
        confidence=ConfidenceScore(score=0.0, evidence=[], explanation="Not yet inferred", assumptions=[])
    )
    
    return CollectionSchema(
        name=coll,
        database=db_name,
        document_count=doc_count,
        sampled_count=sampled_count,
        fields=fields,
        consistency_score=consistency,
        avg_doc_size_bytes=int(avg_size),
        indexes=indexes,
        inferred_purpose=blank_prop,
        inferred_entity=blank_prop,
        lifecycle_pattern=blank_prop,
        timestamps=timestamps
    )

def full_discovery(accessor: DatabaseAccessor, db_name: str, analysis_mode: str) -> List[CollectionSchema]:
    """
    Executes full discovery on all collections in a database concurrently.
    """
    collections = accessor.list_collections(db_name)
    schemas = []
    
    if analysis_mode == config.AnalysisMode.QUICK:
        sample_size = 100
    elif analysis_mode == config.AnalysisMode.DEEP:
        sample_size = 10000
    else:
        sample_size = config.SAMPLE_SIZE

    valid_collections = [c for c in collections if not c.startswith("system.")]
    
    # Use ThreadPoolExecutor to profile multiple collections at once.
    # We limit to 10 workers to prevent connection pool exhaustion.
    with ThreadPoolExecutor(max_workers=10) as executor:
        future_to_coll = {
            executor.submit(build_collection_schema, accessor, db_name, coll, sample_size): coll 
            for coll in valid_collections
        }
        
        for future in as_completed(future_to_coll):
            coll = future_to_coll[future]
            try:
                schema = future.result()
                schemas.append(schema)
            except Exception as e:
                logger.error(f"Failed to discover schema for {db_name}.{coll}: {e}")
        
    return schemas
