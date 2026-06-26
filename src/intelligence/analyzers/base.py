from abc import ABC, abstractmethod
from typing import List, Dict, Any

from src.models import CollectionSchema, Relationship, Insight
from src.intelligence.knowledge_graph import KnowledgeGraph

class BaseAnalyzer(ABC):
    """
    Plugin interface for deterministic analyzers.
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Name of the analyzer plugin."""
        pass
        
    @abstractmethod
    def analyze(self, schemas: List[CollectionSchema], relationships: List[Relationship], graph: KnowledgeGraph) -> List[Insight]:
        """
        Executes analysis and returns a list of deterministic insights.
        """
        pass
