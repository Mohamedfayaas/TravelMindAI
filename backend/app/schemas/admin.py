from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List


class PromptVersionIn(BaseModel):
    version_label: str
    system_prompt_text: str
    is_active: bool = False


class PromptVersionOut(PromptVersionIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class CostItem(BaseModel):
    date: str
    total_cost: float


class CostDashboardOut(BaseModel):
    items: List[CostItem]


class PopularDestination(BaseModel):
    destination: str
    count: int


class MonthlyMetric(BaseModel):
    period: str  # YYYY-MM
    trips_count: int
    ai_requests: int
    ai_cost: float


class ErrorLogOut(BaseModel):
    id: int
    level: str
    message: str
    metadata: Optional[str] = Field(default=None, validation_alias="metadata_json")
    request_path: Optional[str] = None
    user_id: Optional[int] = None
    created_at: datetime


class AdminOverviewOut(BaseModel):
    active_users: int
    total_trips: int
    ai_requests: int
    ai_cost_total: float
    popular_destinations: List[PopularDestination]
    monthly_metrics: List[MonthlyMetric]
    recent_errors: List[ErrorLogOut]
    model_config = ConfigDict(from_attributes=True)


# Module 4: Admin Analytics schemas


class AdminAnalyticsIn(BaseModel):
    """Create admin action log entry."""
    action_type: str = Field(..., min_length=1, max_length=50)
    action_description: Optional[str] = Field(default=None, max_length=1000)
    resource_type: Optional[str] = Field(default=None, max_length=50)
    resource_id: Optional[int] = Field(default=None, ge=1)


class AdminAnalyticsOut(BaseModel):
    """Admin action log entry."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    admin_id: int
    action_type: str
    action_description: Optional[str]
    timestamp: datetime
    resource_type: Optional[str]
    resource_id: Optional[int]
    details_json: Optional[str]


class TripUsageMetricsOut(BaseModel):
    """Trip usage and engagement metrics."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    trip_id: int
    user_id: int
    itinerary_updates: int
    refinement_count: int
    collaborator_count: int
    shared_count: int
    activity_suggestions_count: int
    voting_participation: int
    budget_optimizations: int
    ai_requests_count: int
    ai_cost_usd: float
    days_since_creation: int
    engagement_score: float  # 0-100
    created_at: datetime


class UserActivityOut(BaseModel):
    """User activity and retention metrics."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    total_trips_created: int
    total_trips_shared: int
    total_collaborations: int
    total_ai_requests: int
    total_ai_cost_usd: float
    last_login: Optional[datetime]
    last_trip_created: Optional[datetime]
    is_active: bool
    is_premium: bool
    days_since_signup: int
    days_since_last_activity: int
    user_quality_score: float  # 0-100
    created_at: datetime


class AdminAnalyticsDashboardOut(BaseModel):
    """Admin analytics dashboard data."""
    model_config = ConfigDict(from_attributes=True)

    total_admin_actions: int
    recent_admin_actions: List[AdminAnalyticsOut]
    top_engaging_trips: List[TripUsageMetricsOut]
    active_users_metrics: List[UserActivityOut]
    average_engagement_score: float
    premium_user_percentage: float  # 0-100
