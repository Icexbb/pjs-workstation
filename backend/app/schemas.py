import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


# ─── Auth ───────────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefresh(BaseModel):
    refresh_token: str


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str


# ─── User ───────────────────────────────────────────────

class UserOut(BaseModel):
    id: uuid.UUID
    username: str
    nickname: Optional[str] = None
    email: str
    is_admin: bool
    is_translator: bool
    is_proofreader: bool
    is_timeliner: bool
    is_timeline_proofreader: bool
    is_publisher: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserUpdateRoles(BaseModel):
    is_admin: Optional[bool] = None
    is_translator: Optional[bool] = None
    is_proofreader: Optional[bool] = None
    is_timeliner: Optional[bool] = None
    is_timeline_proofreader: Optional[bool] = None
    is_publisher: Optional[bool] = None


class ProfileUpdate(BaseModel):
    nickname: Optional[str] = None


# ─── Stage File ─────────────────────────────────────────

class StageFileOut(BaseModel):
    id: uuid.UUID
    stage_id: uuid.UUID
    filename: str
    uploaded_by: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Stage ──────────────────────────────────────────────

class StageOut(BaseModel):
    id: uuid.UUID
    stage_type: str
    status: str
    assignee_id: Optional[uuid.UUID] = None
    assignee: Optional[UserOut] = None
    sort_order: int
    created_at: datetime
    updated_at: datetime
    files: list[StageFileOut] = []

    model_config = {"from_attributes": True}


# ─── Segment Comment ────────────────────────────────────

class SegmentCommentOut(BaseModel):
    id: uuid.UUID
    segment_id: uuid.UUID
    user_id: uuid.UUID
    user: Optional[UserOut] = None
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SegmentCommentCreate(BaseModel):
    content: str


# ─── Segment ────────────────────────────────────────────

class SegmentOut(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    segment_index: int
    event_type: Optional[str] = None
    character_original: Optional[str] = None
    character_translated: Optional[str] = None
    close_window: bool = False
    source_text: str
    translated_text: Optional[str] = None
    proofread_text: Optional[str] = None
    consensus_text: Optional[str] = None
    created_at: datetime
    comments: list[SegmentCommentOut] = []

    model_config = {"from_attributes": True}


class SegmentTranslate(BaseModel):
    translated_text: str
    character_translated: Optional[str] = None


class SegmentProofread(BaseModel):
    proofread_text: str


class SegmentConsensus(BaseModel):
    consensus_text: str


# ─── Task ───────────────────────────────────────────────

class TaskOut(BaseModel):
    id: uuid.UUID
    title: str
    description: Optional[str] = None
    task_type: str
    creator_id: uuid.UUID
    creator: Optional[UserOut] = None
    status: str
    enable_proofreading: bool
    enable_consensus: bool
    enable_timing: bool
    enable_timing_proofreading: bool
    enable_publishing: bool
    is_deleted: bool = False
    deleted_at: Optional[datetime] = None
    stages: list[StageOut] = []
    segments: list[SegmentOut] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskListItem(BaseModel):
    id: uuid.UUID
    title: str
    description: Optional[str] = None
    task_type: str
    creator_id: uuid.UUID
    creator: Optional[UserOut] = None
    status: str
    enable_proofreading: bool
    enable_consensus: bool
    enable_timing: bool
    enable_timing_proofreading: bool
    enable_publishing: bool
    is_deleted: bool = False
    deleted_at: Optional[datetime] = None
    stages: list[StageOut] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    task_type: str = "generic"
    segments_text: str = ""
    script_json: Optional[str] = None
    enable_proofreading: bool = False
    enable_consensus: bool = False
    enable_timing: bool = False
    enable_timing_proofreading: bool = False
    enable_publishing: bool = False
    translator_id: Optional[uuid.UUID] = None
    proofreader_id: Optional[uuid.UUID] = None
    timeliner_id: Optional[uuid.UUID] = None
    timeline_proofreader_id: Optional[uuid.UUID] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None


# ─── Stage Actions ──────────────────────────────────────

class StageAssign(BaseModel):
    assignee_id: uuid.UUID
