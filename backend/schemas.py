from datetime import datetime
from typing import Annotated
from pydantic import BaseModel, Field, field_validator
import re

class Credentials(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def email_format(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Enter a valid email address.")
        return value

class OtpInput(BaseModel):
    challenge: str = Field(pattern=r"^[0-9a-f]{32}$")
    code: str = Field(pattern=r"^[0-9]{6}$")

class BookingInput(BaseModel):
    event_id: int = Field(gt=0)
    seats: list[Annotated[int, Field(ge=1, le=300)]] = Field(min_length=1, max_length=8)

    @field_validator("seats")
    @classmethod
    def unique_seats(cls, seats):
        if len(seats) != len(set(seats)):
            raise ValueError("Choose each seat only once.")
        return sorted(seats)

class EventInput(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    city: str = Field(min_length=1, max_length=80)
    description: str = Field(max_length=1000)
    starts_at: datetime
    capacity: int = Field(ge=1, le=300)
    price_paise: int = Field(ge=0, le=10000000)

class ShowCancellationInput(BaseModel):
    reason: str = Field(min_length=1, max_length=300)

    @field_validator("reason", mode="before")
    @classmethod
    def trim_reason(cls, value):
        return value.strip() if isinstance(value, str) else value
