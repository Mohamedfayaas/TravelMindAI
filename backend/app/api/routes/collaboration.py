"""Routes for collaborative trip planning features."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db
from app.models.collaboration import CollaborationComment, SharedExpense, TripCollaborator, ActivitySuggestion, ActivityVote
from app.models.trip import ItineraryDay, Trip
from app.models.user import User
from app.schemas.collaboration import (
    CollaboratorInviteRequest,
    CollaboratorOut,
    CollaborationCommentCreate,
    CollaborationCommentOut,
    SharedExpenseCreate,
    SharedExpenseOut,
    ActivitySuggestionCreate,
    ActivitySuggestionOut,
    ActivityVoteIn,
    ActivityVoteOut,
)
from app.services.collaboration_manager import collaboration_manager

router = APIRouter(prefix="/trips", tags=["Collaboration"])


async def _get_trip(trip_id: int, db: AsyncSession) -> Trip:
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()
    if not trip:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
    return trip


async def _is_trip_collaborator(trip_id: int, user_id: int, db: AsyncSession) -> bool:
    result = await db.execute(
        select(TripCollaborator).where(
            TripCollaborator.trip_id == trip_id,
            TripCollaborator.user_id == user_id,
            TripCollaborator.is_active == True,
        )
    )
    return result.scalar_one_or_none() is not None


async def _resolve_collaborator(trip: Trip, user: User, db: AsyncSession) -> None:
    if trip.user_id == user.id:
        return
    if not await _is_trip_collaborator(trip.id, user.id, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a collaborator on this trip",
        )


@router.post("/{trip_id}/collaborators", response_model=CollaboratorOut, status_code=status.HTTP_201_CREATED)
async def invite_collaborator(
    trip_id: int,
    invite: CollaboratorInviteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    trip = await _get_trip(trip_id, db)
    if trip.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the owner can invite collaborators")

    from app.models.user import User as UserModel
    user_result = await db.execute(select(UserModel).where(UserModel.email == invite.email))
    invited_user = user_result.scalar_one_or_none()
    if not invited_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    existing = await db.execute(
        select(TripCollaborator).where(
            TripCollaborator.trip_id == trip_id,
            TripCollaborator.user_id == invited_user.id,
        )
    )
    collaborator = existing.scalar_one_or_none()
    if collaborator:
        if collaborator.is_active:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User is already a collaborator")
        collaborator.is_active = True
        collaborator.role = invite.role
        db.add(collaborator)
        await db.commit()
        await db.refresh(collaborator)
        collaborator_out = CollaboratorOut(
            id=collaborator.id,
            user_id=collaborator.user_id,
            email=invited_user.email,
            role=collaborator.role,
            is_active=collaborator.is_active,
            added_at=collaborator.added_at,
        )
        await collaboration_manager.broadcast(
            trip_id,
            {"type": "collaborator.updated", "data": collaborator_out.model_dump(mode="json")},
        )
        return collaborator_out

    collaborator = TripCollaborator(
        trip_id=trip_id,
        user_id=invited_user.id,
        role=invite.role,
        is_active=True,
    )
    db.add(collaborator)
    await db.commit()
    await db.refresh(collaborator)
    collaborator_out = CollaboratorOut(
        id=collaborator.id,
        user_id=collaborator.user_id,
        email=invited_user.email,
        role=collaborator.role,
        is_active=collaborator.is_active,
        added_at=collaborator.added_at,
    )
    await collaboration_manager.broadcast(
        trip_id,
        {"type": "collaborator.updated", "data": collaborator_out.model_dump(mode="json")},
    )
    return collaborator_out


@router.get("/{trip_id}/collaborators", response_model=List[CollaboratorOut])
async def list_collaborators(
    trip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    trip = await _get_trip(trip_id, db)
    await _resolve_collaborator(trip, current_user, db)

    result = await db.execute(
        select(TripCollaborator).where(
            TripCollaborator.trip_id == trip_id,
            TripCollaborator.is_active == True,
        )
    )
    collaborators = result.scalars().all()
    collaborators_out = []
    for collaborator in collaborators:
        user_result = await db.execute(select(User).where(User.id == collaborator.user_id))
        user = user_result.scalar_one_or_none()
        collaborators_out.append(
            CollaboratorOut(
                id=collaborator.id,
                user_id=collaborator.user_id,
                email=user.email if user else "",
                role=collaborator.role,
                is_active=collaborator.is_active,
                added_at=collaborator.added_at,
            )
        )
    return collaborators_out


@router.post("/{trip_id}/comments", response_model=CollaborationCommentOut, status_code=status.HTTP_201_CREATED)
async def add_comment(
    trip_id: int,
    comment: CollaborationCommentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    trip = await _get_trip(trip_id, db)
    await _resolve_collaborator(trip, current_user, db)

    if comment.itinerary_day_id is not None:
        day_result = await db.execute(
            select(ItineraryDay).where(
                ItineraryDay.id == comment.itinerary_day_id,
                ItineraryDay.trip_id == trip_id,
            )
        )
        day = day_result.scalar_one_or_none()
        if not day:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid itinerary day")

    new_comment = CollaborationComment(
        trip_id=trip_id,
        user_id=current_user.id,
        itinerary_day_id=comment.itinerary_day_id,
        message=comment.message,
    )
    db.add(new_comment)
    await db.commit()
    await db.refresh(new_comment)

    comment_out = CollaborationCommentOut(
        id=new_comment.id,
        trip_id=new_comment.trip_id,
        user_id=new_comment.user_id,
        user_email=current_user.email,
        itinerary_day_id=new_comment.itinerary_day_id,
        message=new_comment.message,
        created_at=new_comment.created_at,
    )
    await collaboration_manager.broadcast(
        trip_id,
        {"type": "comment.created", "data": comment_out.model_dump(mode="json")},
    )
    return comment_out


@router.get("/{trip_id}/comments", response_model=List[CollaborationCommentOut])
async def get_comments(
    trip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    trip = await _get_trip(trip_id, db)
    await _resolve_collaborator(trip, current_user, db)

    result = await db.execute(select(CollaborationComment).where(CollaborationComment.trip_id == trip_id).order_by(CollaborationComment.created_at))
    comments = result.scalars().all()

    comments_out = []
    for comment in comments:
        user_result = await db.execute(select(User).where(User.id == comment.user_id))
        user = user_result.scalar_one_or_none()
        comments_out.append(
            CollaborationCommentOut(
                id=comment.id,
                trip_id=comment.trip_id,
                user_id=comment.user_id,
                user_email=user.email if user else "",
                itinerary_day_id=comment.itinerary_day_id,
                message=comment.message,
                created_at=comment.created_at,
            )
        )
    return comments_out


@router.post("/{trip_id}/expenses", response_model=SharedExpenseOut, status_code=status.HTTP_201_CREATED)
async def add_expense(
    trip_id: int,
    expense: SharedExpenseCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    trip = await _get_trip(trip_id, db)
    await _resolve_collaborator(trip, current_user, db)

    split_with = list(dict.fromkeys(expense.split_with or []))
    split_with = [user_id for user_id in split_with if user_id != current_user.id]
    collaborators_result = await db.execute(
        select(TripCollaborator.user_id).where(
            TripCollaborator.trip_id == trip_id,
            TripCollaborator.is_active == True,
        )
    )
    allowed_participants = {trip.user_id, *collaborators_result.scalars().all()}
    invalid_participants = set(split_with) - allowed_participants
    if invalid_participants:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Expenses can only be split with active trip collaborators",
        )

    new_expense = SharedExpense(
        trip_id=trip_id,
        description=expense.description,
        amount=expense.amount,
        paid_by_user_id=current_user.id,
        split_with=split_with,
    )
    db.add(new_expense)
    await db.commit()
    await db.refresh(new_expense)

    participants = list(dict.fromkeys([current_user.id, *split_with]))
    share = round(expense.amount / max(1, len(participants)), 2)

    expense_out = SharedExpenseOut(
        id=new_expense.id,
        trip_id=new_expense.trip_id,
        description=new_expense.description,
        amount=new_expense.amount,
        paid_by_user_id=new_expense.paid_by_user_id,
        paid_by_user_email=current_user.email,
        split_with=new_expense.split_with,
        per_person_share=share,
        created_at=new_expense.created_at,
    )
    await collaboration_manager.broadcast(
        trip_id,
        {"type": "expense.created", "data": expense_out.model_dump(mode="json")},
    )
    return expense_out


@router.get("/{trip_id}/expenses", response_model=List[SharedExpenseOut])
async def get_expenses(
    trip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    trip = await _get_trip(trip_id, db)
    await _resolve_collaborator(trip, current_user, db)

    result = await db.execute(select(SharedExpense).where(SharedExpense.trip_id == trip_id).order_by(SharedExpense.created_at))
    expenses = result.scalars().all()
    expenses_out = []
    for expense in expenses:
        paid_by = None
        if expense.paid_by_user_id is not None:
            user_result = await db.execute(select(User).where(User.id == expense.paid_by_user_id))
            paid_by = user_result.scalar_one_or_none()
        participants = list(dict.fromkeys(
            [p for p in [expense.paid_by_user_id, *expense.split_with] if p is not None]
        ))
        share = round(expense.amount / max(1, len(participants)), 2)
        expenses_out.append(
            SharedExpenseOut(
                id=expense.id,
                trip_id=expense.trip_id,
                description=expense.description,
                amount=expense.amount,
                paid_by_user_id=expense.paid_by_user_id,
                paid_by_user_email=paid_by.email if paid_by else None,
                split_with=expense.split_with,
                per_person_share=share,
                created_at=expense.created_at,
            )
        )
    return expenses_out


@router.post("/{trip_id}/activity-suggestions", response_model=ActivitySuggestionOut, status_code=status.HTTP_201_CREATED)
async def create_activity_suggestion(
    trip_id: int,
    suggestion: ActivitySuggestionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Submit an activity suggestion for collaborative planning."""
    trip = await _get_trip(trip_id, db)
    await _resolve_collaborator(trip, current_user, db)
    
    # Verify itinerary_day exists and belongs to this trip
    day_result = await db.execute(
        select(ItineraryDay).where(
            ItineraryDay.id == suggestion.itinerary_day_id,
            ItineraryDay.trip_id == trip_id,
        )
    )
    itinerary_day = day_result.scalar_one_or_none()
    if not itinerary_day:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Itinerary day not found")
    
    activity_sugg = ActivitySuggestion(
        trip_id=trip_id,
        itinerary_day_id=suggestion.itinerary_day_id,
        suggested_by_user_id=current_user.id,
        activity_title=suggestion.activity_title,
        description=suggestion.description,
        estimated_cost=suggestion.estimated_cost,
        activity_type=suggestion.activity_type,
        reason_for_suggestion=suggestion.reason_for_suggestion,
    )
    db.add(activity_sugg)
    await db.commit()
    await db.refresh(activity_sugg)
    
    suggestion_out = ActivitySuggestionOut(
        id=activity_sugg.id,
        trip_id=activity_sugg.trip_id,
        itinerary_day_id=activity_sugg.itinerary_day_id,
        suggested_by_user_id=activity_sugg.suggested_by_user_id,
        suggested_by_email=current_user.email,
        activity_title=activity_sugg.activity_title,
        description=activity_sugg.description,
        estimated_cost=activity_sugg.estimated_cost,
        activity_type=activity_sugg.activity_type,
        reason_for_suggestion=activity_sugg.reason_for_suggestion,
        created_at=activity_sugg.created_at,
        vote_count=0,
        support_votes=0,
        skip_votes=0,
        user_vote=None,
    )
    await collaboration_manager.broadcast(
        trip_id,
        {"type": "activity_suggestion.created", "data": suggestion_out.model_dump(mode="json")},
    )
    return suggestion_out


