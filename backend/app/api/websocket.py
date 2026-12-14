"""
WebSocket API
Real-time updates for analysis progress, case updates, and notifications.
"""
from typing import Dict, Set
from uuid import UUID

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_token, get_current_active_user
from app.models.user import User
from app.core.config import settings

router = APIRouter(prefix="", tags=["WebSocket"])


class ConnectionManager:
    """Manage WebSocket connections."""

    def __init__(self):
        # Map: submission_id -> set of WebSockets
        self.analysis_connections: Dict[str, Set[WebSocket]] = {}
        # Map: case_id -> set of WebSockets
        self.case_connections: Dict[str, Set[WebSocket]] = {}
        # Map: user_id -> set of WebSockets (for notifications)
        self.user_connections: Dict[str, Set[WebSocket]] = {}

    async def connect_analysis(self, websocket: WebSocket, submission_id: str):
        """Connect to analysis progress updates."""
        await websocket.accept()
        if submission_id not in self.analysis_connections:
            self.analysis_connections[submission_id] = set()
        self.analysis_connections[submission_id].add(websocket)

    async def connect_case(self, websocket: WebSocket, case_id: str):
        """Connect to case updates."""
        await websocket.accept()
        if case_id not in self.case_connections:
            self.case_connections[case_id] = set()
        self.case_connections[case_id].add(websocket)

    async def connect_user(self, websocket: WebSocket, user_id: str):
        """Connect for user notifications."""
        await websocket.accept()
        if user_id not in self.user_connections:
            self.user_connections[user_id] = set()
        self.user_connections[user_id].add(websocket)

    def disconnect_analysis(self, websocket: WebSocket, submission_id: str):
        """Disconnect from analysis updates."""
        if submission_id in self.analysis_connections:
            self.analysis_connections[submission_id].discard(websocket)
            if not self.analysis_connections[submission_id]:
                del self.analysis_connections[submission_id]

    def disconnect_case(self, websocket: WebSocket, case_id: str):
        """Disconnect from case updates."""
        if case_id in self.case_connections:
            self.case_connections[case_id].discard(websocket)
            if not self.case_connections[case_id]:
                del self.case_connections[case_id]

    def disconnect_user(self, websocket: WebSocket, user_id: str):
        """Disconnect from user notifications."""
        if user_id in self.user_connections:
            self.user_connections[user_id].discard(websocket)
            if not self.user_connections[user_id]:
                del self.user_connections[user_id]

    async def send_analysis_update(self, submission_id: str, data: dict):
        """Send analysis progress update to all connected clients."""
        if submission_id in self.analysis_connections:
            disconnected = set()
            for ws in self.analysis_connections[submission_id]:
                try:
                    await ws.send_json(data)
                except Exception:
                    disconnected.add(ws)
            # Clean up disconnected
            for ws in disconnected:
                self.disconnect_analysis(ws, submission_id)

    async def send_case_update(self, case_id: str, data: dict):
        """Send case update to all connected clients."""
        if case_id in self.case_connections:
            disconnected = set()
            for ws in self.case_connections[case_id]:
                try:
                    await ws.send_json(data)
                except Exception:
                    disconnected.add(ws)
            for ws in disconnected:
                self.disconnect_case(ws, case_id)

    async def send_user_notification(self, user_id: str, data: dict):
        """Send notification to user."""
        if user_id in self.user_connections:
            disconnected = set()
            for ws in self.user_connections[user_id]:
                try:
                    await ws.send_json(data)
                except Exception:
                    disconnected.add(ws)
            for ws in disconnected:
                self.disconnect_user(ws, user_id)

    async def broadcast(self, data: dict):
        """Broadcast to all connected clients."""
        all_connections = (
            list(self.analysis_connections.values()) +
            list(self.case_connections.values()) +
            list(self.user_connections.values())
        )
        for conn_set in all_connections:
            for ws in conn_set:
                try:
                    await ws.send_json(data)
                except Exception:
                    pass


# Global connection manager
manager = ConnectionManager()


