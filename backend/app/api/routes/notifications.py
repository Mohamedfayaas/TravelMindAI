"""Browser push notification subscription endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import get_current_user, get_db
from app.models.push_subscription import PushSubscription
from app.models.user import User
from app.schemas.push_notifications import (
    PushPublicKeyOut,
    PushSubscriptionDelete,
    PushSubscriptionIn,
)
from app.services.push_notification_service import push_notifications_configured

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("/push/vapid-public-key", response_model=PushPublicKeyOut)
async def get_push_public_key(user: User = Depends(get_current_user)):
    if not push_notifications_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Background alerts are not configured on this server.",
        )
    return PushPublicKeyOut(public_key=settings.PUSH_VAPID_PUBLIC_KEY)


@router.post("/push/subscriptions", status_code=status.HTTP_201_CREATED)
async def save_push_subscription(
    payload: PushSubscriptionIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not push_notifications_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Background alerts are not configured on this server.",
        )

    result = await db.execute(
        select(PushSubscription).where(PushSubscription.endpoint == payload.endpoint)
    )
    subscription = result.scalar_one_or_none()
    if subscription is None:
        subscription = PushSubscription(
            user_id=user.id,
            endpoint=payload.endpoint,
            p256dh=payload.keys.p256dh,
            auth=payload.keys.auth,
        )
        db.add(subscription)
    else:
        subscription.user_id = user.id
        subscription.p256dh = payload.keys.p256dh
        subscription.auth = payload.keys.auth
    await db.commit()
    return {"subscribed": True}


@router.delete("/push/subscriptions", status_code=status.HTTP_204_NO_CONTENT)
async def delete_push_subscription(
    payload: PushSubscriptionDelete,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(PushSubscription).where(
            PushSubscription.endpoint == payload.endpoint,
            PushSubscription.user_id == user.id,
        )
    )
    subscription = result.scalar_one_or_none()
    if subscription is not None:
        await db.delete(subscription)
        await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
