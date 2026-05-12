import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    nickname: Mapped[str | None] = mapped_column(String(50), default=None)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    is_translator: Mapped[bool] = mapped_column(Boolean, default=False)
    is_proofreader: Mapped[bool] = mapped_column(Boolean, default=False)
    is_timeliner: Mapped[bool] = mapped_column(Boolean, default=False)
    is_timeline_proofreader: Mapped[bool] = mapped_column(Boolean, default=False)
    is_publisher: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    created_tasks: Mapped[list["Task"]] = relationship(
        back_populates="creator", foreign_keys="Task.creator_id"
    )
    segment_comments: Mapped[list["SegmentComment"]] = relationship(back_populates="user")
    assigned_stages: Mapped[list["TaskStage"]] = relationship(
        back_populates="assignee", foreign_keys="TaskStage.assignee_id"
    )


class StageType(str, enum.Enum):
    TRANSLATION = "translation"
    PROOFREADING = "proofreading"
    CONSENSUS = "consensus"
    TIMING = "timing"
    TIMING_PROOFREADING = "timing_proofreading"
    PUBLISHING = "publishing"


class StageStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    TRANSLATING = "translating"
    PROOFREADING = "proofreading"
    CONSENSUS = "consensus"
    TIMING = "timing"
    TIMING_PROOFREADING = "timing_proofreading"
    COMPLETED = "completed"


class TaskType(str, enum.Enum):
    GENERIC = "generic"
    SCRIPT = "script"


class EventType(str, enum.Enum):
    DIALOG = "dialog"
    BANNER = "banner"
    MARKER = "marker"


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    task_type: Mapped[TaskType] = mapped_column(Enum(TaskType), default=TaskType.GENERIC)
    creator_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus), default=TaskStatus.PENDING
    )
    enable_proofreading: Mapped[bool] = mapped_column(Boolean, default=False)
    enable_consensus: Mapped[bool] = mapped_column(Boolean, default=False)
    enable_timing: Mapped[bool] = mapped_column(Boolean, default=False)
    enable_timing_proofreading: Mapped[bool] = mapped_column(Boolean, default=False)
    enable_publishing: Mapped[bool] = mapped_column(Boolean, default=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    creator: Mapped["User"] = relationship(
        back_populates="created_tasks", foreign_keys=[creator_id]
    )
    stages: Mapped[list["TaskStage"]] = relationship(
        back_populates="task", order_by="TaskStage.sort_order", cascade="all, delete-orphan"
    )
    segments: Mapped[list["TaskSegment"]] = relationship(
        back_populates="task", order_by="TaskSegment.segment_index", cascade="all, delete-orphan"
    )


class TaskSegment(Base):
    __tablename__ = "task_segments"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE")
    )
    segment_index: Mapped[int] = mapped_column(Integer)
    event_type: Mapped[str | None] = mapped_column(String(20), default=None)
    character_original: Mapped[str | None] = mapped_column(String(100), default=None)
    character_translated: Mapped[str | None] = mapped_column(String(100), default=None)
    close_window: Mapped[bool] = mapped_column(Boolean, default=False)
    source_text: Mapped[str] = mapped_column(Text)
    translated_text: Mapped[str | None] = mapped_column(Text, default=None)
    proofread_text: Mapped[str | None] = mapped_column(Text, default=None)
    consensus_text: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    task: Mapped["Task"] = relationship(back_populates="segments")
    comments: Mapped[list["SegmentComment"]] = relationship(
        back_populates="segment", order_by="SegmentComment.created_at", cascade="all, delete-orphan"
    )


class TaskStage(Base):
    __tablename__ = "task_stages"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE")
    )
    stage_type: Mapped[StageType] = mapped_column(Enum(StageType))
    status: Mapped[StageStatus] = mapped_column(
        Enum(StageStatus), default=StageStatus.PENDING
    )
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), default=None
    )
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    task: Mapped["Task"] = relationship(back_populates="stages")
    assignee: Mapped["User | None"] = relationship(
        back_populates="assigned_stages", foreign_keys=[assignee_id]
    )
    files: Mapped[list["StageFile"]] = relationship(
        back_populates="stage", order_by="StageFile.created_at", cascade="all, delete-orphan"
    )


class SegmentComment(Base):
    __tablename__ = "segment_comments"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    segment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("task_segments.id", ondelete="CASCADE")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    segment: Mapped["TaskSegment"] = relationship(back_populates="comments")
    user: Mapped["User"] = relationship(back_populates="segment_comments")


class StageFile(Base):
    __tablename__ = "stage_files"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    stage_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("task_stages.id", ondelete="CASCADE")
    )
    filename: Mapped[str] = mapped_column(String(255))
    file_path: Mapped[str] = mapped_column(String(500))
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    stage: Mapped["TaskStage"] = relationship(back_populates="files")
    uploader: Mapped["User"] = relationship(foreign_keys=[uploaded_by])
