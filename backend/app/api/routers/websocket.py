"""
WebSocket API router for real-time communication.

Endpoints:
- WS /api/v1/ws/document/{document_id} - Document collaboration
- WS /api/v1/ws/organization/{org_id} - Organization-wide events
- GET /api/v1/ws/stats - WebSocket statistics
"""

import secrets
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.team_service import TeamService
from app.services.websocket_manager import manager

router = APIRouter(prefix="/api/v1/ws", tags=["websocket"])


# ==================== Helper Functions ====================

async def get_current_user_from_ws(
    websocket: WebSocket,
    token: Optional[str] = None
) -> str:
    """
    Authenticate WebSocket connection and get user ID.
    
    TODO: Replace with actual authentication logic.
    For now, accepts token from query params or returns placeholder.
    
    Args:
        websocket: WebSocket instance
        token: Authentication token from query params
    
    Returns:
        User ID
    """
    # TODO: Implement actual JWT validation
    # For now, return placeholder or token as user_id
    if token:
        return token  # In production, decode JWT and return user_id
    
    return "user_123"  # Placeholder


async def verify_document_access(
    user_id: str,
    document_id: UUID,
    db: AsyncSession
) -> bool:
    """
    Verify user has access to document.
    
    TODO: Implement actual permission check using PermissionService.
    For now, returns True.
    
    Args:
        user_id: User ID
        document_id: Document ID
        db: Database session
    
    Returns:
        True if user has access
    """
    # TODO: Check permissions via PermissionService
    return True


async def verify_organization_access(
    user_id: str,
    organization_id: UUID,
    db: AsyncSession
) -> bool:
    """
    Verify user is member of organization.
    
    Args:
        user_id: User ID
        organization_id: Organization ID
        db: Database session
    
    Returns:
        True if user is member
    """
    team_service = TeamService(db)
    return await team_service.check_user_permission(organization_id, user_id)


# ==================== WebSocket Endpoints ====================

