import logging
from typing import List, Dict

from src.models import CollectionSchema, Relationship, Insight

logger = logging.getLogger(__name__)

def analyze_release_impact(
    target_collection: str, 
    schemas: List[CollectionSchema], 
    relationships: List[Relationship]
) -> Insight:
    """
    Predicts the downstream impact if the target_collection's schema changes.
    """
    logger.info(f"Analyzing release impact for changes to {target_collection}")
    
    # Find incoming relationships
    dependents = [rel for rel in relationships if rel.target_collection == target_collection]
    
    # Find outgoing relationships
    dependencies = [rel for rel in relationships if rel.source_collection == target_collection]
    
    affected_colls = list(set([rel.source_collection for rel in dependents] + [target_collection]))
    
    severity = "critical" if len(dependents) > 3 else ("warning" if dependents else "info")
    
    evidence = [
        f"{len(dependents)} collections depend on {target_collection}",
        f"{target_collection} depends on {len(dependencies)} collections"
    ]
    
    if dependents:
        dep_str = ", ".join([rel.source_collection for rel in dependents])
        evidence.append(f"Dependent collections: {dep_str}")

    return Insight(
        category="Release Impact",
        severity=severity,
        confidence=0.90,
        title=f"Schema Change Impact: {target_collection}",
        evidence=evidence,
        explanation=f"Modifying {target_collection} could break queries in {len(dependents)} related collections.",
        affected_collections=affected_colls,
        recommendation=f"Ensure regression tests cover {', '.join(affected_colls)} when altering {target_collection}."
    )
