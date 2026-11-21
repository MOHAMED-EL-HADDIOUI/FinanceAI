"""Version control API endpoints."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.app.database import get_db
from backend.app.services.version_service import VersionService
from backend.app.models.version import DocumentVersion, VersionTag, VersionDiff, VersionConflict

router = APIRouter(prefix="/versions", tags=["versions"])


# Request models
class CreateVersionRequest(BaseModel):
    document_id: str
    content: str
    version_type: str = "manual"
    description: Optional[str] = None
    tags: Optional[List[str]] = None


class RestoreVersionRequest(BaseModel):
    description: Optional[str] = None


class GenerateDiffRequest(BaseModel):
    compared_to_version_id: str
    diff_type: str = "unified"


class AddTagRequest(BaseModel):
    name: str
    description: Optional[str] = None
    color: str = "#3b82f6"


class ResolveConflictRequest(BaseModel):
    resolution_strategy: str  # accept_a, accept_b, manual
    manual_content: Optional[str] = None


# Version endpoints
@router.post("/", response_model=dict)
async def create_version(
    request: CreateVersionRequest,
    db: Session = Depends(get_db),
    current_user_id: str = "user123"  # TODO: Get from auth
):
    """Create a new document version."""
    try:
        version = VersionService.create_version(
            db=db,
            document_id=request.document_id,
            content=request.content,
            created_by=current_user_id,
            version_type=request.version_type,
            description=request.description,
            tags=request.tags,
        )
        return version.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{version_id}", response_model=dict)
async def get_version(
    version_id: str,
    include_content: bool = Query(True, description="Include version content"),
    db: Session = Depends(get_db)
):
    """Get version by ID."""
    version = VersionService.get_version(db, version_id)
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    
    result = version.to_dict()
    if include_content:
        result["content"] = version.content
    
    return result


@router.get("/document/{document_id}/versions", response_model=dict)
async def list_document_versions(
    document_id: str,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    include_content: bool = Query(False, description="Include version content"),
    db: Session = Depends(get_db)
):
    """List all versions for a document."""
    versions = VersionService.list_versions(
        db=db,
        document_id=document_id,
        limit=limit,
        offset=offset,
        include_content=include_content
    )
    
    return {
        "versions": [v.to_dict() for v in versions],
        "total": len(versions),
        "limit": limit,
        "offset": offset,
    }


@router.get("/document/{document_id}/current", response_model=dict)
async def get_current_version(
    document_id: str,
    include_content: bool = Query(True, description="Include version content"),
    db: Session = Depends(get_db)
):
    """Get current version of a document."""
    version = VersionService.get_current_version(db, document_id)
    if not version:
        raise HTTPException(status_code=404, detail="No current version found")
    
    result = version.to_dict()
    if include_content:
        result["content"] = version.content
    
    return result


@router.get("/document/{document_id}/version/{version_number}", response_model=dict)
async def get_version_by_number(
    document_id: str,
    version_number: int,
    include_content: bool = Query(True, description="Include version content"),
    db: Session = Depends(get_db)
):
    """Get version by document ID and version number."""
    version = VersionService.get_version_by_number(db, document_id, version_number)
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    
    result = version.to_dict()
    if include_content:
        result["content"] = version.content
    
    return result


@router.post("/{version_id}/restore", response_model=dict)
async def restore_version(
    version_id: str,
    request: RestoreVersionRequest,
    db: Session = Depends(get_db),
    current_user_id: str = "user123"  # TODO: Get from auth
):
    """Restore a previous version (creates new version with old content)."""
    try:
        new_version = VersionService.restore_version(
            db=db,
            version_id=version_id,
            restored_by=current_user_id,
            description=request.description,
        )
        return new_version.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Diff endpoints
@router.post("/{version_id}/diff", response_model=dict)
async def generate_diff(
    version_id: str,
    request: GenerateDiffRequest,
    db: Session = Depends(get_db),
    current_user_id: str = "user123"  # TODO: Get from auth
):
    """Generate diff between two versions."""
    try:
        diff = VersionService.generate_diff(
            db=db,
            version_id=version_id,
            compared_to_version_id=request.compared_to_version_id,
            generated_by=current_user_id,
            diff_type=request.diff_type,
        )
        return diff.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{version_id}/diff/{compared_to_version_id}", response_model=dict)
async def get_diff(
    version_id: str,
    compared_to_version_id: str,
    diff_type: str = Query("unified", regex="^(unified|split|inline)$"),
    db: Session = Depends(get_db),
    current_user_id: str = "user123"  # TODO: Get from auth
):
    """Get or generate diff between two versions."""
    try:
        diff = VersionService.generate_diff(
            db=db,
            version_id=version_id,
            compared_to_version_id=compared_to_version_id,
            generated_by=current_user_id,
            diff_type=diff_type,
        )
        return diff.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Tag endpoints
@router.post("/{version_id}/tags", response_model=dict)
async def add_version_tag(
    version_id: str,
    request: AddTagRequest,
    db: Session = Depends(get_db),
    current_user_id: str = "user123"  # TODO: Get from auth
):
    """Add a tag to a version."""
    try:
        tag = VersionService.add_version_tag(
            db=db,
            version_id=version_id,
            name=request.name,
            description=request.description,
            color=request.color,
            created_by=current_user_id,
        )
        return tag.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Conflict endpoints
@router.post("/conflicts/detect", response_model=dict)
async def detect_conflict(
    document_id: str = Query(...),
    version_a_id: str = Query(...),
    version_b_id: str = Query(...),
    base_version_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Detect conflicts between two versions."""
    try:
        conflict = VersionService.detect_conflict(
            db=db,
            document_id=document_id,
            version_a_id=version_a_id,
            version_b_id=version_b_id,
            base_version_id=base_version_id,
        )
        
        if not conflict:
            return {"conflict": None, "message": "No conflicts detected"}
        
        return {"conflict": conflict.to_dict()}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/conflicts/{conflict_id}/resolve", response_model=dict)
async def resolve_conflict(
    conflict_id: str,
    request: ResolveConflictRequest,
    db: Session = Depends(get_db),
    current_user_id: str = "user123"  # TODO: Get from auth
):
    """Resolve a version conflict."""
    try:
        resolved_version = VersionService.resolve_conflict(
            db=db,
            conflict_id=conflict_id,
            resolution_strategy=request.resolution_strategy,
            resolved_by=current_user_id,
            manual_content=request.manual_content,
        )
        return resolved_version.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conflicts/document/{document_id}", response_model=dict)
async def list_document_conflicts(
    document_id: str,
    include_resolved: bool = Query(False, description="Include resolved conflicts"),
    db: Session = Depends(get_db)
):
    """List conflicts for a document."""
    query = db.query(VersionConflict).filter(VersionConflict.document_id == document_id)
    
    if not include_resolved:
        query = query.filter(VersionConflict.is_resolved == False)
    
    conflicts = query.all()
    
    return {
        "conflicts": [c.to_dict() for c in conflicts],
        "total": len(conflicts),
    }
