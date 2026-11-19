"""Comment service for managing document comments"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_, desc
import uuid
import re

from ..models.comment import Comment, CommentReaction
from ..services.mention_service import MentionService
from ..services.notification_service import NotificationService


class CommentService:
    """Service for comment operations"""
    
    def __init__(self, db: Session):
        self.db = db
        self.mention_service = MentionService(db)
        self.notification_service = NotificationService(db)
    
    def create_comment(
        self,
        document_id: str,
        user_id: str,
        content: str,
        comment_type: str = "regular",
        parent_id: Optional[str] = None,
        location_start: Optional[int] = None,
        location_end: Optional[int] = None,
        location_context: Optional[str] = None,
    ) -> Comment:
        """Create a new comment"""
        comment = Comment(
            id=uuid.uuid4(),
            document_id=uuid.UUID(document_id),
            user_id=uuid.UUID(user_id),
            content=content,
            comment_type=comment_type,
            parent_id=uuid.UUID(parent_id) if parent_id else None,
            location_start=location_start,
            location_end=location_end,
            location_context=location_context,
        )
        
        self.db.add(comment)
        self.db.commit()
        self.db.refresh(comment)
        
        # Process mentions
        mentioned_users = self.mention_service.extract_mentions(content)
        for mentioned_user_id in mentioned_users:
            self.mention_service.create_mention(
                comment_id=str(comment.id),
                user_id=mentioned_user_id,
                mentioned_by=user_id
            )
        
        # Create notifications for mentions
        for mentioned_user_id in mentioned_users:
            self.notification_service.create_mention_notification(
                user_id=mentioned_user_id,
                comment_id=str(comment.id),
                document_id=document_id,
                triggered_by=user_id
            )
        
        # If it's a reply, notify parent comment author
        if parent_id:
            parent_comment = self.get_comment(parent_id)
            if parent_comment and str(parent_comment.user_id) != user_id:
                self.notification_service.create_reply_notification(
                    user_id=str(parent_comment.user_id),
                    comment_id=str(comment.id),
                    document_id=document_id,
                    triggered_by=user_id
                )
        
        return comment
    
    def get_comment(self, comment_id: str) -> Optional[Comment]:
        """Get comment by ID"""
        return self.db.query(Comment).filter(
            Comment.id == uuid.UUID(comment_id),
            Comment.is_deleted == False
        ).first()
    
    def get_comment_with_details(self, comment_id: str) -> Optional[Comment]:
        """Get comment with author, replies, and reactions"""
        return self.db.query(Comment).options(
            joinedload(Comment.author),
            joinedload(Comment.replies),
            joinedload(Comment.reactions)
        ).filter(
            Comment.id == uuid.UUID(comment_id),
            Comment.is_deleted == False
        ).first()
    
    def get_document_comments(
        self,
        document_id: str,
        comment_type: Optional[str] = None,
        is_resolved: Optional[bool] = None,
        only_root: bool = True,
        limit: int = 100,
        offset: int = 0
    ) -> List[Comment]:
        """Get comments for a document"""
        query = self.db.query(Comment).options(
            joinedload(Comment.author),
            joinedload(Comment.replies),
            joinedload(Comment.reactions)
        ).filter(
            Comment.document_id == uuid.UUID(document_id),
            Comment.is_deleted == False
        )
        
        # Filter by comment type
        if comment_type:
            query = query.filter(Comment.comment_type == comment_type)
        
        # Filter by resolution status
        if is_resolved is not None:
            query = query.filter(Comment.is_resolved == is_resolved)
        
        # Only root comments (no parent)
        if only_root:
            query = query.filter(Comment.parent_id == None)
        
        # Order by pinned first, then creation date
        query = query.order_by(
            desc(Comment.is_pinned),
            desc(Comment.created_at)
        )
        
        return query.limit(limit).offset(offset).all()
    
    def update_comment(
        self,
        comment_id: str,
        user_id: str,
        content: Optional[str] = None,
        comment_type: Optional[str] = None
    ) -> Optional[Comment]:
        """Update comment content or type"""
        comment = self.get_comment(comment_id)
        if not comment:
            return None
        
        # Check if user owns the comment
        if str(comment.user_id) != user_id:
            return None
        
        if content is not None:
            # Process new mentions
            old_mentions = self.mention_service.extract_mentions(comment.content)
            new_mentions = self.mention_service.extract_mentions(content)
            
            # Find newly mentioned users
            newly_mentioned = set(new_mentions) - set(old_mentions)
            for mentioned_user_id in newly_mentioned:
                # Create mention if doesn't exist
                self.mention_service.create_mention(
                    comment_id=comment_id,
                    user_id=mentioned_user_id,
                    mentioned_by=user_id
                )
                # Send notification
                self.notification_service.create_mention_notification(
                    user_id=mentioned_user_id,
                    comment_id=comment_id,
                    document_id=str(comment.document_id),
                    triggered_by=user_id
                )
            
            comment.content = content
        
        if comment_type is not None:
            comment.comment_type = comment_type
        
        comment.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(comment)
        
        return comment
    
    def delete_comment(self, comment_id: str, user_id: str) -> bool:
        """Soft delete a comment"""
        comment = self.get_comment(comment_id)
        if not comment:
            return False
        
        # Check if user owns the comment
        if str(comment.user_id) != user_id:
            return False
        
        comment.is_deleted = True
        comment.updated_at = datetime.utcnow()
        self.db.commit()
        
        return True
    
    def resolve_comment(
        self,
        comment_id: str,
        user_id: str,
        resolved: bool = True
    ) -> Optional[Comment]:
        """Mark comment as resolved or unresolved"""
        comment = self.get_comment(comment_id)
        if not comment:
            return None
        
        comment.is_resolved = resolved
        if resolved:
            comment.resolved_by = uuid.UUID(user_id)
            comment.resolved_at = datetime.utcnow().isoformat()
            
            # Notify comment author
            if str(comment.user_id) != user_id:
                self.notification_service.create_resolved_notification(
                    user_id=str(comment.user_id),
                    comment_id=comment_id,
                    document_id=str(comment.document_id),
                    triggered_by=user_id
                )
        else:
            comment.resolved_by = None
            comment.resolved_at = None
        
        comment.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(comment)
        
        return comment
    
    def pin_comment(
        self,
        comment_id: str,
        pinned: bool = True
    ) -> Optional[Comment]:
        """Pin or unpin a comment"""
        comment = self.get_comment(comment_id)
        if not comment:
            return None
        
        comment.is_pinned = pinned
        comment.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(comment)
        
        return comment
    
    def add_reaction(
        self,
        comment_id: str,
        user_id: str,
        emoji: str
    ) -> Optional[CommentReaction]:
        """Add reaction to comment"""
        # Check if reaction already exists
        existing = self.db.query(CommentReaction).filter(
            CommentReaction.comment_id == uuid.UUID(comment_id),
            CommentReaction.user_id == uuid.UUID(user_id),
            CommentReaction.emoji == emoji
        ).first()
        
        if existing:
            return existing
        
        reaction = CommentReaction(
            id=uuid.uuid4(),
            comment_id=uuid.UUID(comment_id),
            user_id=uuid.UUID(user_id),
            emoji=emoji
        )
        
        self.db.add(reaction)
        self.db.commit()
        self.db.refresh(reaction)
        
        # Notify comment author
        comment = self.get_comment(comment_id)
        if comment and str(comment.user_id) != user_id:
            self.notification_service.create_reaction_notification(
                user_id=str(comment.user_id),
                comment_id=comment_id,
                document_id=str(comment.document_id),
                triggered_by=user_id,
                emoji=emoji
            )
        
        return reaction
    
    def remove_reaction(
        self,
        comment_id: str,
        user_id: str,
        emoji: str
    ) -> bool:
        """Remove reaction from comment"""
        reaction = self.db.query(CommentReaction).filter(
            CommentReaction.comment_id == uuid.UUID(comment_id),
            CommentReaction.user_id == uuid.UUID(user_id),
            CommentReaction.emoji == emoji
        ).first()
        
        if not reaction:
            return False
        
        self.db.delete(reaction)
        self.db.commit()
        
        return True
    
    def get_comment_reactions(self, comment_id: str) -> List[Dict[str, Any]]:
        """Get aggregated reactions for a comment"""
        reactions = self.db.query(CommentReaction).filter(
            CommentReaction.comment_id == uuid.UUID(comment_id)
        ).all()
        
        # Group by emoji
        reactions_grouped = {}
        for reaction in reactions:
            if reaction.emoji not in reactions_grouped:
                reactions_grouped[reaction.emoji] = {
                    "emoji": reaction.emoji,
                    "count": 0,
                    "users": []
                }
            reactions_grouped[reaction.emoji]["count"] += 1
            reactions_grouped[reaction.emoji]["users"].append(str(reaction.user_id))
        
        return list(reactions_grouped.values())
    
    def get_user_comments(
        self,
        user_id: str,
        limit: int = 50,
        offset: int = 0
    ) -> List[Comment]:
        """Get comments by user"""
        return self.db.query(Comment).options(
            joinedload(Comment.author),
            joinedload(Comment.document)
        ).filter(
            Comment.user_id == uuid.UUID(user_id),
            Comment.is_deleted == False
        ).order_by(desc(Comment.created_at)).limit(limit).offset(offset).all()
    
    def search_comments(
        self,
        document_id: str,
        query: str,
        limit: int = 50
    ) -> List[Comment]:
        """Search comments by content"""
        return self.db.query(Comment).options(
            joinedload(Comment.author)
        ).filter(
            Comment.document_id == uuid.UUID(document_id),
            Comment.is_deleted == False,
            Comment.content.ilike(f"%{query}%")
        ).order_by(desc(Comment.created_at)).limit(limit).all()
    
    def get_comment_stats(self, document_id: str) -> Dict[str, Any]:
        """Get comment statistics for a document"""
        total = self.db.query(Comment).filter(
            Comment.document_id == uuid.UUID(document_id),
            Comment.is_deleted == False
        ).count()
        
        resolved = self.db.query(Comment).filter(
            Comment.document_id == uuid.UUID(document_id),
            Comment.is_deleted == False,
            Comment.is_resolved == True
        ).count()
        
        unresolved = total - resolved
        
        by_type = {}
        types = ["regular", "suggestion", "question", "issue"]
        for comment_type in types:
            count = self.db.query(Comment).filter(
                Comment.document_id == uuid.UUID(document_id),
                Comment.is_deleted == False,
                Comment.comment_type == comment_type
            ).count()
            by_type[comment_type] = count
        
        return {
            "total_comments": total,
            "resolved": resolved,
            "unresolved": unresolved,
            "by_type": by_type
        }
