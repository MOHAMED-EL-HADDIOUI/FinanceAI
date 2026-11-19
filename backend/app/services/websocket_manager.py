"""
WebSocket Manager - Phase 2B Week 5
Manages WebSocket connections for real-time notification delivery
"""
from typing import Dict, Set, Any, Optional
from fastapi import WebSocket
from datetime import datetime, timedelta
import asyncio
import json
import logging
import uuid

logger = logging.getLogger(__name__)


class WebSocketManager:
    """
    Manages WebSocket connections for real-time notifications
    
    Features:
    - Connection pooling per user
    - Room-based broadcasting (user, team, document)
    - Automatic reconnection handling
    - Heartbeat ping/pong
    - Graceful degradation
    """
    
    def __init__(self):
        """Initialize WebSocket manager"""
        # Active connections: {user_id: set(WebSocket)}
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        
        # Connection metadata: {WebSocket: metadata_dict}
        self.connection_metadata: Dict[WebSocket, Dict[str, Any]] = {}
        
        # Room subscriptions: {room_name: set(user_id)}
        self.rooms: Dict[str, Set[str]] = {}
        
        # Last activity: {WebSocket: datetime}
        self.last_activity: Dict[WebSocket, datetime] = {}
        
        # Heartbeat interval (seconds)
        self.heartbeat_interval = 30
        
        # Connection timeout (seconds)
        self.connection_timeout = 90
    
    # ========================================================================
    # Connection Management
    # ========================================================================
    
    async def connect(self, user_id: str, websocket: WebSocket) -> None:
        """
        Accept new WebSocket connection
        
        Args:
            user_id: User ID
            websocket: WebSocket connection
        """
        await websocket.accept()
        
        # Add to active connections
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)
        
        # Store metadata
        self.connection_metadata[websocket] = {
            "user_id": user_id,
            "connected_at": datetime.utcnow(),
            "connection_id": str(uuid.uuid4())
        }
        
        # Track activity
        self.last_activity[websocket] = datetime.utcnow()
        
        logger.info(f"WebSocket connected: user={user_id}, total_connections={len(self.active_connections[user_id])}")
        
        # Send connection confirmation
        await self._send_to_websocket(websocket, {
            "type": "connection",
            "status": "connected",
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    async def disconnect(self, user_id: str, websocket: WebSocket) -> None:
        """
        Remove WebSocket connection
        
        Args:
            user_id: User ID
            websocket: WebSocket connection
        """
        # Remove from active connections
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        
        # Remove from rooms
        for room_users in self.rooms.values():
            room_users.discard(user_id)
        
        # Clean up metadata
        if websocket in self.connection_metadata:
            del self.connection_metadata[websocket]
        
        if websocket in self.last_activity:
            del self.last_activity[websocket]
        
        logger.info(f"WebSocket disconnected: user={user_id}")
    
    def get_connection_count(self, user_id: Optional[str] = None) -> int:
        """
        Get connection count
        
        Args:
            user_id: Optional user ID (if None, returns total)
        
        Returns:
            Number of active connections
        """
        if user_id:
            return len(self.active_connections.get(user_id, set()))
        else:
            return sum(len(conns) for conns in self.active_connections.values())
    
    # ========================================================================
    # Sending Messages
    # ========================================================================
    
    async def send_notification(self, user_id: str, notification: Dict[str, Any]) -> int:
        """
        Send notification to user via WebSocket
        
        Args:
            user_id: User ID
            notification: Notification data dict
        
        Returns:
            Number of connections sent to
        """
        if user_id not in self.active_connections:
            logger.debug(f"No active WebSocket connections for user {user_id}")
            return 0
        
        # Prepare message
        message = {
            "type": "notification",
            "data": notification,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Send to all user's connections
        sent_count = 0
        failed_connections = []
        
        for websocket in self.active_connections[user_id].copy():
            try:
                await self._send_to_websocket(websocket, message)
                sent_count += 1
            except Exception as e:
                logger.error(f"Failed to send notification via WebSocket: {e}")
                failed_connections.append(websocket)
        
        # Clean up failed connections
        for websocket in failed_connections:
            await self.disconnect(user_id, websocket)
        
        logger.info(f"Notification sent via WebSocket: user={user_id}, connections={sent_count}")
        
        return sent_count
    
    async def _send_to_websocket(self, websocket: WebSocket, message: Dict[str, Any]) -> None:
        """
        Send JSON message to WebSocket
        
        Args:
            websocket: WebSocket connection
            message: Message dict
        """
        await websocket.send_json(message)
        self.last_activity[websocket] = datetime.utcnow()
    
    # ========================================================================
    # Broadcasting
    # ========================================================================
    
    async def broadcast_to_team(self, team_id: str, notification: Dict[str, Any]) -> int:
        """
        Broadcast notification to all team members
        
        Args:
            team_id: Team ID
            notification: Notification data dict
        
        Returns:
            Number of users notified
        """
        room_name = f"team:{team_id}"
        return await self._broadcast_to_room(room_name, notification)
    
    async def broadcast_to_document(self, document_id: str, notification: Dict[str, Any]) -> int:
        """
        Broadcast notification to document viewers
        
        Args:
            document_id: Document ID
            notification: Notification data dict
        
        Returns:
            Number of users notified
        """
        room_name = f"document:{document_id}"
        return await self._broadcast_to_room(room_name, notification)
    
    async def _broadcast_to_room(self, room_name: str, notification: Dict[str, Any]) -> int:
        """
        Broadcast to all users in a room
        
        Args:
            room_name: Room name
            notification: Notification data dict
        
        Returns:
            Number of users notified
        """
        if room_name not in self.rooms:
            return 0
        
        user_ids = self.rooms[room_name].copy()
        sent_count = 0
        
        for user_id in user_ids:
            count = await self.send_notification(user_id, notification)
            if count > 0:
                sent_count += 1
        
        return sent_count
    
    # ========================================================================
    # Room Management
    # ========================================================================
    
    def join_room(self, user_id: str, room_name: str) -> None:
        """
        Add user to room
        
        Args:
            user_id: User ID
            room_name: Room name
        """
        if room_name not in self.rooms:
            self.rooms[room_name] = set()
        
        self.rooms[room_name].add(user_id)
        logger.debug(f"User {user_id} joined room {room_name}")
    
    def leave_room(self, user_id: str, room_name: str) -> None:
        """
        Remove user from room
        
        Args:
            user_id: User ID
            room_name: Room name
        """
        if room_name in self.rooms:
            self.rooms[room_name].discard(user_id)
            
            # Clean up empty rooms
            if not self.rooms[room_name]:
                del self.rooms[room_name]
            
            logger.debug(f"User {user_id} left room {room_name}")
    
    def get_room_members(self, room_name: str) -> Set[str]:
        """
        Get users in room
        
        Args:
            room_name: Room name
        
        Returns:
            Set of user IDs
        """
        return self.rooms.get(room_name, set()).copy()
    
    # ========================================================================
    # Heartbeat & Health
    # ========================================================================
    
    async def ping_connections(self) -> None:
        """
        Send ping to all connections
        Should be called periodically (e.g., every 30s)
        """
        ping_message = {
            "type": "ping",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        for user_id, connections in self.active_connections.items():
            for websocket in connections.copy():
                try:
                    await self._send_to_websocket(websocket, ping_message)
                except Exception as e:
                    logger.error(f"Failed to ping WebSocket: {e}")
                    await self.disconnect(user_id, websocket)
    
    async def cleanup_stale_connections(self) -> int:
        """
        Remove connections that haven't been active recently
        
        Returns:
            Number of connections cleaned up
        """
        cutoff = datetime.utcnow() - timedelta(seconds=self.connection_timeout)
        stale_connections = []
        
        for websocket, last_active in self.last_activity.items():
            if last_active < cutoff:
                stale_connections.append(websocket)
        
        # Clean up stale connections
        for websocket in stale_connections:
            metadata = self.connection_metadata.get(websocket, {})
            user_id = metadata.get("user_id")
            
            if user_id:
                await self.disconnect(user_id, websocket)
        
        if stale_connections:
            logger.info(f"Cleaned up {len(stale_connections)} stale WebSocket connections")
        
        return len(stale_connections)
    
    async def heartbeat_loop(self) -> None:
        """
        Background task: periodic heartbeat and cleanup
        """
        while True:
            try:
                # Send pings
                await self.ping_connections()
                
                # Clean up stale connections
                await self.cleanup_stale_connections()
                
            except Exception as e:
                logger.error(f"Error in heartbeat loop: {e}")
            
            # Wait for next heartbeat
            await asyncio.sleep(self.heartbeat_interval)
    
    # ========================================================================
    # Statistics
    # ========================================================================
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get WebSocket statistics
        
        Returns:
            Stats dict
        """
        total_connections = self.get_connection_count()
        unique_users = len(self.active_connections)
        total_rooms = len(self.rooms)
        
        return {
            "total_connections": total_connections,
            "unique_users": unique_users,
            "total_rooms": total_rooms,
            "rooms": {
                room: len(users)
                for room, users in self.rooms.items()
            },
            "timestamp": datetime.utcnow().isoformat()
        }


# ============================================================================
# Global WebSocket Manager Instance
# ============================================================================

websocket_manager = WebSocketManager()
