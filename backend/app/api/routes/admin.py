"""Admin endpoints: manage prompt versions and view cost dashboard."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.core.dependencies import get_current_admin, get_db, get_current_user
from app.models.tracking import PromptVersion, TripGeneration
from app.models.user import User
from app.schemas.admin import (
    PromptVersionIn, PromptVersionOut, CostDashboardOut,
    AdminOverviewOut, PopularDestination, MonthlyMetric, ErrorLogOut,
    AdminAnalyticsIn, AdminAnalyticsOut, TripUsageMetricsOut, UserActivityOut, AdminAnalyticsDashboardOut
)
from app.models.logging import ErrorLog
from app.models.analytics import AdminAnalytics, TripUsageMetrics, UserActivity
import logging
from app.core.error_logger import log_error_to_db

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/prompt-versions", response_model=List[PromptVersionOut])
async def list_prompt_versions(db: AsyncSession = Depends(get_db), _=Depends(get_current_admin)):
    """List all prompt versions in order of creation (newest first)."""
    q = await db.execute(select(PromptVersion).order_by(desc(PromptVersion.created_at)))
    items = q.scalars().all()
    return items


@router.post("/prompt-versions", response_model=PromptVersionOut, status_code=status.HTTP_201_CREATED)
async def create_prompt_version(
    payload: PromptVersionIn,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_admin)
):
    """Create a new prompt version. If is_active=True, deactivate all others."""
    if payload.is_active:
        # Deactivate all existing versions
        await db.execute(
            select(PromptVersion).where(PromptVersion.is_active == True)
        )
        q_active = await db.execute(select(PromptVersion).where(PromptVersion.is_active == True))
        for pv in q_active.scalars().all():
            pv.is_active = False
    
    pv = PromptVersion(
        version_label=payload.version_label,
        system_prompt_text=payload.system_prompt_text,
        is_active=payload.is_active
    )
    db.add(pv)
    await db.commit()
    await db.refresh(pv)
    return pv


@router.patch("/prompt-versions/{version_id}/activate", response_model=PromptVersionOut)
async def activate_prompt_version(
    version_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_admin)
):
    """Activate a specific prompt version (deactivates all others)."""
    # Get the version to activate
    q = await db.execute(select(PromptVersion).where(PromptVersion.id == version_id))
    pv = q.scalar_one_or_none()
    if not pv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt version not found")
    
    # Deactivate all others
    q_others = await db.execute(select(PromptVersion).where(PromptVersion.is_active == True))
    for other in q_others.scalars().all():
        other.is_active = False
    
    # Activate this one
    pv.is_active = True
    db.add(pv)
    await db.commit()
    await db.refresh(pv)
    return pv


@router.get("/cost-dashboard", response_model=CostDashboardOut)
async def cost_dashboard(db: AsyncSession = Depends(get_db), _=Depends(get_current_admin)):
    """Get aggregated AI spending by date (sum of all costs per day)."""
    # Aggregate by date (across all users)
    date_expr = func.strftime("%Y-%m-%d", TripGeneration.created_at)
    q = await db.execute(
        select(
            date_expr.label("date"),
            func.sum(TripGeneration.cost_usd).label("total_cost")
        ).group_by(date_expr).order_by(date_expr)
    )
    rows = q.all()
    data = [{"date": r[0], "total_cost": float(r[1] or 0)} for r in rows]
    return {"items": data}



@router.get("/overview", response_model=AdminOverviewOut)
async def admin_overview(db: AsyncSession = Depends(get_db), _=Depends(get_current_admin)):
    """Aggregate admin-level metrics: users, trips, AI usage, popular destinations, monthly metrics, and recent errors."""
    # Active users (total registered users)
    q_users = await db.execute(select(func.count(User.id)))
    active_users = int(q_users.scalar() or 0)

    # Total trips
    q_trips = await db.execute(select(func.count()).select_from(select().subquery()).where(True))
    # simpler: count from trips table
    q_trips = await db.execute(select(func.count()).select_from(select().subquery()))
    # Instead use Trip model
    from app.models.trip import Trip
    q_trips = await db.execute(select(func.count(Trip.id)))
    total_trips = int(q_trips.scalar() or 0)

    # AI requests and total AI cost
    q_ai = await db.execute(select(func.count(TripGeneration.id), func.coalesce(func.sum(TripGeneration.cost_usd), 0.0)))
    ai_row = q_ai.first()
    ai_requests = int(ai_row[0] or 0)
    ai_cost_total = float(ai_row[1] or 0.0)

    # Popular destinations (top 5)
    q_pop = await db.execute(select(Trip.destination, func.count(Trip.id).label("cnt")).group_by(Trip.destination).order_by(func.count(Trip.id).desc()).limit(5))
    popular = [ {"destination": r[0], "count": int(r[1])} for r in q_pop.all() ]

    # Monthly metrics (last 6 months)
    date_expr = func.strftime("%Y-%m", Trip.created_at)
    q_month = await db.execute(
        select(
            date_expr.label("period"),
            func.count(Trip.id).label("trips_count"),
            func.coalesce(func.sum(TripGeneration.cost_usd), 0.0).label("ai_cost"),
            func.count(TripGeneration.id).label("ai_requests")
        ).join(TripGeneration, Trip.id == TripGeneration.trip_id, isouter=True)
        .group_by(date_expr)
        .order_by(date_expr.desc())
        .limit(6)
    )
    monthly_rows = q_month.all()
    monthly_metrics = []
    for r in monthly_rows:
        monthly_metrics.append({
            "period": r[0],
            "trips_count": int(r[1] or 0),
            "ai_requests": int(r[3] or 0),
            "ai_cost": float(r[2] or 0.0),
        })

    # Recent error logs
    q_err = await db.execute(select(ErrorLog).order_by(desc(ErrorLog.created_at)).limit(50))
    errors = q_err.scalars().all()

    return {
        "active_users": active_users,
        "total_trips": total_trips,
        "ai_requests": ai_requests,
        "ai_cost_total": ai_cost_total,
        "popular_destinations": popular,
        "monthly_metrics": monthly_metrics,
        "recent_errors": errors,
    }



@router.get("/error-logs", response_model=List[ErrorLogOut])
async def list_error_logs(limit: int = 50, offset: int = 0, db: AsyncSession = Depends(get_db), _=Depends(get_current_admin)):
    """Return recent error logs for administrative inspection with pagination.

    - `limit`: maximum rows to return
    - `offset`: number of rows to skip (for 'load more' behavior)
    """
    q = await db.execute(
        select(ErrorLog).order_by(desc(ErrorLog.created_at)).offset(offset).limit(limit)
    )
    items = q.scalars().all()
    return items


@router.post("/debug/persist-error", response_model=ErrorLogOut)
async def debug_persist_error(message: str = "debug test error", level: str = "ERROR", db: AsyncSession = Depends(get_db), _=Depends(get_current_admin)):
    """Admin-only endpoint: persist a test error to the `error_logs` table.

    This is useful for verifying the DB-backed logging pipeline in environments
    where triggering real unhandled exceptions is inconvenient.
    """
    # Prefer using the helper so behavior matches production path
    await log_error_to_db(level, message, metadata="admin debug endpoint")
    # Return the most recent error
    q = await db.execute(select(ErrorLog).order_by(desc(ErrorLog.created_at)).limit(1))
    item = q.scalars().first()
    if not item:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to create debug error log")
    logger.info("Admin persisted debug error log id=%s", getattr(item, "id", None))
    return item


# Module 4: Admin Analytics endpoints


@router.post("/actions", response_model=AdminAnalyticsOut, status_code=status.HTTP_201_CREATED)
async def log_admin_action(
    payload: AdminAnalyticsIn,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(get_current_admin)
):
    """Log an admin action to the audit trail."""
    action = AdminAnalytics(
        admin_id=current_admin.id,
        action_type=payload.action_type,
        action_description=payload.action_description,
        resource_type=payload.resource_type,
        resource_id=payload.resource_id,
    )
    db.add(action)
    await db.commit()
    await db.refresh(action)
    return action


@router.get("/actions", response_model=List[AdminAnalyticsOut])
async def get_admin_actions(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_admin)
):
    """Retrieve admin action logs (audit trail) with pagination."""
    q = await db.execute(
        select(AdminAnalytics)
        .order_by(desc(AdminAnalytics.timestamp))
        .offset(offset)
        .limit(limit)
    )
    actions = q.scalars().all()
    return actions


@router.get("/trip-metrics/{trip_id}", response_model=TripUsageMetricsOut)
async def get_trip_usage_metrics(
    trip_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_admin)
):
    """Get detailed usage and engagement metrics for a specific trip."""
    q = await db.execute(
        select(TripUsageMetrics)
        .where(TripUsageMetrics.trip_id == trip_id)
        .limit(1)
    )
    metrics = q.scalars().first()
    if not metrics:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip metrics not found")
    return metrics


@router.get("/trip-metrics", response_model=List[TripUsageMetricsOut])
async def list_trip_usage_metrics(
    limit: int = 20,
    offset: int = 0,
    min_engagement: float = 0.0,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_admin)
):
    """List all trip usage metrics, optionally filtered by minimum engagement score."""
    q_builder = select(TripUsageMetrics)
    if min_engagement > 0:
        q_builder = q_builder.where(TripUsageMetrics.engagement_score >= min_engagement)
    
    q = await db.execute(
        q_builder
        .order_by(desc(TripUsageMetrics.engagement_score))
        .offset(offset)
        .limit(limit)
    )
    metrics = q.scalars().all()
    return metrics


@router.get("/user-activity/{user_id}", response_model=UserActivityOut)
async def get_user_activity(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_admin)
):
    """Get detailed activity and retention metrics for a specific user."""
    q = await db.execute(
        select(UserActivity)
        .where(UserActivity.user_id == user_id)
        .limit(1)
    )
    activity = q.scalars().first()
    if not activity:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User activity not found")
    return activity


@router.get("/user-activity", response_model=List[UserActivityOut])
async def list_user_activity(
    limit: int = 20,
    offset: int = 0,
    is_active: bool | None = None,
    is_premium: bool | None = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_admin)
):
    """List user activity metrics with optional filters."""
    q_builder = select(UserActivity)
    if is_active is not None:
        q_builder = q_builder.where(UserActivity.is_active == is_active)
    if is_premium is not None:
        q_builder = q_builder.where(UserActivity.is_premium == is_premium)
    
    q = await db.execute(
        q_builder
        .order_by(desc(UserActivity.user_quality_score))
        .offset(offset)
        .limit(limit)
    )
    activities = q.scalars().all()
    return activities


@router.get("/dashboard", response_model=AdminAnalyticsDashboardOut)
async def get_analytics_dashboard(
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_admin)
):
    """Get comprehensive admin analytics dashboard with aggregated metrics."""
    # Total admin actions
    q_actions = await db.execute(select(func.count(AdminAnalytics.id)))
    total_actions = int(q_actions.scalar() or 0)
    
    # Recent admin actions (last 10)
    q_recent = await db.execute(
        select(AdminAnalytics)
        .order_by(desc(AdminAnalytics.timestamp))
        .limit(10)
    )
    recent_actions = q_recent.scalars().all()
    
    # Top engaging trips (by engagement score)
    q_trips = await db.execute(
        select(TripUsageMetrics)
        .order_by(desc(TripUsageMetrics.engagement_score))
        .limit(5)
    )
    top_trips = q_trips.scalars().all()
    
    # Active users metrics
    q_users = await db.execute(
        select(UserActivity)
        .where(UserActivity.is_active == True)
        .order_by(desc(UserActivity.user_quality_score))
        .limit(10)
    )
    active_users = q_users.scalars().all()
    
    # Average engagement score
    q_avg_engagement = await db.execute(
        select(func.coalesce(func.avg(TripUsageMetrics.engagement_score), 0.0))
    )
    avg_engagement = float(q_avg_engagement.scalar() or 0.0)
    
    # Premium user percentage
    q_premium = await db.execute(
        select(
            func.count(UserActivity.id).filter(UserActivity.is_premium == True),
            func.count(UserActivity.id)
        )
    )
    premium_row = q_premium.first()
    premium_count = int(premium_row[0] or 0)
    total_users = int(premium_row[1] or 0)
    premium_percentage = (premium_count / total_users * 100) if total_users > 0 else 0.0
    
    return {
        "total_admin_actions": total_actions,
        "recent_admin_actions": recent_actions,
        "top_engaging_trips": top_trips,
        "active_users_metrics": active_users,
        "average_engagement_score": avg_engagement,
        "premium_user_percentage": premium_percentage,
    }

