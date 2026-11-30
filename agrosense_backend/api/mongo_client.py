import os
import certifi
import logging
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

MONGO_URI = os.getenv("MONGO_URI")

_client = None
_db = None
_connection_failed = False


def _init_mongo():
    global _client, _db, _connection_failed

    if _db is not None:
        return _db
    if _connection_failed:
        return None
    if not MONGO_URI:
        logger.warning("MONGO_URI is not set in environment variables; MongoDB features will be disabled.")
        _connection_failed = True
        return None

    try:
        _client = MongoClient(
            MONGO_URI.strip(),
            tlsCAFile=certifi.where(),
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
        )
        _client.admin.command("ping")
        db_name = os.getenv("DATABASE_NAME", "AgroSense").strip() or "AgroSense"
        _db = _client[db_name]
        logger.info("MongoDB connected successfully")
        return _db
    except Exception as e:
        logger.warning(f"Could not connect to MongoDB: {e}")
        _connection_failed = True
        _client = None
        _db = None
        return None


def get_db(raise_on_missing: bool = False):
    """Return the `db` instance lazily, or None if not available."""
    db = _init_mongo()
    if db is None and raise_on_missing:
        raise RuntimeError("MongoDB is not available")
    return db


def is_mongo_available():
    """Check if MongoDB is available."""
    return _init_mongo() is not None
