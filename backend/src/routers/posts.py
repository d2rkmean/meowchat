from fastapi import APIRouter, HTTPException, status, Depends, Query, UploadFile, File
from beanie import PydanticObjectId
from src.models.api import (
    UploadPostRequest,
    PostResponse,
    SendCommentRequest,
    EditCommentRequest,
    CommentResponse,
)
import os
import shutil
from src.models.database import User, Post, Comment
from src.utils.auth import get_current_user
from loguru import logger
from typing import Optional
from ..config import config
router = APIRouter(prefix="/posts")


def _serialize_post(post: Post, current_username: str) -> PostResponse:
    return PostResponse(
        post_id=str(post.id),
        author_username=post.author_username,
        content=post.content,
        media_url=post.media_url,
        likes=len(post.likes),
        liked_by_me=current_username in post.likes,
        created_at=post.created_at,
    )


def _serialize_comment(comment: Comment) -> CommentResponse:
    return CommentResponse(
        comment_id=str(comment.id),
        post_id=str(comment.post_id),
        author_username=comment.author_username,
        content=comment.content,
        created_at=comment.created_at,
        edited=comment.edited,
    )


async def _get_post_or_404(post_id: str) -> Post:
    try:
        oid = PydanticObjectId(post_id)
    except Exception:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "INVALID_POST_ID")
    post = await Post.get(oid)
    if not post:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "POST_NOT_FOUND")
    return post

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload_media", status_code=status.HTTP_201_CREATED)
async def upload_media(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    if file.content_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="INVALID_FILE_TYPE"
        )
    
    import uuid
    file_extension = file.filename.split(".")[-1]
    unique_filename = f"{uuid.uuid4()}.{file_extension}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        logger.error(f"Failed to save file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail="FILE_SAVE_ERROR"
        )
    finally:
        file.file.close()

    media_url = f"{config.ENDPOINT}/static/{unique_filename}"
    
    logger.info(f"User {current_user.username} uploaded media {unique_filename}")
    
    return {"url": media_url}

@router.post(
    "/upload_post", response_model=PostResponse, status_code=status.HTTP_201_CREATED
)
async def upload_post(
    data: UploadPostRequest,
    current_user: User = Depends(get_current_user),
) -> PostResponse:
    post = Post(
        author_username=current_user.username,
        content=data.content,
        media_url=data.media_url,
    )
    await post.insert()
    logger.info(f"User {current_user.username} created post {post.id}")
    return _serialize_post(post, current_user.username)


@router.delete("/delete_post", status_code=status.HTTP_200_OK)
async def delete_post(
    post_id: str,
    current_user: User = Depends(get_current_user),
) -> dict:
    post = await _get_post_or_404(post_id)
    if post.author_username != current_user.username:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "NOT_YOUR_POST")
    await Comment.find(Comment.post_id == post.id).delete()
    await post.delete()
    logger.info(f"User {current_user.username} deleted post {post_id}")
    return {"success": True}


@router.get("/get_feed", response_model=list[PostResponse])
async def get_feed(
    skip: int = 0,
    limit: int = Query(default=10, le=10),
    username: Optional[str] = None,
    current_user: User = Depends(get_current_user),
) -> list[PostResponse]:
    query = Post.find(Post.author_username == username) if username else Post.find()
    posts = await query.sort("-created_at").skip(skip).limit(limit).to_list()
    return [_serialize_post(p, current_user.username) for p in posts]

@router.post("/like", status_code=status.HTTP_200_OK)
async def like_post(
    post_id: str,
    current_user: User = Depends(get_current_user),
) -> dict:
    post = await _get_post_or_404(post_id)
    if current_user.username in post.likes:
        post.likes.remove(current_user.username)
        action = "unliked"
    else:
        post.likes.append(current_user.username)
        action = "liked"
    await post.save()
    return {"action": action, "likes": len(post.likes)}


@router.post(
    "/send_comment", response_model=CommentResponse, status_code=status.HTTP_201_CREATED
)
async def send_comment(
    data: SendCommentRequest,
    current_user: User = Depends(get_current_user),
) -> CommentResponse:
    post = await _get_post_or_404(data.post_id)
    comment = Comment(
        post_id=post.id,
        author_username=current_user.username,
        content=data.content,
    )
    await comment.insert()
    return _serialize_comment(comment)


@router.patch("/edit_comment", response_model=CommentResponse)
async def edit_comment(
    data: EditCommentRequest,
    current_user: User = Depends(get_current_user),
) -> CommentResponse:
    try:
        oid = PydanticObjectId(data.comment_id)
    except Exception:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "INVALID_COMMENT_ID")
    comment = await Comment.get(oid)
    if not comment:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "COMMENT_NOT_FOUND")
    if comment.author_username != current_user.username:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "NOT_YOUR_COMMENT")
    comment.content = data.content
    comment.edited = True
    await comment.save()
    return _serialize_comment(comment)

@router.get("/get_comments", response_model=list[CommentResponse])
async def get_comments(
    post_id: str,
    current_user: User = Depends(get_current_user),
) -> list[CommentResponse]:
    try:
        oid = PydanticObjectId(post_id)
    except Exception:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "INVALID_POST_ID")
    comments = await Comment.find(Comment.post_id == oid).sort("+created_at").to_list()
    return [_serialize_comment(c) for c in comments]