@router.websocket("/analysis/{submission_id}")
async def analysis_websocket(
    websocket: WebSocket,
    submission_id: str,
    token: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """
    WebSocket for real-time analysis progress updates.

    Connect with: ws://localhost:8000/ws/analysis/{submission_id}?token={access_token}
    """
    # Validate token
    try:
        token_data = decode_token(token)
    except Exception:
        await websocket.close(code=4001, reason="Invalid token")
        return

    # Verify user exists and is active
    from app.core.database import async_session_maker
    from sqlalchemy import select
    from app.models.user import User

    async with async_session_maker() as db:
        result = await db.execute(select(User).where(User.id == token_data.sub))
        user = result.scalar_one_or_none()
        if not user or not user.is_active:
            await websocket.close(code=4002, reason="User not found or inactive")
            return

    # Connect
    await manager.connect_analysis(websocket, submission_id)

    try:
        # Send initial connection confirmation
        await websocket.send_json({
            "event": "connected",
            "submission_id": submission_id,
            "message": "Connected to analysis progress stream",
        })

        # Keep connection alive
        while True:
            # Wait for client messages (ping/pong or close)
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
            elif data == "close":
                break

    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_json({
            "event": "error",
            "message": str(e),
        })
    finally:
        manager.disconnect_analysis(websocket, submission_id)


@router.websocket("/cases/{case_id}")
async def case_websocket(
    websocket: WebSocket,
    case_id: str,
    token: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """
    WebSocket for real-time case updates.

    Connect with: ws://localhost:8000/ws/cases/{case_id}?token={access_token}
    """
    try:
        token_data = decode_token(token)
    except Exception:
        await websocket.close(code=4001, reason="Invalid token")
        return

    from app.core.database import async_session_maker
    from sqlalchemy import select
    from app.models.user import User

    async with async_session_maker() as db:
        result = await db.execute(select(User).where(User.id == token_data.sub))
        user = result.scalar_one_or_none()
        if not user or not user.is_active:
            await websocket.close(code=4002, reason="User not found or inactive")
            return

        # Verify user has access to case
        from app.models.case import Case
        case = await db.get(Case, UUID(case_id))
        if not case:
            await websocket.close(code=4004, reason="Case not found")
            return

        if user.role.value != "admin":
            if case.creator_id != user.id and case.assignee_id != user.id:
                await websocket.close(code=4003, reason="Not authorized")
                return

    await manager.connect_case(websocket, case_id)

    try:
        await websocket.send_json({
            "event": "connected",
            "case_id": case_id,
            "message": "Connected to case updates",
        })

        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
            elif data == "close":
                break

    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_json({
            "event": "error",
            "message": str(e),
        })
    finally:
        manager.disconnect_case(websocket, case_id)


@router.websocket("/notifications")
async def notifications_websocket(
    websocket: WebSocket,
    token: str = Query(...),
):
    """
    WebSocket for user notifications.

    Connect with: ws://localhost:8000/ws/notifications?token={access_token}
    """
    try:
        token_data = decode_token(token)
    except Exception:
        await websocket.close(code=4001, reason="Invalid token")
        return

    from app.core.database import async_session_maker
    from sqlalchemy import select
    from app.models.user import User

    async with async_session_maker() as db:
        result = await db.execute(select(User).where(User.id == token_data.sub))
        user = result.scalar_one_or_none()
        if not user or not user.is_active:
            await websocket.close(code=4002, reason="User not found or inactive")
            return

    await manager.connect_user(websocket, str(user.id))

    try:
        await websocket.send_json({
            "event": "connected",
            "user_id": str(user.id),
            "message": "Connected to notifications",
        })

        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
            elif data == "close":
                break

    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_json({
            "event": "error",
            "message": str(e),
        })
    finally:
        manager.disconnect_user(websocket, str(user.id))


# Helper functions for other modules to send updates
async def send_analysis_progress(submission_id: str, progress: int, stage: str, message: str):
    """Send analysis progress update."""
    await manager.send_analysis_update(submission_id, {
        "event": "analysis_progress",
        "submission_id": submission_id,
        "progress": progress,
        "stage": stage,
        "message": message,
    })


async def send_analysis_complete(submission_id: str, result: dict):
    """Send analysis completion."""
    await manager.send_analysis_update(submission_id, {
        "event": "analysis_complete",
        "submission_id": submission_id,
        "result": result,
    })


async def send_analysis_error(submission_id: str, error: str):
    """Send analysis error."""
    await manager.send_analysis_update(submission_id, {
        "event": "analysis_error",
        "submission_id": submission_id,
        "error": error,
    })


async def send_case_update(case_id: str, changes: dict):
    """Send case update."""
    await manager.send_case_update(case_id, {
        "event": "case_updated",
        "case_id": case_id,
        "changes": changes,
    })


async def send_user_notification(user_id: str, notification: dict):
    """Send user notification."""
    await manager.send_user_notification(user_id, {
        "event": "notification",
        **notification,
    })