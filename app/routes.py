from typing import List

from bson import ObjectId
from fastapi import APIRouter, HTTPException, status
from pymongo import ReturnDocument

from .database import get_db
from . import cassandra_db
from .models import (
    Comment,
    PostCreate,
    PostInDB,
    PostUpdate,
    UserCreate,
    UserInDB,
    UserUpdate,
)

posts_router = APIRouter()
users_router = APIRouter()
admin_router = APIRouter()


def _stringify_mongo_id(doc: dict | None) -> dict | None:
    """Convert Mongo _id ObjectId to string so it matches our Pydantic models."""
    if doc is not None and "_id" in doc and not isinstance(doc["_id"], str):
        doc["_id"] = str(doc["_id"])
    return doc


def _attach_posts_count(user_doc: dict | None) -> dict | None:
    """Add posts_count to user document based on posts.user_id == user _id (string)."""
    if not user_doc:
        return user_doc
    db = get_db()
    user_id_str = user_doc.get("_id")
    if isinstance(user_id_str, str):
        user_doc["posts_count"] = db.posts.count_documents({"user_id": user_id_str})
    else:
        user_doc["posts_count"] = 0
    return user_doc


@admin_router.post(
    "/migrate",
    status_code=status.HTTP_200_OK,
)
def migrate_mongo_to_cassandra() -> dict:
    """
    Copy all MongoDB data to Cassandra (users + posts).
    Cassandra must be running. This will upsert into Cassandra.
    """
    cassandra_db.init_cassandra()
    db = get_db()

    users_copied = 0
    posts_copied = 0

    for user in db.users.find():
        cassandra_db.upsert_user(user)
        users_copied += 1

    for post in db.posts.find():
        cassandra_db.upsert_post(post)
        posts_copied += 1

    return {"users_copied": users_copied, "posts_copied": posts_copied}


@admin_router.get(
    "/get-data-cassandra",
    status_code=status.HTTP_200_OK,
)
def get_data_cassandra() -> dict:
    """
    Get all data from Cassandra (users + posts) in one JSON response.
    """
    try:
        cassandra_db.init_cassandra()
        return cassandra_db.get_all_cassandra_data()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Cassandra not available: {exc}",
        ) from exc


@posts_router.post(
    "/",
    response_model=PostInDB,
    status_code=status.HTTP_201_CREATED,
)
def create_post(payload: PostCreate) -> PostInDB:
    """Create a new post with optional comments."""
    db = get_db()
    result = db.posts.insert_one(payload.model_dump())
    created = _stringify_mongo_id(db.posts.find_one({"_id": result.inserted_id}))
    try:
        cassandra_db.upsert_post({"_id": created["_id"], **payload.model_dump()})
    except Exception as exc:  # noqa: BLE001
        # Best-effort rollback in Mongo if Cassandra write fails
        db.posts.delete_one({"_id": ObjectId(created["_id"])})
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Cassandra write failed: {exc}",
        ) from exc
    return PostInDB.model_validate(created)


@posts_router.get(
    "/",
    response_model=List[PostInDB],
)
def list_posts() -> List[PostInDB]:
    """List all posts."""
    db = get_db()
    posts: List[PostInDB] = []
    for doc in db.posts.find():
        posts.append(PostInDB.model_validate(_stringify_mongo_id(doc)))
    return posts


@posts_router.get(
    "/{post_id}",
    response_model=PostInDB,
)
def get_post(post_id: str) -> PostInDB:
    """Get a single post by its id."""
    db = get_db()
    if not ObjectId.is_valid(post_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid id")
    doc = _stringify_mongo_id(db.posts.find_one({"_id": ObjectId(post_id)}))
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    return PostInDB.model_validate(doc)


@posts_router.put(
    "/{post_id}",
    response_model=PostInDB,
)
def update_post(post_id: str, payload: PostUpdate) -> PostInDB:
    """Update fields of a post, including its comments."""
    db = get_db()
    if not ObjectId.is_valid(post_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid id")

    update_data = {k: v for k, v in payload.model_dump(exclude_unset=True).items()}
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update",
        )

    result = db.posts.find_one_and_update(
        {"_id": ObjectId(post_id)},
        {"$set": update_data},
        return_document=ReturnDocument.AFTER,
    )

    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")

    result = _stringify_mongo_id(result)
    try:
        # Upsert full row in Cassandra based on current Mongo doc
        cassandra_db.upsert_post(db.posts.find_one({"_id": ObjectId(post_id)}))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Cassandra write failed: {exc}",
        ) from exc
    return PostInDB.model_validate(result)


