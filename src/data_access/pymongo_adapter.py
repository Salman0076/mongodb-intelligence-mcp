import logging
from typing import Any, Dict, List, Optional, Tuple
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, OperationFailure

from src.data_access.base import DatabaseAccessor

logger = logging.getLogger(__name__)

class PyMongoAdapter(DatabaseAccessor):
    """Implementation of DatabaseAccessor using standard PyMongo."""

    def __init__(self, uri: str):
        self.uri = uri
        self._client: MongoClient | None = None

    @property
    def client(self) -> MongoClient:
        if self._client is None:
            self._client = MongoClient(self.uri, serverSelectionTimeoutMS=5000)
        return self._client

    def health_check(self) -> bool:
        try:
            self.client.admin.command('ping')
            return True
        except ConnectionFailure:
            return False

    def list_databases(self) -> List[str]:
        try:
            from src.config import matches_database_filter
            dbs = self.client.list_database_names()
            # Exclude system databases, then apply user-configured filter
            return [
                db for db in dbs
                if db not in ("admin", "local", "config")
                and matches_database_filter(db)
            ]
        except OperationFailure as e:
            logger.error(f"Failed to list databases: {e}")
            return []

    def list_collections(self, db_name: str) -> List[str]:
        try:
            db = self.client[db_name]
            return db.list_collection_names()
        except OperationFailure as e:
            logger.error(f"Failed to list collections for {db_name}: {e}")
            return []

    def count_documents(self, db_name: str, coll: str) -> int:
        try:
            return self.client[db_name][coll].estimated_document_count()
        except OperationFailure:
            # Fallback if estimated count is not supported (e.g., views)
            return self.client[db_name][coll].count_documents({})

    def sample_documents(self, db_name: str, coll: str, n: int) -> List[Dict[str, Any]]:
        collection = self.client[db_name][coll]
        try:
            # $sample is much faster than fetching all and slicing
            pipeline = [{"$sample": {"size": n}}]
            return list(collection.aggregate(pipeline))
        except OperationFailure as e:
            logger.warning(f"$sample failed for {db_name}.{coll}: {e}. Falling back to limit.")
            return list(collection.find().limit(n))

    def get_indexes(self, db_name: str, coll: str) -> List[Dict[str, Any]]:
        try:
            return list(self.client[db_name][coll].list_indexes())
        except OperationFailure as e:
            logger.error(f"Failed to get indexes for {db_name}.{coll}: {e}")
            return []

    def find(self, db_name: str, coll: str, query: Dict[str, Any], projection: Optional[Dict[str, Any]] = None, sort: Optional[List[Tuple[str, int]]] = None, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        try:
            cursor = self.client[db_name][coll].find(query, projection=projection)
            if sort:
                cursor = cursor.sort(sort)
            if skip:
                cursor = cursor.skip(skip)
            return list(cursor.limit(limit))
        except OperationFailure as e:
            logger.error(f"Failed to execute find on {db_name}.{coll}: {e}")
            return []

    def aggregate(self, db_name: str, coll: str, pipeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        # A safety check for read-only could be enforced here if it isn't in intelligence/safety.py
        for stage in pipeline:
            if any(k in stage for k in ("$out", "$merge")):
                raise ValueError("Aggregation pipeline contains write operations ($out or $merge).")
        return list(self.client[db_name][coll].aggregate(pipeline))

    def get_collection_stats(self, db_name: str, coll: str) -> Dict[str, Any]:
        try:
            return self.client[db_name].command("collStats", coll)
        except OperationFailure as e:
            logger.warning(f"Failed to get stats for {db_name}.{coll}: {e}")
            return {}

    def insert(self, db_name: str, coll: str, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        try:
            collection = self.client[db_name][coll]
            if len(documents) == 1:
                res = collection.insert_one(documents[0])
                return {"inserted_count": 1, "inserted_ids": [str(res.inserted_id)]}
            else:
                res = collection.insert_many(documents)
                return {"inserted_count": len(res.inserted_ids), "inserted_ids": [str(i) for i in res.inserted_ids]}
        except OperationFailure as e:
            logger.error(f"Failed to insert into {db_name}.{coll}: {e}")
            return {"error": str(e)}

    def update(self, db_name: str, coll: str, filter_query: Dict[str, Any], update_doc: Dict[str, Any], multi: bool = False) -> Dict[str, Any]:
        try:
            collection = self.client[db_name][coll]
            if multi:
                res = collection.update_many(filter_query, update_doc)
            else:
                res = collection.update_one(filter_query, update_doc)
            return {"matched_count": res.matched_count, "modified_count": res.modified_count}
        except OperationFailure as e:
            logger.error(f"Failed to update {db_name}.{coll}: {e}")
            return {"error": str(e)}

    def delete(self, db_name: str, coll: str, filter_query: Dict[str, Any], multi: bool = False) -> Dict[str, Any]:
        try:
            collection = self.client[db_name][coll]
            if multi:
                res = collection.delete_many(filter_query)
            else:
                res = collection.delete_one(filter_query)
            return {"deleted_count": res.deleted_count}
        except OperationFailure as e:
            logger.error(f"Failed to delete from {db_name}.{coll}: {e}")
            return {"error": str(e)}

    def create_index(self, db_name: str, coll: str, keys: List[Tuple[str, int]], unique: bool = False) -> Dict[str, Any]:
        try:
            collection = self.client[db_name][coll]
            name = collection.create_index(keys, unique=unique)
            return {"success": True, "index_name": name}
        except OperationFailure as e:
            logger.error(f"Failed to create index on {db_name}.{coll}: {e}")
            return {"error": str(e)}

    def drop_collection(self, db_name: str, coll: str) -> Dict[str, Any]:
        try:
            self.client[db_name][coll].drop()
            return {"success": True, "dropped": coll}
        except OperationFailure as e:
            logger.error(f"Failed to drop collection {db_name}.{coll}: {e}")
            return {"error": str(e)}

    def drop_database(self, db_name: str) -> Dict[str, Any]:
        try:
            self.client.drop_database(db_name)
            return {"success": True, "dropped": db_name}
        except OperationFailure as e:
            logger.error(f"Failed to drop database {db_name}: {e}")
            return {"error": str(e)}
