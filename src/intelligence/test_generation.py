import logging
from typing import List, Dict, Any

from src.models import CollectionSchema, Insight
from src.intelligence.knowledge_graph import KnowledgeGraph

logger = logging.getLogger(__name__)

def generate_test_cases(schemas: List[CollectionSchema], graph: KnowledgeGraph) -> List[Dict[str, Any]]:
    """
    Generates QA test scenarios ranked by risk.
    """
    logger.info("Generating QA Test Scenarios...")
    test_cases = []
    
    for schema in schemas:
        # Determine criticality based on graph connectivity (in_degree)
        criticality = 1
        if graph.graph.has_node(schema.name):
            criticality = graph.graph.in_degree(schema.name) + 1
            
        for field in schema.fields:
            if field.name == "_id":
                continue
                
            # Null handling
            if field.nullable_pct < 0.05:
                test_cases.append({
                    "collection": schema.name,
                    "field": field.name,
                    "scenario": f"Attempt to insert document with missing '{field.name}'",
                    "expected_result": "Application should reject the payload (Validation Error).",
                    "risk_score": criticality * 0.9,
                    "category": "Required Field Validation"
                })
                
            # Type boundaries
            if "str" in field.types and "int" not in field.types:
                test_cases.append({
                    "collection": schema.name,
                    "field": field.name,
                    "scenario": f"Inject integer value into strictly string field '{field.name}'",
                    "expected_result": "Database or ORM should throw type mismatch error.",
                    "risk_score": criticality * 0.5,
                    "category": "Type Enforcement"
                })
                
    # Sort by risk_score descending
    test_cases.sort(key=lambda x: x["risk_score"], reverse=True)
    return test_cases[:50] # Return top 50 scenarios
