"""Mention service for managing @user mentions"""
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
import uuid
import re

from ..models.comment import Mention
from ..models import User


class MentionService:
    """Service for mention operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def extract_mentions(self, text: str) -> List[str]:
        """
        Extract user IDs from @mentions in text
        Supports formats:
        - @user_id (UUID format)
        - @username (will be resolved to user_id)
        """
        # Pattern for @mentions: @word or @uuid
        pattern = r'@([a-zA-Z0-9_-]+)'
        matches = re.findall(pattern, text)
        
        user_ids = []
        for match in matches:
            # Check if it's a UUID
            try:
                uuid.UUID(match)
                user_ids.append(match)
            except ValueError:
                # Try to find user by email prefix or full name
                user = self.find_user_by_identifier(match)
                if user:
                    user_ids.append(str(user.id))
        
        return list(set(user_ids))  # Remove duplicates
    
    def find_user_by_identifier(self, identifier: str) -> Optional[User]:
        """Find user by email prefix, username, or full name"""
        # Try exact email match
        user = self.db.query(User).filter(
            User.email == identifier
        ).first()
        
        if user:
            return user
        
        # Try email prefix (before @)
        user = self.db.query(User).filter(
            User.email.like(f"{identifier}%")
        ).first()
        
        if user:
            return user
        
        # Try full name match (case-insensitive)
        user = self.db.query(User).filter(
            User.full_name.ilike(f"%{identifier}%")
        ).first()
        
        return user
    
    def create_mention(
        self,
        comment_id: str,
        user_id: str,
        mentioned_by: str
    ) -> Optional[Mention]:
        """Create a mention"""
        # Check if mention already exists
        existing = self.db.query(Mention).filter(
            Mention.comment_id == uuid.UUID(comment_id),
            Mention.user_id == uuid.UUID(user_id)
        ).first()
        
        if existing:
            return existing
        
        # Don't create mention if user mentions themselves
        if user_id == mentioned_by:
            return None
        
        mention = Mention(
            id=uuid.uuid4(),
            comment_id=uuid.UUID(comment_id),
            user_id=uuid.UUID(user_id),
            mentioned_by=uuid.UUID(mentioned_by)
        )
        
        self.db.add(mention)
        self.db.commit()
        self.db.refresh(mention)
        
        return mention
    
    def get_user_mentions(
        self,
        user_id: str,
        is_read: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Mention]:
        """Get mentions for a user"""
        query = self.db.query(Mention).filter(
            Mention.user_id == uuid.UUID(user_id)
        )
        
        if is_read is not None:
            query = query.filter(Mention.is_read == is_read)
        
        return query.order_by(Mention.created_at.desc()).limit(limit).offset(offset).all()
    
    def mark_mention_read(self, mention_id: str) -> bool:
        """Mark mention as read"""
        mention = self.db.query(Mention).filter(
            Mention.id == uuid.UUID(mention_id)
        ).first()
        
        if not mention:
            return False
        
        mention.is_read = True
        self.db.commit()
        
        return True
    
    def mark_all_read(self, user_id: str) -> int:
        """Mark all mentions as read for a user"""
        count = self.db.query(Mention).filter(
            Mention.user_id == uuid.UUID(user_id),
            Mention.is_read == False
        ).update({"is_read": True})
        
        self.db.commit()
        return count
    
    def get_unread_count(self, user_id: str) -> int:
        """Get count of unread mentions"""
        return self.db.query(Mention).filter(
            Mention.user_id == uuid.UUID(user_id),
            Mention.is_read == False
        ).count()
    
    def search_mentionable_users(
        self,
        query: str,
        limit: int = 10
    ) -> List[dict]:
        """
        Search users for mention autocomplete
        Returns users matching email or full name
        """
        users = self.db.query(User).filter(
            or_(
                User.email.ilike(f"%{query}%"),
                User.full_name.ilike(f"%{query}%")
            )
        ).limit(limit).all()
        
        return [
            {
                "id": str(user.id),
                "email": user.email,
                "full_name": user.full_name,
                "mention_text": f"@{user.email.split('@')[0]}"
            }
            for user in users
        ]
    
    def get_comment_mentions(self, comment_id: str) -> List[Mention]:
        """Get all mentions in a comment"""
        return self.db.query(Mention).filter(
            Mention.comment_id == uuid.UUID(comment_id)
        ).all()
