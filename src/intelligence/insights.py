import logging
from typing import List

from src.models import CollectionSchema, Relationship, Insight
from src.intelligence.knowledge_graph import KnowledgeGraph
from src.intelligence.analyzers.analytics import DataQualityAnalyzer
from src.intelligence.analyzers.security import SecurityAnalyzer
from src.intelligence.schema_evolution import detect_schema_evolution
from src.intelligence.release_impact import analyze_release_impact

logger = logging.getLogger(__name__)

# Registry of analyzers
ANALYZERS = [
    DataQualityAnalyzer(),
    SecurityAnalyzer()
]

def generate_insights(schemas: List[CollectionSchema], relationships: List[Relationship], graph: KnowledgeGraph) -> List[Insight]:
    """
    Executes all deterministic analyzers to generate actionable insights.
    """
    logger.info("Running Pluggable Analyzers...")
    all_insights = []
    
    # 1. Run standard plugins
    for analyzer in ANALYZERS:
        insights = analyzer.analyze(schemas, relationships, graph)
        all_insights.extend(insights)
        
    # 2. Add Schema Evolution
    all_insights.extend(detect_schema_evolution(schemas))
    
    # 3. Add Release Impact for key collections (e.g., those with most dependents)
    if relationships:
        target_colls = list(set([rel.target_collection for rel in relationships]))
        for coll in target_colls[:3]: # Limit to top 3 for speed
            impact_insight = analyze_release_impact(coll, schemas, relationships)
            if impact_insight.severity in ("critical", "warning"):
                all_insights.append(impact_insight)
                
    return all_insights
