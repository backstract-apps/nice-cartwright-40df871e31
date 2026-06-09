from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class MaysonPlatformAuthMagicLink(BaseModel):
    email: Optional[str]=None
    token_hash: Optional[str]=None
    is_used: Optional[bool]=None
    expires_at: Optional[datetime.time]=None
    created_at: Optional[datetime.time]=None


class ReadMaysonPlatformAuthMagicLink(BaseModel):
    email: Optional[str]=None
    token_hash: Optional[str]=None
    is_used: Optional[bool]=None
    expires_at: Optional[datetime.time]=None
    created_at: Optional[datetime.time]=None
    class Config:
        from_attributes = True


class MaysonPlatformAuthOtp(BaseModel):
    email: str
    otp: str
    validity: Optional[str]=None
    created_at: datetime.time


class ReadMaysonPlatformAuthOtp(BaseModel):
    email: str
    otp: str
    validity: Optional[str]=None
    created_at: datetime.time
    class Config:
        from_attributes = True


class MaysonRequestLogger(BaseModel):
    ts_utc: Optional[datetime.time]=None
    method: Optional[str]=None
    path: Optional[str]=None
    status_code: Optional[Union[int, float]]=None
    duration_ms: Optional[float]=None
    client_ip: Optional[str]=None
    user_agent: Optional[str]=None
    content_length: Optional[Union[int, float]]=None
    query_params: Optional[str]=None
    style: Optional[str]=None
    message: Optional[str]=None


class ReadMaysonRequestLogger(BaseModel):
    ts_utc: Optional[datetime.time]=None
    method: Optional[str]=None
    path: Optional[str]=None
    status_code: Optional[Union[int, float]]=None
    duration_ms: Optional[float]=None
    client_ip: Optional[str]=None
    user_agent: Optional[str]=None
    content_length: Optional[Union[int, float]]=None
    query_params: Optional[str]=None
    style: Optional[str]=None
    message: Optional[str]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    phone: Optional[str]=None
    created_at: Optional[datetime.time]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    phone: Optional[str]=None
    created_at: Optional[datetime.time]=None
    class Config:
        from_attributes = True




class PostPlatformAuthPackageMaysonAuthOtpEmailLogin(BaseModel):
    email: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthOtpEmailVerify(BaseModel):
    email: str = Field(..., max_length=100)
    otp: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthMagicEmailLogin(BaseModel):
    email: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetUsersUserIdQueryParams(BaseModel):
    """Query parameter validation for get_users_user_id"""
    user_id: int = Field(..., ge=1, description="User Id")

    class Config:
        populate_by_name = True


class GetPlatformAuthPackageMaysonAuthMagicVerifyQueryParams(BaseModel):
    """Query parameter validation for get_platform_auth_package_mayson_auth_magic_verify"""
    token: Optional[str] = Field(None)

    class Config:
        populate_by_name = True
