"""Document version control service."""
import hashlib
import difflib
from datetime import datetime
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_, or_

from backend.app.models.version import (
    DocumentVersion,
    VersionTag,
    VersionDiff,
    VersionConflict
)
from backend.app.models.document import Document


class VersionService:
    """Service for document version control operations."""
    
    @staticmethod
    def compute_content_hash(content: str) -> str:
        """Compute SHA-256 hash of content."""
        return hashlib.sha256(content.encode('utf-8')).hexdigest()
    
    @staticmethod
    def compute_changes_summary(old_content: str, new_content: str) -> Dict[str, int]:
        """Compute change statistics between two versions."""
        old_lines = old_content.splitlines()
        new_lines = new_content.splitlines()
        
        diff = list(difflib.unified_diff(old_lines, new_lines, lineterm=''))
        
        lines_added = sum(1 for line in diff if line.startswith('+') and not line.startswith('+++'))
        lines_removed = sum(1 for line in diff if line.startswith('-') and not line.startswith('---'))
        
        chars_added = len(new_content) - len(old_content) if len(new_content) > len(old_content) else 0
        chars_removed = len(old_content) - len(new_content) if len(old_content) > len(new_content) else 0
        
        return {
            "lines_added": lines_added,
            "lines_removed": lines_removed,
            "lines_changed": min(lines_added, lines_removed),
            "chars_added": chars_added,
            "chars_removed": chars_removed,
        }
    
    @staticmethod
    def create_version(
        db: Session,
        document_id: str,
        content: str,
        created_by: str,
        version_type: str = "auto",
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        parent_version_id: Optional[str] = None
    ) -> DocumentVersion:
        """Create a new document version."""
        # Get document
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            raise ValueError(f"Document {document_id} not found")
        
        # Get latest version number
        latest_version = db.query(DocumentVersion)\
            .filter(DocumentVersion.document_id == document_id)\
            .order_by(desc(DocumentVersion.version_number))\
            .first()
        
        version_number = (latest_version.version_number + 1) if latest_version else 1
        
        # Compute hash and size
        content_hash = VersionService.compute_content_hash(content)
        content_size = len(content.encode('utf-8'))
        
        # Check for duplicate content (deduplication)
        existing_version = db.query(DocumentVersion)\
            .filter(
                DocumentVersion.document_id == document_id,
                DocumentVersion.content_hash == content_hash
            ).first()
        
        if existing_version and version_type == "auto":
            # Content unchanged, return existing version
            return existing_version
        
        # Compute changes from previous version
        changes_summary = {}
        if latest_version:
            changes_summary = VersionService.compute_changes_summary(
                latest_version.content,
                content
            )
        
        # Mark previous current version as not current
        if latest_version and latest_version.is_current:
            latest_version.is_current = False
            db.add(latest_version)
        
        # Create new version
        version = DocumentVersion(
            document_id=document_id,
            version_number=version_number,
            content=content,
            content_hash=content_hash,
            content_size=content_size,
            metadata={
                "title": document.title,
                "category": document.category,
                "tags": document.tags or [],
            },
            version_type=version_type,
            description=description,
            tags=tags or [],
            created_by=created_by,
            created_at=datetime.utcnow(),
            changes_summary=changes_summary,
            parent_version_id=parent_version_id or (latest_version.id if latest_version else None),
            is_current=True,
            is_tagged=bool(tags),
            is_conflict_resolved=True,
        )
        
        db.add(version)
        db.commit()
        db.refresh(version)
        
        return version
    
    @staticmethod
    def get_version(db: Session, version_id: str) -> Optional[DocumentVersion]:
        """Get version by ID."""
        return db.query(DocumentVersion).filter(DocumentVersion.id == version_id).first()
    
    @staticmethod
    def get_version_by_number(
        db: Session,
        document_id: str,
        version_number: int
    ) -> Optional[DocumentVersion]:
        """Get version by document ID and version number."""
        return db.query(DocumentVersion).filter(
            DocumentVersion.document_id == document_id,
            DocumentVersion.version_number == version_number
        ).first()
    
    @staticmethod
    def get_current_version(db: Session, document_id: str) -> Optional[DocumentVersion]:
        """Get current version of a document."""
        return db.query(DocumentVersion).filter(
            DocumentVersion.document_id == document_id,
            DocumentVersion.is_current == True
        ).first()
    
    @staticmethod
    def list_versions(
        db: Session,
        document_id: str,
        limit: int = 50,
        offset: int = 0,
        include_content: bool = False
    ) -> List[DocumentVersion]:
        """List versions for a document."""
        query = db.query(DocumentVersion).filter(
            DocumentVersion.document_id == document_id
        ).order_by(desc(DocumentVersion.version_number))
        
        versions = query.limit(limit).offset(offset).all()
        
        # Optionally exclude content for performance
        if not include_content:
            for version in versions:
                version.content = None
        
        return versions
    
    @staticmethod
    def restore_version(
        db: Session,
        version_id: str,
        restored_by: str,
        description: Optional[str] = None
    ) -> DocumentVersion:
        """Restore a previous version (creates new version with old content)."""
        # Get version to restore
        old_version = VersionService.get_version(db, version_id)
        if not old_version:
            raise ValueError(f"Version {version_id} not found")
        
        # Create new version with old content
        restore_description = description or f"Restored from version {old_version.version_number}"
        
        new_version = VersionService.create_version(
            db=db,
            document_id=old_version.document_id,
            content=old_version.content,
            created_by=restored_by,
            version_type="manual",
            description=restore_description,
            tags=["restored"],
            parent_version_id=version_id
        )
        
        # Update document content
        document = db.query(Document).filter(Document.id == old_version.document_id).first()
        if document:
            document.content = old_version.content
            document.updated_at = datetime.utcnow()
            db.add(document)
            db.commit()
        
        return new_version
    
    @staticmethod
    def generate_diff(
        db: Session,
        version_id: str,
        compared_to_version_id: str,
        generated_by: str,
        diff_type: str = "unified"
    ) -> VersionDiff:
        """Generate diff between two versions."""
        # Get versions
        version = VersionService.get_version(db, version_id)
        compared_version = VersionService.get_version(db, compared_to_version_id)
        
        if not version or not compared_version:
            raise ValueError("One or both versions not found")
        
        # Check if diff already exists
        existing_diff = db.query(VersionDiff).filter(
            VersionDiff.version_id == version_id,
            VersionDiff.compared_to_version_id == compared_to_version_id,
            VersionDiff.diff_type == diff_type
        ).first()
        
        if existing_diff:
            return existing_diff
        
        # Generate diff
        old_lines = compared_version.content.splitlines(keepends=True)
        new_lines = version.content.splitlines(keepends=True)
        
        if diff_type == "unified":
            diff_content = list(difflib.unified_diff(
                old_lines,
                new_lines,
                fromfile=f"Version {compared_version.version_number}",
                tofile=f"Version {version.version_number}",
                lineterm=''
            ))
        elif diff_type == "split":
            diff_content = []
            matcher = difflib.SequenceMatcher(None, old_lines, new_lines)
            for tag, i1, i2, j1, j2 in matcher.get_opcodes():
                diff_content.append({
                    "operation": tag,
                    "old_lines": old_lines[i1:i2],
                    "new_lines": new_lines[j1:j2],
                    "old_start": i1,
                    "new_start": j1,
                })
        else:  # inline
            diff_content = list(difflib.ndiff(old_lines, new_lines))
        
        # Compute statistics
        changes = VersionService.compute_changes_summary(
            compared_version.content,
            version.content
        )
        
        # Create diff record
        diff = VersionDiff(
            version_id=version_id,
            compared_to_version_id=compared_to_version_id,
            diff_type=diff_type,
            diff_content={"lines": diff_content},
            lines_added=changes["lines_added"],
            lines_removed=changes["lines_removed"],
            lines_changed=changes["lines_changed"],
            chars_added=changes["chars_added"],
            chars_removed=changes["chars_removed"],
            generated_at=datetime.utcnow(),
            generated_by=generated_by,
        )
        
        db.add(diff)
        db.commit()
        db.refresh(diff)
        
        return diff
    
    @staticmethod
    def add_version_tag(
        db: Session,
        version_id: str,
        name: str,
        description: Optional[str] = None,
        color: str = "#3b82f6",
        created_by: Optional[str] = None
    ) -> VersionTag:
        """Add a tag to a version."""
        # Check if tag already exists
        existing_tag = db.query(VersionTag).filter(
            VersionTag.version_id == version_id,
            VersionTag.name == name
        ).first()
        
        if existing_tag:
            return existing_tag
        
        tag = VersionTag(
            version_id=version_id,
            name=name,
            description=description,
            color=color,
            created_by=created_by,
            created_at=datetime.utcnow(),
        )
        
        db.add(tag)
        
        # Mark version as tagged
        version = VersionService.get_version(db, version_id)
        if version:
            version.is_tagged = True
            version.tags = version.tags or []
            if name not in version.tags:
                version.tags.append(name)
            db.add(version)
        
        db.commit()
        db.refresh(tag)
        
        return tag
    
    @staticmethod
    def detect_conflict(
        db: Session,
        document_id: str,
        version_a_id: str,
        version_b_id: str,
        base_version_id: Optional[str] = None
    ) -> Optional[VersionConflict]:
        """Detect conflicts between two versions."""
        version_a = VersionService.get_version(db, version_a_id)
        version_b = VersionService.get_version(db, version_b_id)
        
        if not version_a or not version_b:
            raise ValueError("One or both versions not found")
        
        # If base version provided, do three-way comparison
        if base_version_id:
            base_version = VersionService.get_version(db, base_version_id)
            if not base_version:
                raise ValueError("Base version not found")
            
            # Simple conflict detection: if both changed same lines
            base_lines = base_version.content.splitlines()
            a_lines = version_a.content.splitlines()
            b_lines = version_b.content.splitlines()
            
            conflicts = []
            max_len = max(len(base_lines), len(a_lines), len(b_lines))
            
            for i in range(max_len):
                base_line = base_lines[i] if i < len(base_lines) else ""
                a_line = a_lines[i] if i < len(a_lines) else ""
                b_line = b_lines[i] if i < len(b_lines) else ""
                
                # Conflict if both differ from base and differ from each other
                if (a_line != base_line and b_line != base_line and a_line != b_line):
                    conflicts.append({
                        "line": i + 1,
                        "base": base_line,
                        "version_a": a_line,
                        "version_b": b_line,
                    })
            
            if not conflicts:
                return None
            
            conflict = VersionConflict(
                document_id=document_id,
                version_a_id=version_a_id,
                version_b_id=version_b_id,
                base_version_id=base_version_id,
                conflict_regions=conflicts,
                conflict_type="content",
                is_resolved=False,
                detected_at=datetime.utcnow(),
            )
            
            db.add(conflict)
            db.commit()
            db.refresh(conflict)
            
            return conflict
        
        # Simple two-way comparison
        if version_a.content == version_b.content:
            return None
        
        # Detect conflicting regions
        matcher = difflib.SequenceMatcher(None, 
                                         version_a.content.splitlines(),
                                         version_b.content.splitlines())
        
        conflicts = []
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag != 'equal':
                conflicts.append({
                    "operation": tag,
                    "version_a_lines": [i1, i2],
                    "version_b_lines": [j1, j2],
                })
        
        if not conflicts:
            return None
        
        conflict = VersionConflict(
            document_id=document_id,
            version_a_id=version_a_id,
            version_b_id=version_b_id,
            conflict_regions=conflicts,
            conflict_type="content",
            is_resolved=False,
            detected_at=datetime.utcnow(),
        )
        
        db.add(conflict)
        db.commit()
        db.refresh(conflict)
        
        return conflict
    
    @staticmethod
    def resolve_conflict(
        db: Session,
        conflict_id: str,
        resolution_strategy: str,
        resolved_by: str,
        manual_content: Optional[str] = None
    ) -> DocumentVersion:
        """Resolve a version conflict."""
        conflict = db.query(VersionConflict).filter(VersionConflict.id == conflict_id).first()
        if not conflict:
            raise ValueError("Conflict not found")
        
        if conflict.is_resolved:
            raise ValueError("Conflict already resolved")
        
        # Determine resolved content
        if resolution_strategy == "accept_a":
            resolved_content = VersionService.get_version(db, conflict.version_a_id).content
        elif resolution_strategy == "accept_b":
            resolved_content = VersionService.get_version(db, conflict.version_b_id).content
        elif resolution_strategy == "manual":
            if not manual_content:
                raise ValueError("Manual content required for manual resolution")
            resolved_content = manual_content
        else:
            raise ValueError(f"Unknown resolution strategy: {resolution_strategy}")
        
        # Create resolved version
        resolved_version = VersionService.create_version(
            db=db,
            document_id=conflict.document_id,
            content=resolved_content,
            created_by=resolved_by,
            version_type="merge",
            description=f"Conflict resolved using {resolution_strategy} strategy",
            tags=["conflict-resolved"],
            parent_version_id=conflict.version_b_id  # Use B as parent
        )
        
        # Mark conflict as resolved
        conflict.is_resolved = True
        conflict.resolved_version_id = resolved_version.id
        conflict.resolution_strategy = resolution_strategy
        conflict.resolved_at = datetime.utcnow()
        conflict.resolved_by = resolved_by
        
        db.add(conflict)
        db.commit()
        
        return resolved_version
