from datetime import datetime
from typing import List, Optional

from bson import ObjectId
from pydantic import BaseModel, Field, computed_field


class Comment(BaseModel):
    user_id: str = Field(..., description="ID of the user who wrote the comment")
    content: str = Field(..., description="Comment content")


class PostBase(BaseModel):
    user_name: str = Field(..., description="Name of the post owner")
    user_id: str = Field(..., description="ID of the post owner")
    content: str = Field(..., description="Post content")
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="When the post was created",
    )
    comments: List[Comment] = Field(
        default_factory=list,
        description="List of comments on this post",
    )


class PostCreate(PostBase):
    """Payload for creating a post."""


class PostUpdate(BaseModel):
    """Payload for updating a post (all fields optional)."""

    user_name: Optional[str] = None
    user_id: Optional[str] = None
    content: Optional[str] = None
    comments: Optional[List[Comment]] = None


class PostInDB(PostBase):
    # Store MongoDB _id as string in API responses
    id: str = Field(alias="_id")

    @computed_field  # type: ignore[misc]
    @property
    def comments_count(self) -> int:
        return len(self.comments)

    class Config:
        json_encoders = {ObjectId: str}
        populate_by_name = True


class UserBase(BaseModel):
    name: str = Field(..., description="User's display name")
    email: Optional[str] = Field(None, description="User email (optional)")


class UserCreate(UserBase):
    """Payload for creating a user."""


class UserUpdate(BaseModel):
    """Payload for updating a user."""

    name: Optional[str] = None
    email: Optional[str] = None


class UserInDB(UserBase):
    # Store MongoDB _id as string in API responses
    id: str = Field(alias="_id")
    posts_count: int = Field(0, description="How many posts this user has")

    class Config:
        json_encoders = {ObjectId: str}
        populate_by_name = True

