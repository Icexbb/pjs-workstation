import json
import uuid
from collections import defaultdict

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.database import async_session
from app.deps import verify_token_for_ws
from app.models import Task

router = APIRouter()

# {task_id_str: set[WebSocket]}
_connections: dict[str, set[WebSocket]] = defaultdict(set)


async def broadcast_task_deleted(task_id: uuid.UUID):
    """Notify all connected clients that a task has been deleted."""
    msg = json.dumps({"type": "task_deleted", "task_id": str(task_id)})
    tids = str(task_id)
    dead: list[WebSocket] = []
    for ws in _connections.get(tids, set()):
        try:
            await ws.send_text(msg)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _connections[tids].discard(ws)
    if not _connections[tids]:
        _connections.pop(tids, None)


async def broadcast_comment_added(task_id: uuid.UUID, segment_id: uuid.UUID):
    """Notify connected clients that a new comment was added."""
    msg = json.dumps({
        "type": "comment_added",
        "task_id": str(task_id),
        "segment_id": str(segment_id),
    })
    tids = str(task_id)
    dead: list[WebSocket] = []
    for ws in _connections.get(tids, set()):
        try:
            await ws.send_text(msg)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _connections[tids].discard(ws)
    if not _connections[tids]:
        _connections.pop(tids, None)


@router.websocket("/{task_id}")
async def ws_task(task_id: uuid.UUID, ws: WebSocket):
    # Require auth — decode token from query string
    token = ws.query_params.get("token")
    user = await verify_token_for_ws(token)
    if not user:
        await ws.close(code=4001, reason="Unauthorized")
        return

    # Verify task exists
    async with async_session() as db:
        result = await db.execute(select(Task).where(Task.id == task_id))
        task = result.scalars().one_or_none()
        if not task:
            try:
                await ws.accept()
                await ws.send_json({"type": "task_deleted", "task_id": str(task_id)})
                await ws.close()
            except Exception:
                pass
            return

    await ws.accept()
    tids = str(task_id)
    _connections[tids].add(ws)
    try:
        while True:
            await ws.receive_text()  # keep-alive, ignore messages
    except WebSocketDisconnect:
        pass
    finally:
        _connections[tids].discard(ws)
        if not _connections[tids]:
            _connections.pop(tids, None)
