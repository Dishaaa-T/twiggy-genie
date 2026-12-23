from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AppUser
from app.schemas.auth import (
    EvalTokenRequest,
    EvalTokenResponse,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
)
from app.services.auth import (
    authenticate_user,
    create_access_token,
    create_eval_user,
    get_user_by_email,
    hash_password,
)


router = APIRouter(prefix="/api", tags=["authentication"])


@router.post("/auth/register", response_model=TokenResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    try:
        if get_user_by_email(db, payload.email) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email is already registered",
            )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Registration database unavailable",
        ) from exc

    user = AppUser(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        phone=payload.phone,
        diet=payload.diet,
        allergens=[allergen.lower() for allergen in payload.allergens],
        default_budget=payload.default_budget,
        city=payload.city,
    )
    db.add(user)
    try:
        db.commit()
        db.refresh(user)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        ) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Registration database unavailable",
        ) from exc

    try:
        token = create_access_token(user.id)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured",
        ) from exc
    return TokenResponse(token=token)


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    try:
        user = authenticate_user(db, payload.email, payload.password)
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication database unavailable",
        ) from exc
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    try:
        token = create_access_token(user.id)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured",
        ) from exc
    return TokenResponse(token=token)


@router.post("/eval/token", response_model=EvalTokenResponse)
def evaluation_token(payload: EvalTokenRequest, db: Session = Depends(get_db)):
    try:
        user = create_eval_user(
            db,
            diet=payload.diet,
            allergens=payload.allergens,
            city=payload.city,
            budget=payload.budget,
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Evaluation user database unavailable",
        ) from exc
    try:
        token = create_access_token(user.id)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured",
        ) from exc
    return EvalTokenResponse(token=token)
