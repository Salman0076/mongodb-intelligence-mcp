import logging
from typing import List, Dict, Any

from src.models import (
    CollectionSchema, Relationship, ReverseEngineerReport, 
    InferredProperty, ConfidenceScore
)
from src.presentation.charts import generate_mermaid_er, generate_mermaid_dependency

logger = logging.getLogger(__name__)

def classify_application_type(schemas: List[CollectionSchema]) -> InferredProperty:
    names = [s.name.lower() for s in schemas]
    
    ecommerce_keywords = {"cart", "order", "product", "checkout", "payment", "customer"}
    ecommerce_hits = sum(1 for n in names if any(k in n for k in ecommerce_keywords))
    
    erp_keywords = {"invoice", "inventory", "employee", "vendor", "payroll"}
    erp_hits = sum(1 for n in names if any(k in n for k in erp_keywords))
    
    cms_keywords = {"post", "article", "author", "tag", "category", "page"}
    cms_hits = sum(1 for n in names if any(k in n for k in cms_keywords))
    
    scores = {
        "E-commerce": ecommerce_hits,
        "ERP / Business System": erp_hits,
        "CMS / Blog": cms_hits
    }
    
    best_match = max(scores.items(), key=lambda x: x[1])
    
    if best_match[1] > 0:
        app_type = best_match[0]
        confidence = min(0.5 + (best_match[1] * 0.1), 0.95)
    else:
        app_type = "Custom/Unknown"
        confidence = 0.5
        
    return InferredProperty(
        value=app_type,
        confidence=ConfidenceScore(
            score=confidence,
            evidence=[f"Found {best_match[1]} matching keyword patterns"],
            explanation=f"Collection names suggest a {app_type} domain model.",
            assumptions=["Standard English collection naming conventions"]
        )
    )

def infer_entities_and_lifecycle(schemas: List[CollectionSchema]):
    """
    Updates the CollectionSchema objects in-place with entity and purpose inference.
    """
    for schema in schemas:
        name = schema.name.lower()
        
        # Entity
        entity = name.replace("ies", "y").rstrip("s").capitalize()
        schema.inferred_entity = InferredProperty(
            value=entity,
            confidence=ConfidenceScore(score=0.8, evidence=[], explanation="Derived from collection name", assumptions=[])
        )
        
        # Purpose
        if "log" in name or "history" in name:
            purpose = "Audit / Logging"
        elif "config" in name or "setting" in name:
            purpose = "System Configuration"
        elif "user" in name or "account" in name:
            purpose = "Identity / Authentication"
        else:
            purpose = "Core Domain Data"
            
        schema.inferred_purpose = InferredProperty(
            value=purpose,
            confidence=ConfidenceScore(score=0.7, evidence=[], explanation="Heuristic matching", assumptions=[])
        )
        
        # Lifecycle
        if schema.timestamps.get("deleted_at"):
            lifecycle = "Soft Delete (Appended/Updated)"
        elif "log" in name:
            lifecycle = "Append-Only (Immutable)"
        else:
            lifecycle = "Standard CRUD"
            
        schema.lifecycle_pattern = InferredProperty(
            value=lifecycle,
            confidence=ConfidenceScore(score=0.8, evidence=[], explanation="Based on timestamp fields", assumptions=[])
        )

def execute_reverse_engineer(schemas: List[CollectionSchema], relationships: List[Relationship]) -> ReverseEngineerReport:
    """
    Performs the full reverse engineering analysis.
    """
    logger.info("Executing Reverse Engineering...")
    
    infer_entities_and_lifecycle(schemas)
    app_type = classify_application_type(schemas)
    
    er_mermaid = generate_mermaid_er(schemas, relationships)
    dep_mermaid = generate_mermaid_dependency(relationships)
    
    business_entities = [{"entity": s.inferred_entity.value, "collection": s.name} for s in schemas]
    
    return ReverseEngineerReport(
        application_type=app_type,
        er_diagram_mermaid=er_mermaid,
        dependency_graph_mermaid=dep_mermaid,
        architecture_explanation=f"The database appears to back a {app_type.value} application with {len(schemas)} core collections.",
        onboarding_summary=f"Welcome. This project uses MongoDB. The core domain focuses on {app_type.value}.",
        business_entities=business_entities,
        lifecycle_flows=[]
    )
