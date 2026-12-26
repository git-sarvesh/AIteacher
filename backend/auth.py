"""Authentication service for AI Teacher Backend."""

from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.crud.user import authenticate_user, create_user, get_user_by_email
from backend.schemas.user import UserCreate, UserResponse
from backend.utils.security import create_access_token, create_refresh_token, get_password_hash


class AuthService:
    """Service class for authentication operations."""

    @staticmethod
    def register_user(db: Session, user_create: UserCreate) -> UserResponse:
        """Register a new user. Raises if email already exists."""
        existing_user = get_user_by_email(db, user_create.email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )
        db_user = create_user(db, user_create)
        return UserResponse.model_validate(db_user)

    @staticmethod
    def login_user(db: Session, email: str, password: str) -> dict:
        """Authenticate a user and return access/refresh tokens."""
        user = authenticate_user(db, email, password)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Inactive user",
            )

        access_token_expires = timedelta(minutes=int(__import__("os").getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15")))
        access_token = create_access_token(
            data={"sub": user.email, "user_id": user.id},
            expires_delta=access_token_expires,
        )
        refresh_token = create_refresh_token(data={"sub": user.email})

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }