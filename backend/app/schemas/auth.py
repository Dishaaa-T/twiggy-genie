from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


Diet = Literal["veg", "jain", "eggetarian", "nonveg"]


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: str = Field(min_length=1, max_length=200)
    phone: str | None = Field(default=None, max_length=30)
    diet: Diet = "nonveg"
    allergens: list[str] = Field(default_factory=list)
    default_budget: float = Field(default=500, gt=0)
    city: str = Field(min_length=1, max_length=100)

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password exceeds bcrypt's 72-byte limit")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    token: str
    token_type: str = "bearer"


class EvalTokenRequest(BaseModel):
    diet: Diet
    allergens: list[str]
    city: str = Field(min_length=1, max_length=100)
    budget: float = Field(gt=0)


class EvalTokenResponse(BaseModel):
    token: str
