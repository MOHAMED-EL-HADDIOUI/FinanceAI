"""Comment API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel

from ...database import get_db
from ...services.comment_service import CommentService
from ...services.auth_service import get_current_user
from ...models import User


router = APIRouter(prefix="/api/v1/comments", tags=["comments"])


# Request models
class CommentCreate(BaseModel):
    document_id: str
    content: str
    comment_type: str = "regular"
    parent_id: Optional[str] = None
    location_start: Optional[int] = None
    location_end: Optional[int] = None
    location_context: Optional[str] = None


class CommentUpdate(BaseModel):
    content: Optional[str] = None
    comment_type: Optional[str] = None


class ReactionCreate(BaseModel):
    emoji: str


# Endpoints
@router.post("", status_code=status.HTTP_201_CREATED)
def create_comment(
    data: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new comment"""
    service = CommentService(db)
    comment = service.create_comment(
        document_id=data.document_id,
        user_id=str(current_user.id),
        content=data.content,
        comment_type=data.comment_type,
        parent_id=data.parent_id,
        location_start=data.location_start,
        location_end=data.location_end,
        location_context=data.location_context
    )
    
    return comment.to_dict(include_replies=True, include_reactions=True)


@router.get("/document/{document_id}")
def get_document_comments(
    document_id: str,
    comment_type: Optional[str] = None,
    is_resolved: Optional[bool] = None,
    only_root: bool = True,
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get comments for a document"""
    service = CommentService(db)
    comments = service.get_document_comments(
        document_id=document_id,
        comment_type=comment_type,
        is_resolved=is_resolved,
        only_root=only_root,
        limit=limit,
        offset=offset
    )
    
    return [c.to_dict(include_replies=True, include_reactions=True) for c in comments]


@router.get("/{comment_id}")
def get_comment(
    comment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific comment"""
    service = CommentService(db)
    comment = service.get_comment_with_details(comment_id)
    
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    return comment.to_dict(include_replies=True, include_reactions=True)


@router.put("/{comment_id}")
def update_comment(
    comment_id: str,
    data: CommentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a comment"""
    service = CommentService(db)
    comment = service.update_comment(
        comment_id=comment_id,
        user_id=str(current_user.id),
        content=data.content,
        comment_type=data.comment_type
    )
    
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found or unauthorized")
    
    return comment.to_dict(include_replies=True, include_reactions=True)


@router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(
    comment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a comment"""
    service = CommentService(db)
    success = service.delete_comment(comment_id, str(current_user.id))
    
    if not success:
        raise HTTPException(status_code=404, detail="Comment not found or unauthorized")


@router.post("/{comment_id}/resolve")
def resolve_comment(
    comment_id: str,
    resolved: bool = True,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark comment as resolved/unresolved"""
    service = CommentService(db)
    comment = service.resolve_comment(comment_id, str(current_user.id), resolved)
    
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    return comment.to_dict(include_replies=True, include_reactions=True)


@router.post("/{comment_id}/pin")
def pin_comment(
    comment_id: str,
    pinned: bool = True,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Pin/unpin a comment"""
    service = CommentService(db)
    comment = service.pin_comment(comment_id, pinned)
    
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    return comment.to_dict(include_replies=True, include_reactions=True)


@router.post("/{comment_id}/reactions", status_code=status.HTTP_201_CREATED)
def add_reaction(
    comment_id: str,
    data: ReactionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add reaction to comment"""
    service = CommentService(db)
    reaction = service.add_reaction(comment_id, str(current_user.id), data.emoji)
    
    if not reaction:
        raise HTTPException(status_code=400, detail="Failed to add reaction")
    
    return reaction.to_dict()


@router.delete("/{comment_id}/reactions/{emoji}", status_code=status.HTTP_204_NO_CONTENT)
def remove_reaction(
    comment_id: str,
    emoji: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove reaction from comment"""
    service = CommentService(db)
    success = service.remove_reaction(comment_id, str(current_user.id), emoji)
    
    if not success:
        raise HTTPException(status_code=404, detail="Reaction not found")


@router.get("/document/{document_id}/stats")
def get_comment_stats(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get comment statistics for a document"""
    service = CommentService(db)
    return service.get_comment_stats(document_id)


@router.get("/user/{user_id}")
def get_user_comments(
    user_id: str,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get comments by user"""
    service = CommentService(db)
    comments = service.get_user_comments(user_id, limit, offset)
    
    return [c.to_dict() for c in comments]


@router.get("/document/{document_id}/search")
def search_comments(
    document_id: str,
    q: str,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Search comments by content"""
    service = CommentService(db)
    comments = service.search_comments(document_id, q, limit)
    
    return [c.to_dict() for c in comments]
