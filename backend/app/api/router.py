"""Combine all API route modules under /api."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import auth, health, preferences, trips, admin, websocket, sharing, collaboration, packing, feedback, trip_tools, budget, packing_assistant, realtime, notifications

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(trips.router, prefix="/trips", tags=["Trips"])
api_router.include_router(preferences.router, prefix="/user", tags=["User Preferences"])
api_router.include_router(health.router, prefix="/health", tags=["Health"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin"])
api_router.include_router(sharing.router, tags=["Sharing"])
api_router.include_router(collaboration.router, tags=["Collaboration"])
api_router.include_router(packing.router, tags=["Packing"])
api_router.include_router(packing_assistant.router, tags=["Packing Assistant"])
api_router.include_router(feedback.router, tags=["Feedback"])
api_router.include_router(trip_tools.router, tags=["Trip Tools"])
api_router.include_router(budget.router, prefix="/budget", tags=["Budget Optimizer"])
api_router.include_router(realtime.router)
api_router.include_router(notifications.router, tags=["Notifications"])

# WebSocket routes (no prefix, they handle their own path)
api_router.include_router(websocket.router, tags=["WebSocket"])
