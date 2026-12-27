import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.connection import get_db
from database.models import RegistrationChallenge, User

from schemas.auth_schema import (
    UserRegister,
    UserLogin,
    RegistrationOTPVerify,
    TokenResponse,
    UserResponse
)

from auth.security import (
    hash_password,
    verify_password,
    create_access_token
)

from api.dependencies import get_current_user
from config import (
    OTP_EXPIRY_MINUTES,
    OTP_MAX_ATTEMPTS,
    OTP_RESEND_SECONDS,
    SECRET_KEY,
)
from services.email_service import (
    EmailDeliveryNotConfigured,
    send_registration_otp,
)


router = APIRouter(
    tags=["Authentication"]
)
logger = logging.getLogger(__name__)


@router.post("/register/request-otp")
def request_registration_otp(
    data: UserRegister,
    db: Session = Depends(get_db)
):
    email = str(data.email).lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    now = datetime.now(timezone.utc)
    challenge = (
        db.query(RegistrationChallenge)
        .filter(RegistrationChallenge.email == email)
        .first()
    )
    if challenge:
        created_at = challenge.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        if (now - created_at).total_seconds() < OTP_RESEND_SECONDS:
            raise HTTPException(
                status_code=429,
                detail="Please wait before requesting another verification code."
            )

    otp = f"{secrets.randbelow(1_000_000):06d}"
    challenge_values = {
        "email": email,
        "name": data.name.strip(),
        "hashed_password": hash_password(data.password),
        "otp_digest": hmac.new(
            SECRET_KEY.encode(),
            f"{email}:{otp}".encode(),
            hashlib.sha256,
        ).hexdigest(),
        "created_at": now,
        "expires_at": now + timedelta(minutes=OTP_EXPIRY_MINUTES),
        "attempts": 0,
    }

    try:
        if challenge:
            for field, value in challenge_values.items():
                setattr(challenge, field, value)
        else:
            challenge = RegistrationChallenge(**challenge_values)
            db.add(challenge)
        db.commit()
    except Exception:
        db.rollback()
        raise

    try:
        send_registration_otp(email, otp)
    except EmailDeliveryNotConfigured as error:
        db.delete(challenge)
        db.commit()
        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error
    except Exception as error:
        db.delete(challenge)
        db.commit()
        logger.exception("Could not deliver registration OTP to %s", email)
        raise HTTPException(
            status_code=503,
            detail="Could not send the verification email. Please try again later.",
        ) from error

    return {
        "message": "Verification code sent to your email.",
        "email": email,
        "resend_after_seconds": OTP_RESEND_SECONDS,
    }


@router.post("/register/verify-otp", response_model=TokenResponse)
def verify_registration_otp(
    data: RegistrationOTPVerify,
    db: Session = Depends(get_db)
):
    email = str(data.email).lower()
    challenge = (
        db.query(RegistrationChallenge)
        .filter(RegistrationChallenge.email == email)
        .first()
    )
    if not challenge:
        raise HTTPException(
            status_code=400,
            detail="Request a new verification code to continue."
        )

    now = datetime.now(timezone.utc)
    expires_at = challenge.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        db.delete(challenge)
        db.commit()
        raise HTTPException(
            status_code=400,
            detail="Your verification code expired. Request a new code."
        )

    if challenge.attempts >= OTP_MAX_ATTEMPTS:
        raise HTTPException(
            status_code=429,
            detail="Too many incorrect codes. Wait before requesting a new code."
        )

    expected_digest = hmac.new(
        SECRET_KEY.encode(),
        f"{email}:{data.otp}".encode(),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(challenge.otp_digest, expected_digest):
        challenge.attempts += 1
        db.commit()
        raise HTTPException(
            status_code=400,
            detail=(
                "Too many incorrect codes. Wait before requesting a new code."
                if challenge.attempts >= OTP_MAX_ATTEMPTS
                else "Incorrect verification code."
            )
        )

    if db.query(User).filter(User.email == email).first():
        db.delete(challenge)
        db.commit()
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    user = User(
        name=challenge.name,
        email=email,
        hashed_password=challenge.hashed_password,
    )
    db.add(user)
    db.delete(challenge)
    db.commit()
    db.refresh(user)

    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
    }


# LOGIN
@router.post("/login", response_model=TokenResponse)
def login(
    data: UserLogin,
    db: Session = Depends(get_db)
):

    email = data.email.lower()

    user = db.query(User).filter(
        User.email == email
    ).first()

    if not user or not verify_password(
        data.password,
        user.hashed_password
    ):

        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    token = create_access_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer"
    }


# GET LOGGED-IN USER
@router.get("/me", response_model=UserResponse)
def get_profile(
    current_user: User = Depends(get_current_user)
):

    return current_user