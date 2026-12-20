import logging
from fastapi import APIRouter, Depends, HTTPException, Request
from app.core.limiter import limiter
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.schemas.user import UserCreate, UserLogin, UserResponse, TokenResponse
from app.core.jwt import create_access_token
from app.services.user_service import user_service
from app.core.security import hash_password
from app.core.jwt import get_current_user_id

logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/users",
    tags=["Users"]
)
@router.post("/register", response_model=UserResponse, status_code=201)
@limiter.limit("5/minute")
def register_user(
    request: Request,
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    try:
        hashed_password = hash_password(user_data.password)

        new_user = user_service.register_user(
            db=db,
            email=user_data.email,
            username=user_data.username,
            hashed_password=hashed_password
        )

        return UserResponse.model_validate(new_user)

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except Exception:
        logger.exception("USER REGISTRATION FAILED")
        raise
@router.post("/login", response_model=TokenResponse)
@limiter.limit("5/minute")
def login_user(
    request: Request,
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    user = user_service.authenticate_user(
        db=db,
        email=user_data.email,
        password=user_data.password
    )

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token(
        user_id=str(user.id)
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer"
    )

@router.get("/me", response_model=UserResponse)
def get_current_user(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    from uuid import UUID

    user = user_service.get_user(
        db=db,
        user_id=UUID(user_id)
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return UserResponse.model_validate(user)