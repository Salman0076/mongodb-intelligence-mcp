from typing import List
from src.models import CollectionSchema, Relationship, Insight
from src.intelligence.analyzers.base import BaseAnalyzer
from src.intelligence.knowledge_graph import KnowledgeGraph

class SecurityAnalyzer(BaseAnalyzer):
    @property
    def name(self) -> str:
        return "Security & Compliance"
        
    def analyze(self, schemas: List[CollectionSchema], relationships: List[Relationship], graph: KnowledgeGraph) -> List[Insight]:
        insights = []
        for schema in schemas:
            pii_fields = [f.name for f in schema.fields if f.is_potential_pii.value]
            if pii_fields:
                insights.append(Insight(
                    category=self.name,
                    severity="critical",
                    confidence=0.85,
                    title=f"Potential PII detected in {schema.name}",
                    evidence=[f"Fields matching PII heuristics: {', '.join(pii_fields)}"],
                    explanation="These fields likely contain Personally Identifiable Information which requires special handling under GDPR/CCPA.",
                    affected_collections=[schema.name],
                    recommendation="Ensure field-level encryption is applied and access logs are enabled."
                ))
        return insights
