from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class InvitationCreate(BaseModel):
    email: EmailStr
    role: Literal["employee", "support_engineer"]


class InvitationAccept(BaseModel):
    token: str = Field(min_length=1, max_length=255)
    full_name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=8)


class InvitationResponse(BaseModel):
    id: UUID
    email: EmailStr
    role: str
    expires_at: datetime
    invitation_token: str