@posts_router.post(
    "/{post_id}/comments",
    response_model=PostInDB,
    status_code=status.HTTP_201_CREATED,
)
def add_comment(post_id: str, comment: Comment) -> PostInDB:
    """Append a comment to a post."""
    db = get_db()
    if not ObjectId.is_valid(post_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid id")

    updated = db.posts.find_one_and_update(
        {"_id": ObjectId(post_id)},
        {"$push": {"comments": comment.model_dump()}},
        return_document=ReturnDocument.AFTER,
    )

    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")

    updated = _stringify_mongo_id(updated)
    try:
        cassandra_db.upsert_post(db.posts.find_one({"_id": ObjectId(post_id)}))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Cassandra write failed: {exc}",
        ) from exc
    return PostInDB.model_validate(updated)


@posts_router.delete(
    "/{post_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_post(post_id: str) -> None:
    """Delete a post by its id."""
    db = get_db()
    if not ObjectId.is_valid(post_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid id")

    result = db.posts.delete_one({"_id": ObjectId(post_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")

    try:
        cassandra_db.delete_post(post_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Cassandra delete failed: {exc}",
        ) from exc

    return None


@users_router.post(
    "/",
    response_model=UserInDB,
    status_code=status.HTTP_201_CREATED,
)
def create_user(payload: UserCreate) -> UserInDB:
    """Create a new user."""
    db = get_db()
    result = db.users.insert_one(payload.model_dump())
    created = _attach_posts_count(
        _stringify_mongo_id(db.users.find_one({"_id": result.inserted_id}))
    )
    try:
        cassandra_db.upsert_user({"_id": created["_id"], **payload.model_dump()})
    except Exception as exc:  # noqa: BLE001
        db.users.delete_one({"_id": ObjectId(created["_id"])})
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Cassandra write failed: {exc}",
        ) from exc
    return UserInDB.model_validate(created)


@users_router.get(
    "/",
    response_model=List[UserInDB],
)
def list_users() -> List[UserInDB]:
    """List all users."""
    db = get_db()
    users: List[UserInDB] = []
    for doc in db.users.find():
        users.append(
            UserInDB.model_validate(_attach_posts_count(_stringify_mongo_id(doc)))
        )
    return users


@users_router.get(
    "/{user_id}",
    response_model=UserInDB,
)
def get_user(user_id: str) -> UserInDB:
    """Get a single user by id."""
    db = get_db()
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid id")
    doc = _attach_posts_count(
        _stringify_mongo_id(db.users.find_one({"_id": ObjectId(user_id)}))
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserInDB.model_validate(doc)


@users_router.put(
    "/{user_id}",
    response_model=UserInDB,
)
def update_user(user_id: str, payload: UserUpdate) -> UserInDB:
    """Update a user's details."""
    db = get_db()
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid id")

    update_data = {k: v for k, v in payload.model_dump(exclude_unset=True).items()}
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update",
        )

    result = db.users.find_one_and_update(
        {"_id": ObjectId(user_id)},
        {"$set": update_data},
        return_document=ReturnDocument.AFTER,
    )

    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    result = _stringify_mongo_id(result)
    try:
        cassandra_db.upsert_user(db.users.find_one({"_id": ObjectId(user_id)}))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Cassandra write failed: {exc}",
        ) from exc
    return UserInDB.model_validate(_attach_posts_count(result))


@users_router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_user(user_id: str) -> None:
    """Delete a user by id."""
    db = get_db()
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid id")

    result = db.users.delete_one({"_id": ObjectId(user_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    try:
        cassandra_db.delete_user(user_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Cassandra delete failed: {exc}",
        ) from exc

    return None