@router.websocket("/document/{document_id}")
async def websocket_document(
    websocket: WebSocket,
    document_id: UUID,
    token: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    WebSocket endpoint for document collaboration.
    
    Features:
    - Real-time document editing
    - Presence tracking (cursors, selections)
    - CRDT synchronization
    - Activity notifications
    
    Query params:
    - token: Authentication token
    
    Message types:
    - presence.update: Update cursor/selection position
    - document.edit: Apply document edit
    - document.sync: Request full document sync
    - comment.add: Add inline comment
    """
    # Authenticate user
    try:
        user_id = await get_current_user_from_ws(websocket, token)
    except Exception as e:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    
    # Verify access to document
    has_access = await verify_document_access(user_id, document_id, db)
    if not has_access:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    
    # Generate connection ID
    connection_id = f"doc_{document_id}_{user_id}_{secrets.token_hex(8)}"
    
    # Connect to WebSocket manager
    await manager.connect(websocket, user_id, connection_id)
    
    # Join document room
    room_id = f"document:{document_id}"
    await manager.join_room(connection_id, room_id)
    
    try:
        # Send initial sync data
        await manager.send_to_connection(
            connection_id,
            {
                "type": "document.sync",
                "document_id": str(document_id),
                "room_id": room_id,
                "members": list(manager.get_room_user_ids(room_id)),
                "timestamp": manager.connections[connection_id].connected_at.isoformat()
            }
        )
        
        # Message loop
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            message_type = data.get("type")
            
            if message_type == "ping":
                # Respond to ping
                await manager.send_to_connection(
                    connection_id,
                    {"type": "pong", "timestamp": data.get("timestamp")}
                )
            
            elif message_type == "presence.update":
                # Update and broadcast presence
                presence_data = data.get("presence", {})
                await manager.update_presence(connection_id, presence_data)
            
            elif message_type == "document.edit":
                # Broadcast edit to other users in room
                await manager.broadcast_to_room(
                    room_id,
                    {
                        "type": "document.edit",
                        "document_id": str(document_id),
                        "user_id": user_id,
                        "edit": data.get("edit"),
                        "timestamp": data.get("timestamp")
                    },
                    exclude_connection=connection_id
                )
            
            elif message_type == "comment.add":
                # Broadcast new comment
                await manager.broadcast_to_room(
                    room_id,
                    {
                        "type": "comment.added",
                        "document_id": str(document_id),
                        "user_id": user_id,
                        "comment": data.get("comment"),
                        "timestamp": data.get("timestamp")
                    }
                )
            
            elif message_type == "document.sync_request":
                # Client requests full document sync
                # TODO: Load document state and send to client
                await manager.send_to_connection(
                    connection_id,
                    {
                        "type": "document.sync_response",
                        "document_id": str(document_id),
                        "content": {},  # TODO: Load from database
                        "version": 1,
                        "timestamp": data.get("timestamp")
                    }
                )
    
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        # Cleanup on disconnect
        await manager.disconnect(connection_id)


@router.websocket("/organization/{organization_id}")
async def websocket_organization(
    websocket: WebSocket,
    organization_id: UUID,
    token: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    WebSocket endpoint for organization-wide events.
    
    Features:
    - Activity feed updates
    - Member status changes
    - System notifications
    - Real-time alerts
    
    Query params:
    - token: Authentication token
    
    Message types:
    - activity.new: New activity event
    - member.joined: New member joined
    - member.left: Member left
    - notification.system: System notification
    """
    # Authenticate user
    try:
        user_id = await get_current_user_from_ws(websocket, token)
    except Exception as e:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    
    # Verify organization membership
    is_member = await verify_organization_access(user_id, organization_id, db)
    if not is_member:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    
    # Generate connection ID
    connection_id = f"org_{organization_id}_{user_id}_{secrets.token_hex(8)}"
    
    # Connect to WebSocket manager
    await manager.connect(websocket, user_id, connection_id)
    
    # Join organization room
    room_id = f"org:{organization_id}"
    await manager.join_room(connection_id, room_id)
    
    try:
        # Send initial data
        await manager.send_to_connection(
            connection_id,
            {
                "type": "organization.connected",
                "organization_id": str(organization_id),
                "online_members": list(manager.get_room_user_ids(room_id)),
                "timestamp": manager.connections[connection_id].connected_at.isoformat()
            }
        )
        
        # Message loop
        while True:
            data = await websocket.receive_json()
            message_type = data.get("type")
            
            if message_type == "ping":
                await manager.send_to_connection(
                    connection_id,
                    {"type": "pong", "timestamp": data.get("timestamp")}
                )
            
            elif message_type == "presence.update":
                # Update user status
                status_data = data.get("status", {})
                await manager.update_presence(connection_id, status_data)
    
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        await manager.disconnect(connection_id)


# ==================== REST Endpoints ====================

@router.get("/stats")
async def get_websocket_stats():
    """
    Get WebSocket connection statistics.
    
    Returns:
    - total_connections: Number of active connections
    - total_users: Number of unique users online
    - total_rooms: Number of active rooms
    - connections_per_user: Connections grouped by user
    - members_per_room: Members grouped by room
    """
    return manager.get_stats()


@router.get("/rooms")
async def list_active_rooms():
    """
    List all active rooms with member counts.
    
    Returns list of {room_id, member_count, user_ids}.
    """
    stats = manager.get_stats()
    rooms = []
    
    for room_id, member_count in stats["members_per_room"].items():
        rooms.append({
            "room_id": room_id,
            "member_count": member_count,
            "user_ids": list(manager.get_room_user_ids(room_id))
        })
    
    return rooms


@router.get("/users/online")
async def list_online_users():
    """
    List all online users.
    
    Returns list of {user_id, connection_count, rooms}.
    """
    stats = manager.get_stats()
    users = []
    
    for user_id, connection_count in stats["connections_per_user"].items():
        connections = manager.get_user_connections(user_id)
        rooms = set()
        for conn in connections:
            rooms.update(conn.rooms)
        
        users.append({
            "user_id": user_id,
            "connection_count": connection_count,
            "rooms": list(rooms)
        })
    
    return users


@router.post("/broadcast/{room_id}")
async def broadcast_to_room(
    room_id: str,
    message: dict,
    exclude_user: Optional[str] = None
):
    """
    Broadcast message to a room (admin endpoint).
    
    Args:
        room_id: Room to broadcast to
        message: Message to send
        exclude_user: User ID to exclude (optional)
    
    Returns:
        Number of connections message was sent to
    """
    # TODO: Add admin authentication
    count = await manager.broadcast_to_room(room_id, message)
    return {"sent_to": count, "room_id": room_id}
