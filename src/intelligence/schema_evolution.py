import logging
from typing import List, Dict, Any

from src.models import CollectionSchema, Insight

logger = logging.getLogger(__name__)

def detect_schema_evolution(schemas: List[CollectionSchema]) -> List[Insight]:
    """
    Detects how schemas have evolved over time (new fields, removed fields, data type changes).
    """
    insights = []
    
    for schema in schemas:
        for field in schema.fields:
            # Detect changed data types
            if len(field.types) > 1:
                types_str = ", ".join(f"{k} ({v})" for k, v in field.types.items())
                insights.append(Insight(
                    category="Schema Evolution",
                    severity="warning",
                    confidence=0.98,
                    title=f"Mixed data types in {schema.name}.{field.name}",
                    evidence=[
                        f"Field contains multiple types: {types_str}",
                        f"Found in a sample of {schema.sampled_count} documents"
                    ],
                    explanation="Over time, the application wrote different data types to this field.",
                    affected_collections=[schema.name],
                    recommendation="Normalize field type using a migration script before running analytics."
                ))
            
            # Detect deprecated/new fields (high null percentage but not 100%)
            if 0.1 < field.nullable_pct < 0.9 and field.name != "_id":
                insights.append(Insight(
                    category="Schema Evolution",
                    severity="info",
                    confidence=0.85,
                    title=f"Sparse field in {schema.name}: {field.name}",
                    evidence=[
                        f"Field is missing in {field.nullable_pct * 100:.1f}% of sampled documents"
                    ],
                    explanation="This suggests the field was either added recently, deprecated recently, or is optional.",
                    affected_collections=[schema.name],
                    recommendation="Verify if this field is part of an ongoing schema migration or if it is intentionally optional."
                ))
                
    return insights
