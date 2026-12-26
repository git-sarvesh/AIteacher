"""CRUD operations for user management."""

from typing import Optional

from sqlalchemy.orm import Session

from backend.models.user import User, Role
from backend.schemas.user import UserCreate
from backend.utils.security import get_password_hash


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Get a user by email address."""
    return db.query(User).filter(User.email == email).first()


def get_user(db: Session, user_id: int) -> Optional[User]:
    """Get a user by ID."""
    return db.query(User).filter(User.id == user_id).first()


def create_user(db: Session, user_create: UserCreate) -> User:
    """Create a new user with hashed password."""
    # Get default role (student) if not specified
    default_role = db.query(Role).filter(Role.name == "student").first()
    role_id = default_role.id if default_role else None

    hashed_password = get_password_hash(user_create.password)
    db_user = User(
        email=user_create.email,
        password_hash=hashed_password,
        role_id=role_id,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
    """Authenticate a user with email and password. Returns user or None."""
    user = get_user_by_email(db, email)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


from backend.utils.security import verify_password  # noqa: E402