@router.get("/{trip_id}/activity-suggestions", response_model=List[ActivitySuggestionOut])
async def get_activity_suggestions(
    trip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all activity suggestions for a trip."""
    trip = await _get_trip(trip_id, db)
    await _resolve_collaborator(trip, current_user, db)
    
    result = await db.execute(
        select(ActivitySuggestion).where(ActivitySuggestion.trip_id == trip_id).order_by(ActivitySuggestion.created_at)
    )
    suggestions = result.scalars().all()
    
    suggestions_out = []
    for sugg in suggestions:
        # Get votes for this suggestion
        votes_result = await db.execute(
            select(ActivityVote).where(ActivityVote.suggestion_id == sugg.id)
        )
        votes = votes_result.scalars().all()
        
        support_votes = sum(1 for v in votes if v.vote_value == 1)
        skip_votes = sum(1 for v in votes if v.vote_value == -1)
        
        # Get current user's vote
        user_vote_result = await db.execute(
            select(ActivityVote).where(
                ActivityVote.suggestion_id == sugg.id,
                ActivityVote.user_id == current_user.id,
            )
        )
        user_vote = user_vote_result.scalar_one_or_none()
        
        suggested_by = sugg.suggested_by
        suggestions_out.append(
            ActivitySuggestionOut(
                id=sugg.id,
                trip_id=sugg.trip_id,
                itinerary_day_id=sugg.itinerary_day_id,
                suggested_by_user_id=sugg.suggested_by_user_id,
                suggested_by_email=suggested_by.email if suggested_by else "unknown",
                activity_title=sugg.activity_title,
                description=sugg.description,
                estimated_cost=sugg.estimated_cost,
                activity_type=sugg.activity_type,
                reason_for_suggestion=sugg.reason_for_suggestion,
                created_at=sugg.created_at,
                vote_count=len(votes),
                support_votes=support_votes,
                skip_votes=skip_votes,
                user_vote=user_vote.vote_value if user_vote else None,
            )
        )
    
    return suggestions_out


@router.post("/{trip_id}/activity-suggestions/{suggestion_id}/vote", response_model=ActivityVoteOut, status_code=status.HTTP_201_CREATED)
async def vote_on_activity_suggestion(
    trip_id: int,
    suggestion_id: int,
    vote: ActivityVoteIn,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Vote on an activity suggestion (support/skip/neutral)."""
    trip = await _get_trip(trip_id, db)
    await _resolve_collaborator(trip, current_user, db)
    
    # Verify suggestion exists and belongs to this trip
    sugg_result = await db.execute(
        select(ActivitySuggestion).where(
            ActivitySuggestion.id == suggestion_id,
            ActivitySuggestion.trip_id == trip_id,
        )
    )
    suggestion = sugg_result.scalar_one_or_none()
    if not suggestion:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Suggestion not found")
    
    # Check for existing vote from this user
    existing_vote_result = await db.execute(
        select(ActivityVote).where(
            ActivityVote.suggestion_id == suggestion_id,
            ActivityVote.user_id == current_user.id,
        )
    )
    existing_vote = existing_vote_result.scalar_one_or_none()
    
    if existing_vote:
        # Update existing vote
        existing_vote.vote_value = vote.vote_value
        db.add(existing_vote)
        await db.commit()
        await db.refresh(existing_vote)
        vote_out = ActivityVoteOut(
            id=existing_vote.id,
            suggestion_id=existing_vote.suggestion_id,
            user_id=existing_vote.user_id,
            vote_value=existing_vote.vote_value,
            created_at=existing_vote.created_at,
        )
        await collaboration_manager.broadcast(
            trip_id,
            {"type": "activity_vote.updated", "data": vote_out.model_dump(mode="json")},
        )
        return vote_out
    else:
        # Create new vote
        new_vote = ActivityVote(
            suggestion_id=suggestion_id,
            user_id=current_user.id,
            vote_value=vote.vote_value,
        )
        db.add(new_vote)
        await db.commit()
        await db.refresh(new_vote)
        vote_out = ActivityVoteOut(
            id=new_vote.id,
            suggestion_id=new_vote.suggestion_id,
            user_id=new_vote.user_id,
            vote_value=new_vote.vote_value,
            created_at=new_vote.created_at,
        )
        await collaboration_manager.broadcast(
            trip_id,
            {"type": "activity_vote.updated", "data": vote_out.model_dump(mode="json")},
        )
        return vote_out


@router.get("/{trip_id}/activity-suggestions/{suggestion_id}", response_model=ActivitySuggestionOut)
async def get_activity_suggestion_detail(
    trip_id: int,
    suggestion_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed view of a specific activity suggestion with vote breakdown."""
    trip = await _get_trip(trip_id, db)
    await _resolve_collaborator(trip, current_user, db)
    
    sugg_result = await db.execute(
        select(ActivitySuggestion).where(
            ActivitySuggestion.id == suggestion_id,
            ActivitySuggestion.trip_id == trip_id,
        )
    )
    suggestion = sugg_result.scalar_one_or_none()
    if not suggestion:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Suggestion not found")
    
    # Get votes for this suggestion
    votes_result = await db.execute(
        select(ActivityVote).where(ActivityVote.suggestion_id == suggestion_id)
    )
    votes = votes_result.scalars().all()
    
    support_votes = sum(1 for v in votes if v.vote_value == 1)
    skip_votes = sum(1 for v in votes if v.vote_value == -1)
    
    # Get current user's vote
    user_vote_result = await db.execute(
        select(ActivityVote).where(
            ActivityVote.suggestion_id == suggestion_id,
            ActivityVote.user_id == current_user.id,
        )
    )
    user_vote = user_vote_result.scalar_one_or_none()
    
    suggested_by = suggestion.suggested_by
    return ActivitySuggestionOut(
        id=suggestion.id,
        trip_id=suggestion.trip_id,
        itinerary_day_id=suggestion.itinerary_day_id,
        suggested_by_user_id=suggestion.suggested_by_user_id,
        suggested_by_email=suggested_by.email if suggested_by else "unknown",
        activity_title=suggestion.activity_title,
        description=suggestion.description,
        estimated_cost=suggestion.estimated_cost,
        activity_type=suggestion.activity_type,
        reason_for_suggestion=suggestion.reason_for_suggestion,
        created_at=suggestion.created_at,
        vote_count=len(votes),
        support_votes=support_votes,
        skip_votes=skip_votes,
        user_vote=user_vote.vote_value if user_vote else None,
    )
