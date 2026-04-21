from pydantic import BaseModel, field_validator
from typing import Optional, List
from datetime import datetime
import json


# User schemas
class UserBase(BaseModel):
    username: str
    display_name: Optional[str] = None


class UserCreate(UserBase):
    password: str
    is_admin: bool = False  # 是否管理员
    allowed_dirs: Optional[List[str]] = None  # 允许访问的目录


class UserUpdate(BaseModel):
    display_name: Optional[str] = None
    is_admin: Optional[bool] = None
    allowed_dirs: Optional[List[str]] = None
    is_active: Optional[bool] = None


class PasswordChange(BaseModel):
    old_password: str
    new_password: str


class User(UserBase):
    id: int
    is_active: bool
    is_admin: bool = False
    allowed_dirs: Optional[List[str]] = None
    created_at: datetime

    class Config:
        from_attributes = True

    @field_validator('allowed_dirs', mode='before')
    @classmethod
    def parse_allowed_dirs(cls, value):
        """将数据库中的 JSON 字符串解析为列表"""
        if value is None:
            return None
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            try:
                return json.loads(value)
            except (json.JSONDecodeError, Exception):
                return None
        return None


# Session schemas
class SessionBase(BaseModel):
    title: Optional[str] = "新会话"


class SessionCreate(SessionBase):
    user_id: int


class SessionCreateRequest(SessionBase):
    pass


class Session(SessionBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class SessionWithMessages(Session):
    messages: List["Message"] = []


# Message schemas
class MessageBase(BaseModel):
    role: str
    content: str
    source_files: Optional[List[str]] = None


class MessageCreate(MessageBase):
    session_id: int


class Message(MessageBase):
    id: int
    session_id: int
    created_at: datetime

    class Config:
        from_attributes = True

    @field_validator('source_files', mode='before')
    @classmethod
    def parse_source_files(cls, value):
        """将数据库中的 JSON 字符串解析为列表"""
        if value is None:
            return None
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            try:
                return json.loads(value)
            except (json.JSONDecodeError, Exception):
                return None
        return None


# Chat request/response
class ChatRequest(BaseModel):
    session_id: int
    message: str


class ChatResponse(BaseModel):
    message: Message
    session: Session


# Token schemas
class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None


# Login schemas
class LoginRequest(BaseModel):
    username: str
    password: str
