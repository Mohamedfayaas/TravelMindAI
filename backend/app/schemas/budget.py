"""Schemas for the budget optimizer API."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class BudgetOptimizationIn(BaseModel):
    """Request schema for budget optimization."""
    max_adjustment_percentage: Optional[int] = Field(
        default=10, 
        ge=0, 
        le=50,
        description="Maximum percentage to adjust costs for optimization (0-50%)"
    )
    focus_areas: Optional[list[str]] = Field(
        default=None,
        description="Specific areas to focus on (e.g., 'accommodation', 'food', 'activities')"
    )


class BudgetAlternativeOut(BaseModel):
    title: str
    description: str
    estimated_savings: int
    impact: str


class BudgetRecommendationOut(BaseModel):
    title: str
    description: str
    estimated_savings: int


class DailySpendingPredictionOut(BaseModel):
    day_number: int
    predicted_cost: int
    accommodation_cost: int
    food_cost: int
    transport_cost: int
    activity_cost: int
    status: str


class BudgetAnalysisOut(BaseModel):
    trip_id: int
    currency_code: str = "INR"
    budget_limit: int
    projected_total_cost: int
    estimated_remaining_budget: int
    budget_score: int
    budget_status: str
    savings_potential: int
    daily_spending_prediction: list[DailySpendingPredictionOut]
    cheaper_alternatives: list[BudgetAlternativeOut]
    ai_recommendations: list[BudgetRecommendationOut]
    summary: str


class BudgetOptimizationOut(BaseModel):
    """Response schema for budget optimization."""
    trip_id: int
    original_budget: int
    optimized_budget: int
    recommended_adjustments: list[BudgetRecommendationOut]
    potential_savings: int
    optimization_score: int
    summary: str
