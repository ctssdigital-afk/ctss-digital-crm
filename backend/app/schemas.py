import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class CustomerCreate(BaseModel):
    customer_name: str = Field(min_length=1, max_length=200)
    customer_details: dict[str, Any]

    @field_validator("customer_name")
    @classmethod
    def validate_customer_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Customer name is required")
        return value


class CustomerUpdate(CustomerCreate):
    pass


class CustomerResponse(CustomerCreate):
    customer_id: int

    model_config = ConfigDict(from_attributes=True)


class RequestCreate(BaseModel):
    customer_id: int = Field(gt=0)
    request_details: dict[str, Any]


class RequestUpdate(RequestCreate):
    pass


class RequestResponse(RequestCreate):
    request_id: int

    model_config = ConfigDict(from_attributes=True)


class ContactCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    address: str = Field(min_length=1, max_length=500)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=30)
    service_request: str = Field(min_length=1, max_length=5000)

    @field_validator("name", "address", "service_request")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field is required")
        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        if not re.fullmatch(r"[+()\d.\-\s]+", value) or not 7 <= sum(char.isdigit() for char in value) <= 15:
            raise ValueError("Enter a valid phone number")
        return value.strip()


class ContactResponse(BaseModel):
    customer_id: int
    request_id: int


RequestStatus = Literal[
    "requested",
    "contacted",
    "quoted",
    "approved",
    "scheduled",
    "completed",
    "invoiced",
    "paid",
]


class GoogleLoginRequest(BaseModel):
    credential: str = Field(min_length=1)


class StatusUpdate(BaseModel):
    status: RequestStatus


class NoteCreate(BaseModel):
    text: str = Field(min_length=1, max_length=5000)

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Note text is required")
        return value


class NoteUpdate(NoteCreate):
    pass
