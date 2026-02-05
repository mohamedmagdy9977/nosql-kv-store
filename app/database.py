from typing import Any

from pydantic import BaseModel
from pymongo import MongoClient
from pymongo.database import Database


class MongoSettings(BaseModel):
    uri: str = "mongodb://admin:admin123@localhost:27017/?authSource=admin"
    database: str = "fastapi_example"


settings = MongoSettings()

_client: MongoClient | None = None


def get_client() -> MongoClient:
    """Return a singleton MongoClient instance."""
    global _client
    if _client is None:
        _client = MongoClient(settings.uri)
    return _client


def get_db() -> Database:
    """Return the configured database."""
    client = get_client()
    return client[settings.database]


def get_collection(name: str) -> Any:
    """Helper to get a collection by name."""
    db = get_db()
    return db[name]


