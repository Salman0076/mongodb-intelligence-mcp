from typing import List
from src.models import CollectionSchema, Relationship, Insight
from src.intelligence.analyzers.base import BaseAnalyzer
from src.intelligence.knowledge_graph import KnowledgeGraph

class DataQualityAnalyzer(BaseAnalyzer):
    @property
    def name(self) -> str:
        return "Data Quality"
        
    def analyze(self, schemas: List[CollectionSchema], relationships: List[Relationship], graph: KnowledgeGraph) -> List[Insight]:
        insights = []
        for schema in schemas:
            if schema.consistency_score < 0.5:
                insights.append(Insight(
                    category=self.name,
                    severity="warning",
                    confidence=0.95,
                    title=f"Low schema consistency in {schema.name}",
                    evidence=[
                        f"Consistency score is {schema.consistency_score:.2f} (below 0.5 threshold)",
                        f"Average nullability across fields is high"
                    ],
                    explanation=f"Documents in {schema.name} vary wildly in structure, indicating polymorphic data or weak application validation.",
                    affected_collections=[schema.name],
                    recommendation="Implement JSON Schema validation in MongoDB or tighten application-level models."
                ))
        return insights
