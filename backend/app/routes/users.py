from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import AppUser, UserAddress
from app.schemas.users import (
    AddressCreateRequest,
    AddressResponse,
    AddressUpdateRequest,
    UserResponse,
    UserUpdateRequest,
)


router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/me", response_model=UserResponse)
def get_profile(user: AppUser = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserResponse)
def update_profile(
    payload: UserUpdateRequest,
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is None and key != "phone":
            continue
        if key == "allergens" and value is not None:
            value = [allergen.lower() for allergen in value]
        setattr(user, key, value)

    try:
        db.commit()
        db.refresh(user)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Profile database unavailable",
        ) from exc

    return user


@router.get("/me/addresses", response_model=list[AddressResponse])
def list_addresses(
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list(
        db.scalars(
            select(UserAddress)
            .where(UserAddress.user_id == user.id)
            .order_by(UserAddress.created_at)
        )
    )


@router.post(
    "/me/addresses",
    response_model=AddressResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_address(
    payload: AddressCreateRequest,
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    address = UserAddress(user_id=user.id, **payload.model_dump())
    try:
        if address.is_default:
            db.execute(
                update(UserAddress)
                .where(UserAddress.user_id == user.id)
                .values(is_default=False)
            )
        db.add(address)
        db.commit()
        db.refresh(address)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Address database unavailable",
        ) from exc

    return address


@router.patch("/me/addresses/{address_id}", response_model=AddressResponse)
def update_address(
    address_id: UUID,
    payload: AddressUpdateRequest,
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    address = db.scalar(
        select(UserAddress).where(
            UserAddress.id == address_id,
            UserAddress.user_id == user.id,
        )
    )
    if address is None:
        raise HTTPException(status_code=404, detail="Address not found")

    updates = payload.model_dump(exclude_unset=True)
    try:
        if updates.get("is_default") is True:
            db.execute(
                update(UserAddress)
                .where(UserAddress.user_id == user.id)
                .values(is_default=False)
            )
        for key, value in updates.items():
            if value is None and key not in {"latitude", "longitude"}:
                continue
            setattr(address, key, value)
        db.commit()
        db.refresh(address)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Address database unavailable",
        ) from exc

    return address


@router.delete("/me/addresses/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_address(
    address_id: UUID,
    user: AppUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    address = db.scalar(
        select(UserAddress).where(
            UserAddress.id == address_id,
            UserAddress.user_id == user.id,
        )
    )
    if address is None:
        raise HTTPException(status_code=404, detail="Address not found")

    try:
        db.delete(address)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Address database unavailable",
        ) from exc
