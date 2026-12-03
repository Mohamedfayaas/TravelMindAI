"""VAPID-backed browser push delivery."""
from __future__ import annotations

import asyncio
import json

from pywebpush import WebPushException, webpush

from app.core.config import settings
from app.models.push_subscription import PushSubscription


def push_notifications_configured() -> bool:
    return bool(
        settings.PUSH_VAPID_PUBLIC_KEY
        and settings.PUSH_VAPID_PRIVATE_KEY
        and settings.PUSH_VAPID_CLAIM_EMAIL
    )


async def send_push_notification(
    subscription: PushSubscription,
    payload: dict[str, str],
) -> bool:
    """Send a push and return False when the browser endpoint has expired."""
    subscription_info = {
        "endpoint": subscription.endpoint,
        "keys": {
            "p256dh": subscription.p256dh,
            "auth": subscription.auth,
        },
    }

    try:
        await asyncio.to_thread(
            webpush,
            subscription_info=subscription_info,
            data=json.dumps(payload),
            vapid_private_key=settings.PUSH_VAPID_PRIVATE_KEY.replace("\\n", "\n"),
            vapid_claims={"sub": settings.PUSH_VAPID_CLAIM_EMAIL},
        )
    except WebPushException as exc:
        response = exc.response
        if response is not None and response.status_code in {404, 410}:
            return False
        raise
    return True
