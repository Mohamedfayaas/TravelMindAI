"""In-process WebSocket rooms for live trip collaboration updates."""
from __future__ import annotations

import logging
from collections import defaultdict

from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class CollaborationConnectionManager:
    def __init__(self) -> None:
        self._rooms: dict[int, set[WebSocket]] = defaultdict(set)

    async def connect(self, trip_id: int, websocket: WebSocket) -> int:
        self._rooms[trip_id].add(websocket)
        return len(self._rooms[trip_id])

    async def disconnect(self, trip_id: int, websocket: WebSocket) -> int:
        room = self._rooms.get(trip_id)
        if room is None:
            return 0
        room.discard(websocket)
        if not room:
            self._rooms.pop(trip_id, None)
            return 0
        return len(room)

    async def broadcast(self, trip_id: int, event: dict) -> None:
        room = self._rooms.get(trip_id)
        if not room:
            return

        disconnected = []
        for websocket in tuple(room):
            try:
                await websocket.send_json(event)
            except (RuntimeError, WebSocketDisconnect, OSError):
                logger.warning("Removing a closed collaboration socket for trip %s", trip_id)
                disconnected.append(websocket)

        for websocket in disconnected:
            await self.disconnect(trip_id, websocket)


collaboration_manager = CollaborationConnectionManager()
