from src import config
from src.data_access.base import DatabaseAccessor
from src.data_access.pymongo_adapter import PyMongoAdapter

_accessor_instance: DatabaseAccessor | None = None

def get_accessor() -> DatabaseAccessor:
    """
    Returns the active data access backend based on configuration.
    Currently supports 'pymongo' for direct database access.
    """
    global _accessor_instance
    if _accessor_instance is not None:
        return _accessor_instance

    if config.DATA_BACKEND == "pymongo":
        _accessor_instance = PyMongoAdapter(config.MONGODB_URI)
        return _accessor_instance
    
    raise ValueError(f"Unknown data backend: {config.DATA_BACKEND}")
