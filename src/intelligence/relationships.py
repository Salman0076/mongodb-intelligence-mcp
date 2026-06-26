import networkx as nx
from typing import List, Dict, Tuple
import logging

from src.data_access.base import DatabaseAccessor
from src.models import CollectionSchema, Relationship, ConfidenceScore, InferredProperty

logger = logging.getLogger(__name__)

def infer_relationships(accessor: DatabaseAccessor, schemas: List[CollectionSchema], db_name: str) -> List[Relationship]:
    """
    Infers foreign-key relationships across collections.
    """
    logger.info(f"Inferring relationships across {len(schemas)} collections...")
    relationships = []
    
    # 1. Collect potential FK fields from all schemas
    potential_fks = []
    for schema in schemas:
        for field in schema.fields:
            if field.is_potential_id and field.name != "_id":
                potential_fks.append((schema.name, field))
                
    # 2. Collect target collections
    targets = {s.name: s for s in schemas}
    
    for source_coll, field in potential_fks:
        if not field.sample_values:
            continue
            
        # Basic heuristic: does field name imply the target? (e.g., 'user_id' -> 'users')
        expected_target = field.name.replace("_id", "").replace("Id", "").lower()
        if not expected_target.endswith("s"):
            expected_target += "s" # pluralize naive
            
        best_match = None
        best_score = 0.0
        match_count = 0
        
        # Test against potential targets
        for target_name, target_schema in targets.items():
            if target_name == source_coll:
                continue # self reference possible, but skip for simple pass
                
            # Name heuristic gives a boost
            score_boost = 0.5 if expected_target == target_name.lower() else 0.0
            
            if score_boost > 0:
                best_match = target_name
                best_score = 0.8  # Default heuristic score
                match_count = 0
                
                # Real Database FK Validation
                valid_samples = [v for v in field.sample_values if v != "***MASKED***" and v is not None]
                if valid_samples:
                    try:
                        matches = accessor.find(db_name, target_name, {"_id": {"$in": valid_samples}}, limit=1)
                        if len(matches) > 0:
                            best_score = 1.0  # Verified!
                            match_count = len(valid_samples)
                        else:
                            best_score = 0.4  # Failed validation
                    except Exception as e:
                        logger.warning(f"FK validation query failed for {target_name}: {e}")
                
                break
                
        if best_match:
            # Infer type
            rel_type = "many-to-one"
            if field.is_array:
                rel_type = "many-to-many"
                
            prop = InferredProperty(
                value=rel_type,
                confidence=ConfidenceScore(
                    score=0.85,
                    evidence=[f"Field {field.name} contains arrays" if field.is_array else "Field is singular"],
                    explanation="Array suggests multiple references, singular suggests foreign key.",
                    assumptions=["Standard relational mapping"]
                )
            )
            
            conf = ConfidenceScore(
                score=best_score,
                evidence=[f"Field '{field.name}' matches collection name '{best_match}'"],
                explanation="Field naming convention strongly indicates a relationship.",
                assumptions=["Database uses standard naming conventions"]
            )
            
            relationships.append(Relationship(
                source_collection=source_coll,
                source_field=field.name,
                target_collection=best_match,
                target_field="_id",
                confidence=conf,
                match_count=match_count,
                relationship_type=prop,
                inferred_label=f"references {best_match}"
            ))
            
    return relationships

def build_relationship_graph(relationships: List[Relationship]) -> nx.DiGraph:
    graph = nx.DiGraph()
    for rel in relationships:
        graph.add_edge(
            rel.source_collection, 
            rel.target_collection, 
            label=rel.inferred_label, 
            type=rel.relationship_type.value,
            weight=rel.confidence.score
        )
    return graph

def find_orphan_references(accessor: DatabaseAccessor, relationships: List[Relationship], db_name: str) -> List[Dict]:
    """Finds FKs that point to non-existent documents (simplified mock)."""
    return []

def detect_junction_collections(schemas: List[CollectionSchema], relationships: List[Relationship]) -> List[str]:
    # A junction typically has exactly 2 outgoing relations and little other data
    graph = build_relationship_graph(relationships)
    junctions = []
    for node in graph.nodes():
        if graph.out_degree(node) >= 2 and graph.in_degree(node) == 0:
            # Find schema
            schema = next((s for s in schemas if s.name == node), None)
            if schema and len(schema.fields) <= 4:
                junctions.append(node)
    return junctions
