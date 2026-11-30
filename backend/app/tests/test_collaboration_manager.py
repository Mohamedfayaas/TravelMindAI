import asyncio

from app.services.collaboration_manager import CollaborationConnectionManager


class FakeWebSocket:
    def __init__(self) -> None:
        self.messages: list[dict] = []

    async def send_json(self, event: dict) -> None:
        self.messages.append(event)


def test_broadcast_is_isolated_to_the_trip_room():
    async def run_test():
        manager = CollaborationConnectionManager()
        trip_one_socket = FakeWebSocket()
        trip_two_socket = FakeWebSocket()

        await manager.connect(1, trip_one_socket)
        await manager.connect(2, trip_two_socket)
        await manager.broadcast(1, {"type": "comment.created", "data": {"id": 5}})

        assert trip_one_socket.messages == [{"type": "comment.created", "data": {"id": 5}}]
        assert trip_two_socket.messages == []
        assert await manager.disconnect(1, trip_one_socket) == 0

    asyncio.run(run_test())
