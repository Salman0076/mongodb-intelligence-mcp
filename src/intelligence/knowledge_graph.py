import networkx as nx
import logging
from typing import List, Dict, Any

from src.models import CollectionSchema, Relationship, DatabaseProfile

logger = logging.getLogger(__name__)

class KnowledgeGraph:
    """
    Internal Semantic Graph representing the database architecture.
    Serves as the primary representation for downstream analysis.
    """
    def __init__(self):
        self.graph = nx.DiGraph()
        
    def build(self, schemas: List[CollectionSchema], relationships: List[Relationship]):
        logger.info("Building Knowledge Graph...")
        
        # Add collections as nodes
        for schema in schemas:
            self.graph.add_node(
                schema.name, 
                type="collection",
                doc_count=schema.document_count,
                schema_consistency=schema.consistency_score,
                entity=schema.inferred_entity.value if schema.inferred_entity else "Unknown",
                purpose=schema.inferred_purpose.value if schema.inferred_purpose else "Unknown"
            )
            
        # Add relationships as edges
        for rel in relationships:
            self.graph.add_edge(
                rel.source_collection, 
                rel.target_collection,
                type="relationship",
                label=rel.inferred_label,
                rel_type=rel.relationship_type.value,
                confidence=rel.confidence.score
            )
            
    def get_collection_context(self, collection_name: str) -> Dict[str, Any]:
        """
        Retrieves full semantic context for a single collection.
        """
        if not self.graph.has_node(collection_name):
            return {}
            
        node_data = self.graph.nodes[collection_name]
        
        # Outgoing edges
        outgoing = []
        for _, target, data in self.graph.out_edges(collection_name, data=True):
            outgoing.append({"target": target, "type": data.get("rel_type"), "label": data.get("label")})
            
        # Incoming edges
        incoming = []
        for source, _, data in self.graph.in_edges(collection_name, data=True):
            incoming.append({"source": source, "type": data.get("rel_type"), "label": data.get("label")})
            
        return {
            "name": collection_name,
            "metadata": node_data,
            "dependencies": outgoing,
            "dependents": incoming
        }
        
    def to_json(self) -> Dict[str, Any]:
        from networkx.readwrite import json_graph
        return json_graph.node_link_data(self.graph)
