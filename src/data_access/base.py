from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

class DatabaseAccessor(ABC):
    """Abstract interface for database access — future backends plug in here."""

    @abstractmethod
    def list_databases(self) -> List[str]:
        """Return a list of non-system database names."""
        pass

    @abstractmethod
    def list_collections(self, db_name: str) -> List[str]:
        """Return a list of collection names in the specified database."""
        pass

    @abstractmethod
    def sample_documents(self, db_name: str, coll: str, n: int) -> List[Dict[str, Any]]:
        """Return a random sample of `n` documents from the collection."""
        pass

    @abstractmethod
    def count_documents(self, db_name: str, coll: str) -> int:
        """Return the estimated document count for the collection."""
        pass

    @abstractmethod
    def get_indexes(self, db_name: str, coll: str) -> List[Dict[str, Any]]:
        """Return index information for the collection."""
        pass

    @abstractmethod
    def find(self, db_name: str, coll: str, query: Dict[str, Any], projection: Optional[Dict[str, Any]] = None, sort: Optional[List[Tuple[str, int]]] = None, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """Execute a simple find query and return limited results."""
        pass

    @abstractmethod
    def aggregate(self, db_name: str, coll: str, pipeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Execute an aggregation pipeline."""
        pass

    @abstractmethod
    def get_collection_stats(self, db_name: str, coll: str) -> Dict[str, Any]:
        """Return storage stats for the collection."""
        pass

    @abstractmethod
    def health_check(self) -> bool:
        """Check if the connection is active and healthy."""
        pass

    @abstractmethod
    def insert(self, db_name: str, coll: str, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Insert documents into the collection."""
        pass

    @abstractmethod
    def update(self, db_name: str, coll: str, filter_query: Dict[str, Any], update_doc: Dict[str, Any], multi: bool = False) -> Dict[str, Any]:
        """Update documents in the collection."""
        pass

    @abstractmethod
    def delete(self, db_name: str, coll: str, filter_query: Dict[str, Any], multi: bool = False) -> Dict[str, Any]:
        """Delete documents from the collection."""
        pass

    @abstractmethod
    def create_index(self, db_name: str, coll: str, keys: List[Tuple[str, int]], unique: bool = False) -> Dict[str, Any]:
        """Create an index on the collection."""
        pass

    @abstractmethod
    def drop_collection(self, db_name: str, coll: str) -> Dict[str, Any]:
        """Drop a collection."""
        pass

    @abstractmethod
    def drop_database(self, db_name: str) -> Dict[str, Any]:
        """Drop a database."""
        pass
