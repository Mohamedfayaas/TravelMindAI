"""Scheduled refreshes for tracked flights and trains."""
from __future__ import annotations

import asyncio
import logging
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import or_, select

from app.core.config import settings
from app.db.base import AsyncSessionLocal
from app.models.push_subscription import PushSubscription
from app.models.transport_status import TransportStatusTracker
from app.models.trip import Trip
from app.services.push_notification_service import (
    push_notifications_configured,
    send_push_notification,
)
from app.services.transport_status_service import (
    ProviderNotConfigured,
    TransportProviderError,
    TransportStatusNotFound,
    apply_live_status,
    fetch_live_transport_status,
    provider_is_configured,
    transport_alert_key,
    transport_alert_message,
)

logger = logging.getLogger(__name__)
_POLL_INTERVAL = timedelta(minutes=15)
_POLL_INTERVAL_SECONDS = int(_POLL_INTERVAL.total_seconds())


async def refresh_due_transport_statuses() -> None:
    now = datetime.now(timezone.utc)
    cutoff = now - _POLL_INTERVAL
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(TransportStatusTracker, Trip.user_id)
            .join(Trip, Trip.id == TransportStatusTracker.trip_id)
            .where(
                TransportStatusTracker.travel_date >= date.today(),
                or_(
                    TransportStatusTracker.last_checked_at.is_(None),
                    TransportStatusTracker.last_checked_at < cutoff,
                ),
            )
        )
        trackers = result.all()

        for tracker, user_id in trackers:
            if not provider_is_configured(tracker.mode):
                continue
            try:
                status = await fetch_live_transport_status(
                    tracker.mode,
                    tracker.identifier,
                    tracker.travel_date,
                )
            except ProviderNotConfigured:
                continue
            except TransportStatusNotFound:
                tracker.last_checked_at = now
                await db.commit()
                continue
            except TransportProviderError as exc:
                logger.warning(
                    "Background status refresh failed for tracker %s: %s",
                    tracker.id,
                    exc,
                )
                continue

            alert_key = transport_alert_key(status)
            should_alert = apply_live_status(
                tracker,
                status,
                now=now,
                record_alert_key=False,
            )
            await db.commit()

            if not should_alert or not push_notifications_configured():
                continue

            subscription_result = await db.execute(
                select(PushSubscription).where(PushSubscription.user_id == user_id)
            )
            subscriptions = subscription_result.scalars().all()
            if not subscriptions:
                continue

            payload = {
                "title": "TravelMind travel alert",
                "body": transport_alert_message(tracker),
                "url": f"/trip/{tracker.trip_id}",
                "tag": f"transport-{tracker.id}-{alert_key}",
            }
            delivered = False
            expired_subscriptions = []
            for subscription in subscriptions:
                try:
                    was_delivered = await send_push_notification(subscription, payload)
                    if was_delivered:
                        delivered = True
                    else:
                        expired_subscriptions.append(subscription)
                except Exception:
                    logger.exception(
                        "Could not deliver a transport alert to a browser subscription."
                    )

            for subscription in expired_subscriptions:
                await db.delete(subscription)
            if delivered:
                tracker.last_alert_key = alert_key
            if expired_subscriptions or delivered:
                await db.commit()


async def run_transport_status_monitor() -> None:
    while True:
        try:
            await refresh_due_transport_statuses()
        except Exception:
            logger.exception("Background transport status monitor iteration failed.")
        await asyncio.sleep(_POLL_INTERVAL_SECONDS)
