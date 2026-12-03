"""Authentication, email verification, and password recovery routes."""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import get_current_user
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.db.base import get_db
from app.models.user import AuthActionToken, User, UserPreferences
from app.models.trip import Trip
from app.schemas.user import (
    AuthActionResponse,
    AuthActionTokenIn,
    EmailIn,
    PasswordResetConfirmIn,
    TokenOut,
    UserCreate,
    UserLogin,
    UserOut,
)
from app.services.auth_email_service import build_action_url, deliver_action_email

router = APIRouter()
VERIFY_EMAIL = "verify_email"
RESET_PASSWORD = "reset_password"
RESTORE_ACCOUNT = "restore_account"


async def _create_action_token(
    db: AsyncSession,
    user: User,
    purpose: str,
    expires_in: timedelta | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    await db.execute(
        update(AuthActionToken)
        .where(
            AuthActionToken.user_id == user.id,
            AuthActionToken.purpose == purpose,
            AuthActionToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    raw_token = secrets.token_urlsafe(32)
    db.add(
        AuthActionToken(
            user_id=user.id,
            token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            purpose=purpose,
            expires_at=now + (expires_in or timedelta(minutes=settings.AUTH_ACTION_TOKEN_EXPIRE_MINUTES)),
        )
    )
    return raw_token


async def _deliver_action(
    user: User,
    path: str,
    subject: str,
    raw_token: str,
) -> str | None:
    action_url = build_action_url(path, raw_token)
    try:
        return await deliver_action_email(user.email, subject, action_url)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


async def _valid_action_token(
    db: AsyncSession,
    raw_token: str,
    purpose: str,
) -> tuple[AuthActionToken, User]:
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    result = await db.execute(
        select(AuthActionToken, User)
        .join(User, User.id == AuthActionToken.user_id)
        .where(
            AuthActionToken.token_hash == token_hash,
            AuthActionToken.purpose == purpose,
            AuthActionToken.used_at.is_(None),
        )
    )
    row = result.one_or_none()
    now = datetime.now(timezone.utc)
    if row is None:
        raise HTTPException(status_code=400, detail="Invalid or expired link.")

    action_token, user = row
    expires_at = action_token.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        raise HTTPException(status_code=400, detail="Invalid or expired link.")
    return action_token, user


@router.post(
    "/signup",
    response_model=AuthActionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def signup(data: UserCreate, db: AsyncSession = Depends(get_db)):
    """Create an account and send an email verification link."""
    result = await db.execute(select(User).where(User.email == data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        is_email_verified=False,
    )
    db.add(user)
    await db.flush()
    db.add(UserPreferences(user_id=user.id))
    raw_token = await _create_action_token(db, user, VERIFY_EMAIL)
    await db.commit()
    debug_url = await _deliver_action(
        user,
        "/verify-email",
        "Verify your TravelMind account",
        raw_token,
    )
    return AuthActionResponse(
        message="Account created. Check your email to verify your address.",
        debug_action_url=debug_url,
    )


@router.post("/verify-email", response_model=AuthActionResponse)
async def verify_email(data: AuthActionTokenIn, db: AsyncSession = Depends(get_db)):
    action_token, user = await _valid_action_token(db, data.token, VERIFY_EMAIL)
    action_token.used_at = datetime.now(timezone.utc)
    user.is_email_verified = True
    await db.commit()
    return AuthActionResponse(message="Email verified. You can now sign in.")


@router.post("/verify-email/resend", response_model=AuthActionResponse)
async def resend_verification(data: EmailIn, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()
    debug_url = None
    if user and not user.is_email_verified:
        raw_token = await _create_action_token(db, user, VERIFY_EMAIL)
        await db.commit()
        debug_url = await _deliver_action(
            user,
            "/verify-email",
            "Verify your TravelMind account",
            raw_token,
        )
    return AuthActionResponse(
        message="If the account needs verification, a link has been sent.",
        debug_action_url=debug_url,
    )


@router.post("/password-reset/request", response_model=AuthActionResponse)
async def request_password_reset(data: EmailIn, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()
    debug_url = None
    if user:
        raw_token = await _create_action_token(db, user, RESET_PASSWORD)
        await db.commit()
        debug_url = await _deliver_action(
            user,
            "/reset-password",
            "Reset your TravelMind password",
            raw_token,
        )
    return AuthActionResponse(
        message="If an account exists for that address, a password reset link has been sent.",
        debug_action_url=debug_url,
    )


@router.post("/password-reset/confirm", response_model=AuthActionResponse)
async def confirm_password_reset(
    data: PasswordResetConfirmIn,
    db: AsyncSession = Depends(get_db),
):
    action_token, user = await _valid_action_token(db, data.token, RESET_PASSWORD)
    now = datetime.now(timezone.utc)
    action_token.used_at = now
    user.hashed_password = hash_password(data.password)
    await db.execute(
        update(AuthActionToken)
        .where(
            AuthActionToken.user_id == user.id,
            AuthActionToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    await db.commit()
    return AuthActionResponse(message="Password updated. You can now sign in.")


@router.post("/login", response_model=TokenOut)
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    """Authenticate verified users and return JWT tokens."""
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verify your email before signing in.",
        )
    if user.deletion_requested_at is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account deletion is pending. Restore your account using the recovery email link.",
        )

    return TokenOut(
        access_token=create_access_token(subject=user.id),
        refresh_token=create_refresh_token(subject=user.id),
        token_type="bearer",
    )


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get the currently authenticated user's profile."""
    return UserOut.model_validate(current_user)


@router.get("/me/export")
async def export_account_data(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Download the authenticated user's profile, preferences and trips as JSON."""
    user_result = await db.execute(
        select(User)
        .options(selectinload(User.preferences))
        .where(User.id == current_user.id)
    )
    user = user_result.scalar_one()
    trip_result = await db.execute(
        select(Trip)
        .options(
            selectinload(Trip.itinerary_days),
            selectinload(Trip.refinement_logs),
            selectinload(Trip.comments),
            selectinload(Trip.expenses),
            selectinload(Trip.activity_suggestions),
        )
        .where(Trip.user_id == current_user.id)
        .order_by(Trip.created_at)
    )
    trips = trip_result.scalars().unique().all()

    export = {
        "format_version": 1,
        "exported_at": datetime.now(timezone.utc),
        "account": {
            "id": user.id,
            "email": user.email,
            "role": user.role.value,
            "is_email_verified": user.is_email_verified,
            "created_at": user.created_at,
        },
        "preferences": user.preferences,
        "trips": [
            {
                "id": trip.id,
                "destination": trip.destination,
                "start_date": trip.start_date,
                "end_date": trip.end_date,
                "budget": trip.budget,
                "currency_code": trip.currency_code,
                "interests": trip.interests,
                "travelers": trip.travelers,
                "status": trip.status.value,
                "created_at": trip.created_at,
                "itinerary_days": trip.itinerary_days,
                "refinement_history": trip.refinement_logs,
                "comments": trip.comments,
                "expenses": trip.expenses,
                "activity_suggestions": trip.activity_suggestions,
            }
            for trip in trips
        ],
    }
    return JSONResponse(
        content=jsonable_encoder(export),
        headers={"Content-Disposition": 'attachment; filename="travelmind-data-export.json"'},
    )


@router.post("/me/delete", response_model=AuthActionResponse)
async def request_account_deletion(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Start a recoverable 30-day deletion window and email a one-time restore link."""
    if current_user.deletion_requested_at is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Account deletion is already pending.",
        )

    current_user.deletion_requested_at = datetime.now(timezone.utc)
    raw_token = await _create_action_token(
        db,
        current_user,
        RESTORE_ACCOUNT,
        expires_in=timedelta(days=30),
    )
    debug_url = await _deliver_action(
        current_user,
        "/restore-account",
        "Restore your TravelMind account",
        raw_token,
    )
    await db.commit()
    return AuthActionResponse(
        message="Account deletion is scheduled in 30 days. Use the recovery email link to restore it sooner.",
        debug_action_url=debug_url,
    )


@router.post("/restore-account", response_model=AuthActionResponse)
async def restore_account(
    data: AuthActionTokenIn,
    db: AsyncSession = Depends(get_db),
):
    action_token, user = await _valid_action_token(db, data.token, RESTORE_ACCOUNT)
    action_token.used_at = datetime.now(timezone.utc)
    user.deletion_requested_at = None
    await db.commit()
    return AuthActionResponse(message="Your account has been restored. You can now sign in.")
