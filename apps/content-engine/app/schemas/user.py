from datetime import datetime
from typing import Optional, List, Dict
from uuid import UUID

from pydantic import BaseModel, EmailStr, field_validator, conint, ConfigDict


class UserBase(BaseModel):
    email: EmailStr
    first_name: str
    last_name: Optional[str] = None
    role: str = "agent"

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        if v not in ["agent", "coach", "partner"]:
            raise ValueError('role must be one of: agent, coach, partner')
        return v


class UserCreate(UserBase):
    password: Optional[str] = None
    kratosId: Optional[str] = None


class User(BaseModel):
    """User schema for internal use (matches SQLAlchemy model)"""
    model_config = ConfigDict(from_attributes=True)

    id: str
    kratosId: Optional[str] = None
    email: EmailStr
    firstName: str
    lastName: Optional[str] = None
    role: str
    isActive: bool


class UserResponse(BaseModel):
    """User response schema for API responses"""
    model_config = ConfigDict(from_attributes=True)

    id: str
    kratosId: Optional[str] = None
    email: EmailStr
    firstName: str
    lastName: Optional[str] = None
    role: str
    isActive: bool
    isVerified: bool

    # Agent-specific fields
    profession: Optional[str] = None
    experienceLevel: Optional[str] = None
    ambitionLevel: Optional[str] = None

    # Coach-specific fields
    teamSize: Optional[int] = None
    coachingStyle: Optional[str] = None
    inviteCode: Optional[str] = None

    # Settings
    workDays: Optional[List[str]] = None
    focusAreas: Optional[List[str]] = None
    alertPreferences: Optional[Dict[str, bool]] = None
    notificationPreferences: Optional[Dict[str, bool]] = None

    # Subscription info
    subscriptionStatus: Optional[str] = None


class UserUpdate(BaseModel):
    """User update schema for profile updates"""

    firstName: Optional[str] = None
    lastName: Optional[str] = None

    # Agent-specific fields
    profession: Optional[str] = None
    experienceLevel: Optional[str] = None
    ambitionLevel: Optional[str] = None

    # Coach-specific fields
    teamSize: Optional[conint(ge=0)] = None
    coachingStyle: Optional[str] = None

    # Settings
    workDays: Optional[List[str]] = None
    focusAreas: Optional[List[str]] = None
    alertPreferences: Optional[Dict[str, bool]] = None
    notificationPreferences: Optional[Dict[str, bool]] = None

    @field_validator("firstName")
    @classmethod
    def validate_first_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.strip():
            raise ValueError('firstName cannot be empty')
        return v

    @field_validator("experienceLevel")
    @classmethod
    def validate_experience_level(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in ["new", "growing", "experienced", "veteran"]:
            raise ValueError('invalid experienceLevel')
        return v

    @field_validator("ambitionLevel")
    @classmethod
    def validate_ambition_level(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in ["conservative", "moderate", "aggressive"]:
            raise ValueError('invalid ambitionLevel')
        return v

    @field_validator("workDays")
    @classmethod
    def validate_work_days(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v is not None:
            valid_days = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
            for day in v:
                if day.lower()[:3] not in valid_days:
                    raise ValueError(f'invalid day: {day}')
        return v
