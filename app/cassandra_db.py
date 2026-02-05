from __future__ import annotations

import json
import time
from datetime import datetime
from typing import Any

from cassandra.cluster import Cluster, Session
from cassandra.query import SimpleStatement
from pydantic import BaseModel


class CassandraSettings(BaseModel):
    hosts: list[str] = ["127.0.0.1"]
    port: int = 9042
    keyspace: str = "fastapi_example"


settings = CassandraSettings()

_cluster: Cluster | None = None
_session: Session | None = None


def get_session() -> Session:
    global _cluster, _session
    if _session is None:
        _cluster = Cluster(settings.hosts, port=settings.port)
        _session = _cluster.connect()
    return _session


def init_cassandra(max_wait_seconds: int = 60) -> None:
    """
    Connect to Cassandra and ensure keyspace/tables exist.
    Retries for a bit because Cassandra can take time to start (Docker).
    """
    deadline = time.time() + max_wait_seconds
    last_err: Exception | None = None

    while time.time() < deadline:
        try:
            session = get_session()

            session.execute(
                SimpleStatement(
                    f"""
                    CREATE KEYSPACE IF NOT EXISTS {settings.keyspace}
                    WITH replication = {{'class': 'SimpleStrategy', 'replication_factor': 1}};
                    """
                )
            )
            session.set_keyspace(settings.keyspace)

            session.execute(
                SimpleStatement(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        id text PRIMARY KEY,
                        name text,
                        email text
                    );
                    """
                )
            )

            # comments stored as JSON strings for simplicity
            session.execute(
                SimpleStatement(
                    """
                    CREATE TABLE IF NOT EXISTS posts (
                        id text PRIMARY KEY,
                        user_id text,
                        user_name text,
                        content text,
                        created_at timestamp,
                        comments list<text>
                    );
                    """
                )
            )

            return
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            time.sleep(2)

    raise RuntimeError(f"Cassandra not ready after {max_wait_seconds}s: {last_err}")


def _comments_to_json_list(comments: Any) -> list[str]:
    if not comments:
        return []
    out: list[str] = []
    for c in comments:
        if isinstance(c, str):
            out.append(c)
        elif isinstance(c, dict):
            out.append(json.dumps(c, ensure_ascii=False))
        else:
            out.append(json.dumps({"value": c}, ensure_ascii=False))
    return out


def upsert_user(user_doc: dict) -> None:
    session = get_session()
    session.set_keyspace(settings.keyspace)
    session.execute(
        "INSERT INTO users (id, name, email) VALUES (%s, %s, %s)",
        (
            str(user_doc["_id"]),
            user_doc.get("name"),
            user_doc.get("email"),
        ),
    )


def delete_user(user_id: str) -> None:
    session = get_session()
    session.set_keyspace(settings.keyspace)
    session.execute("DELETE FROM users WHERE id=%s", (user_id,))


def upsert_post(post_doc: dict) -> None:
    session = get_session()
    session.set_keyspace(settings.keyspace)

    created_at = post_doc.get("created_at")
    if isinstance(created_at, str):
        try:
            created_at = datetime.fromisoformat(created_at)
        except Exception:  # noqa: BLE001
            created_at = None

    session.execute(
        "INSERT INTO posts (id, user_id, user_name, content, created_at, comments) VALUES (%s, %s, %s, %s, %s, %s)",
        (
            str(post_doc["_id"]),
            post_doc.get("user_id"),
            post_doc.get("user_name"),
            post_doc.get("content"),
            created_at,
            _comments_to_json_list(post_doc.get("comments")),
        ),
    )


def delete_post(post_id: str) -> None:
    session = get_session()
    session.set_keyspace(settings.keyspace)
    session.execute("DELETE FROM posts WHERE id=%s", (post_id,))


def get_all_cassandra_data() -> dict:
    """Fetch all users and posts from Cassandra and return as a single JSON dict."""
    session = get_session()
    session.set_keyspace(settings.keyspace)

    # Fetch all users
    users_result = session.execute("SELECT id, name, email FROM users")
    users = []
    for row in users_result:
        users.append({
            "id": row.id,
            "name": row.name,
            "email": row.email,
        })

    # Fetch all posts
    posts_result = session.execute(
        "SELECT id, user_id, user_name, content, created_at, comments FROM posts"
    )
    posts = []
    for row in posts_result:
        # Parse comments (stored as list of JSON strings)
        comments_parsed = []
        if row.comments:
            for comment_json_str in row.comments:
                try:
                    comments_parsed.append(json.loads(comment_json_str))
                except Exception:  # noqa: BLE001
                    # If parsing fails, keep as string
                    comments_parsed.append({"raw": comment_json_str})

        posts.append({
            "id": row.id,
            "user_id": row.user_id,
            "user_name": row.user_name,
            "content": row.content,
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "comments": comments_parsed,
        })

    return {
        "users": users,
        "posts": posts,
        "users_count": len(users),
        "posts_count": len(posts),
    }

