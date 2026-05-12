import os
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.deps import get_current_user
from app.models import (
    EventType,
    SegmentComment,
    StageFile,
    StageStatus,
    StageType,
    Task,
    TaskSegment,
    TaskStage,
    TaskStatus,
    TaskType,
    User,
)
from app.schemas import (
    SegmentCommentCreate,
    SegmentCommentOut,
    SegmentConsensus,
    SegmentOut,
    SegmentProofread,
    SegmentTranslate,
    StageAssign,
    TaskCreate,
    TaskListItem,
    TaskOut,
    TaskUpdate,
)
from app.script_parser import export_translation_txt, parse_game_script, parse_translation_txt

router = APIRouter(prefix="/tasks", tags=["tasks"])


async def _advance_next_stage(task: Task, completed: StageType):
    """After completing a stage, advance the next assigned PENDING stage to IN_PROGRESS."""
    pipeline = [
        StageType.TRANSLATION, StageType.PROOFREADING, StageType.CONSENSUS,
        StageType.TIMING, StageType.TIMING_PROOFREADING, StageType.PUBLISHING,
    ]
    try:
        idx = pipeline.index(completed)
    except ValueError:
        return
    stage_map = {s.stage_type: s for s in task.stages}
    for next_type in pipeline[idx + 1:]:
        ns = stage_map.get(next_type)
        if ns is None:
            continue
        if ns.status in (StageStatus.COMPLETED, StageStatus.SKIPPED):
            continue
        if ns.status == StageStatus.PENDING:
            if ns.assignee_id is not None:
                ns.status = StageStatus.IN_PROGRESS
            return  # stop regardless — either advanced or waiting for assignee
        if ns.status == StageStatus.IN_PROGRESS:
            return


def _task_to_status(task: Task) -> TaskStatus:
    stage_map = {s.stage_type: s for s in task.stages}

    def is_completed(st: StageType | None) -> bool:
        if st is None:
            return True
        s = stage_map.get(st)
        if not s:
            return True
        return s.status in (StageStatus.COMPLETED, StageStatus.SKIPPED)

    def is_in_progress(st: StageType) -> bool:
        s = stage_map.get(st)
        return s is not None and s.status == StageStatus.IN_PROGRESS

    # Sequential pipeline: 翻译 → 校对 → 合意 → 时轴 → 轴校 → 发布
    if is_in_progress(StageType.TRANSLATION):
        return TaskStatus.TRANSLATING
    if not is_completed(StageType.TRANSLATION):
        return TaskStatus.PENDING

    if is_in_progress(StageType.PROOFREADING):
        return TaskStatus.PROOFREADING
    if not is_completed(StageType.PROOFREADING):
        return TaskStatus.PROOFREADING

    if is_in_progress(StageType.CONSENSUS):
        return TaskStatus.CONSENSUS
    if not is_completed(StageType.CONSENSUS):
        return TaskStatus.CONSENSUS

    if is_in_progress(StageType.TIMING):
        return TaskStatus.TIMING
    if not is_completed(StageType.TIMING):
        return TaskStatus.TIMING

    if is_in_progress(StageType.TIMING_PROOFREADING):
        return TaskStatus.TIMING_PROOFREADING
    if not is_completed(StageType.TIMING_PROOFREADING):
        return TaskStatus.TIMING_PROOFREADING

    return TaskStatus.COMPLETED


async def _sync_task_status(task: Task, db: AsyncSession):
    task.status = _task_to_status(task)
    await db.flush()


async def _build_stages(task: Task, data: TaskCreate, db: AsyncSession):
    sort = 0
    if data.translator_id:
        trans_status = StageStatus.IN_PROGRESS
    else:
        trans_status = StageStatus.PENDING
    db.add(TaskStage(task_id=task.id, stage_type=StageType.TRANSLATION, status=trans_status, assignee_id=data.translator_id, sort_order=sort))
    sort += 1

    if data.enable_proofreading:
        db.add(TaskStage(task_id=task.id, stage_type=StageType.PROOFREADING, status=StageStatus.PENDING, assignee_id=data.proofreader_id, sort_order=sort))
        sort += 1

    if data.enable_consensus:
        db.add(TaskStage(task_id=task.id, stage_type=StageType.CONSENSUS, status=StageStatus.PENDING, sort_order=sort))
        sort += 1

    if data.enable_timing:
        db.add(TaskStage(task_id=task.id, stage_type=StageType.TIMING, status=StageStatus.PENDING, assignee_id=data.timeliner_id, sort_order=sort))
        sort += 1

    if data.enable_timing_proofreading:
        db.add(TaskStage(task_id=task.id, stage_type=StageType.TIMING_PROOFREADING, status=StageStatus.PENDING, assignee_id=data.timeline_proofreader_id, sort_order=sort))
        sort += 1

    if data.enable_publishing:
        db.add(
            TaskStage(
                task_id=task.id,
                stage_type=StageType.PUBLISHING,
                status=StageStatus.PENDING,
                assignee_id=None,
                sort_order=5,
            )
        )
    await db.flush()


async def _build_segments(task: Task, segments_text: str, db: AsyncSession):
    lines = [line.strip() for line in segments_text.split("\n") if line.strip()]
    for i, line in enumerate(lines):
        db.add(
            TaskSegment(
                task_id=task.id,
                segment_index=i,
                source_text=line,
            )
        )
    await db.flush()


def _task_list_options():
    return [
        selectinload(Task.creator),
        selectinload(Task.stages).options(
            selectinload(TaskStage.assignee),
            selectinload(TaskStage.files),
        ),
    ]


async def _refresh_task(task: Task, db: AsyncSession) -> Task:
    stmt = select(Task).options(*_task_detail_options()).where(Task.id == task.id)
    result = await db.execute(stmt)
    return result.scalars().unique().one()


def _task_detail_options():
    return _task_list_options() + [
        selectinload(Task.segments).selectinload(TaskSegment.comments).selectinload(SegmentComment.user),
    ]


# ─── CRUD ───────────────────────────────────────────────

@router.get("/", response_model=list[TaskListItem])
async def list_tasks(
    status_filter: str | None = None,
    include_deleted: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Task).options(*_task_list_options())
    if not include_deleted:
        stmt = stmt.where(Task.is_deleted == False)
    stmt = stmt.order_by(Task.updated_at.desc())
    result = await db.execute(stmt)
    tasks = list(result.scalars().unique())
    if status_filter:
        tasks = [t for t in tasks if t.status.value == status_filter]
    return tasks


@router.post("/", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
    data: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task_type = TaskType(data.task_type)
    task = Task(
        title=data.title,
        description=data.description,
        task_type=task_type,
        creator_id=current_user.id,
        enable_proofreading=data.enable_proofreading,
        enable_consensus=data.enable_consensus,
        enable_timing=data.enable_timing,
        enable_timing_proofreading=data.enable_timing_proofreading,
        enable_publishing=data.enable_publishing,
    )
    db.add(task)
    await db.flush()
    await _build_stages(task, data, db)

    if task_type == TaskType.SCRIPT and data.script_json:
        if not data.script_json.strip():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="script_json is required for script task type")
        segments = parse_game_script(data.script_json)
        for i, seg in enumerate(segments):
            db.add(
                TaskSegment(
                    task_id=task.id,
                    segment_index=i,
                    event_type=seg.event_type,
                    character_original=seg.character_original,
                    source_text=seg.source_text,
                    close_window=seg.close_window,
                )
            )
    else:
        await _build_segments(task, data.segments_text, db)

    await db.refresh(task, attribute_names=["stages"])
    await _sync_task_status(task, db)
    await db.commit()

    stmt = select(Task).options(*_task_detail_options()).where(Task.id == task.id)
    result = await db.execute(stmt)
    return result.scalars().unique().one()


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Task).options(*_task_detail_options()).where(Task.id == task_id)
    result = await db.execute(stmt)
    task = result.scalars().unique().one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return task


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: uuid.UUID,
    data: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Task).options(*_task_detail_options()).where(Task.id == task_id)
    result = await db.execute(stmt)
    task = result.scalars().unique().one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    if task.creator_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)
    await db.commit()
    task = await _refresh_task(task, db)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    if task.creator_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    task.is_deleted = True
    task.deleted_at = func.now()
    await db.commit()

    from app.ws import broadcast_task_deleted
    await broadcast_task_deleted(task_id)


@router.post("/{task_id}/restore", response_model=TaskOut)
async def restore_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not current_user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    task.is_deleted = False
    task.deleted_at = None
    await db.commit()
    task = await _refresh_task(task, db)
    stmt = select(Task).options(*_task_detail_options()).where(Task.id == task_id)
    result = await db.execute(stmt)
    return result.scalars().unique().one()


@router.delete("/{task_id}/permanent", status_code=status.HTTP_204_NO_CONTENT)
async def permanent_delete_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not current_user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    await db.delete(task)
    await db.commit()


# ─── Segments ───────────────────────────────────────────

@router.get("/{task_id}/segments", response_model=list[SegmentOut])
async def list_segments(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = (
        select(TaskSegment)
        .options(
            selectinload(TaskSegment.comments).selectinload(SegmentComment.user)
        )
        .where(TaskSegment.task_id == task_id)
        .order_by(TaskSegment.segment_index)
    )
    result = await db.execute(stmt)
    return result.scalars().unique().all()


@router.put("/{task_id}/segments/{segment_id}/translate", response_model=SegmentOut)
async def update_segment_translation(
    task_id: uuid.UUID,
    segment_id: uuid.UUID,
    data: SegmentTranslate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _check_stage_assignee(db, task_id, StageType.TRANSLATION, current_user)
    segment = await _get_segment(db, task_id, segment_id)
    segment.translated_text = data.translated_text
    if data.character_translated is not None:
        segment.character_translated = data.character_translated
    await db.commit()
    await db.refresh(segment)
    return segment


@router.put("/{task_id}/segments/{segment_id}/proofread", response_model=SegmentOut)
async def update_segment_proofread(
    task_id: uuid.UUID,
    segment_id: uuid.UUID,
    data: SegmentProofread,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _check_stage_assignee(db, task_id, StageType.PROOFREADING, current_user)
    segment = await _get_segment(db, task_id, segment_id)
    segment.proofread_text = data.proofread_text
    await db.commit()
    await db.refresh(segment)
    return segment


@router.put("/{task_id}/segments/{segment_id}/consensus", response_model=SegmentOut)
async def update_segment_consensus(
    task_id: uuid.UUID,
    segment_id: uuid.UUID,
    data: SegmentConsensus,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _check_stage_assignee(db, task_id, StageType.CONSENSUS, current_user)
    segment = await _get_segment(db, task_id, segment_id)
    segment.consensus_text = data.consensus_text
    await db.commit()
    await db.refresh(segment)
    return segment


@router.get("/{task_id}/segments/{segment_id}/comments", response_model=list[SegmentCommentOut])
async def list_segment_comments(
    task_id: uuid.UUID,
    segment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_segment(db, task_id, segment_id)
    result = await db.execute(
        select(SegmentComment)
        .options(selectinload(SegmentComment.user))
        .where(SegmentComment.segment_id == segment_id)
        .order_by(SegmentComment.created_at)
    )
    return result.scalars().all()


@router.post("/{task_id}/segments/{segment_id}/comments", response_model=SegmentCommentOut, status_code=status.HTTP_201_CREATED)
async def add_segment_comment(
    task_id: uuid.UUID,
    segment_id: uuid.UUID,
    data: SegmentCommentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_segment(db, task_id, segment_id)
    comment = SegmentComment(
        segment_id=segment_id,
        user_id=current_user.id,
        content=data.content,
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    result = await db.execute(
        select(SegmentComment)
        .options(selectinload(SegmentComment.user))
        .where(SegmentComment.id == comment.id)
    )

    # Notify WebSocket clients
    from app.ws import broadcast_comment_added
    await broadcast_comment_added(task_id, segment_id)

    return result.scalars().one()


@router.delete("/{task_id}/segments/{segment_id}/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_segment_comment(
    task_id: uuid.UUID,
    segment_id: uuid.UUID,
    comment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_segment(db, task_id, segment_id)
    comment = await db.get(SegmentComment, comment_id)
    if not comment or str(comment.segment_id) != str(segment_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    if comment.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    await db.delete(comment)
    await db.commit()


# ─── Stage claiming ─────────────────────────────────────

_STAGE_ROLE_ATTR: dict[StageType, str] = {
    StageType.TRANSLATION: "is_translator",
    StageType.PROOFREADING: "is_proofreader",
    StageType.TIMING: "is_timeliner",
    StageType.TIMING_PROOFREADING: "is_timeline_proofreader",
    StageType.CONSENSUS: "is_translator",
    StageType.PUBLISHING: "is_admin",
}


def _can_manage_stage(user: User, stage_type: StageType, task_creator_id: uuid.UUID) -> bool:
    """Check if user can manage (assign/unclaim/transfer) a stage.
    Creator can always manage. Admin needs matching job role."""
    if task_creator_id == user.id:
        return True
    if not user.is_admin:
        return False
    attr = _STAGE_ROLE_ATTR.get(stage_type)
    if attr is None:
        return False
    return getattr(user, attr, False)


@router.post("/{task_id}/stages/{stage_type}/claim", response_model=TaskOut)
async def claim_stage(
    task_id: uuid.UUID,
    stage_type: StageType,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Task).options(*_task_detail_options()).where(Task.id == task_id)
    result = await db.execute(stmt)
    task = result.scalars().unique().one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    if stage_type == StageType.TRANSLATION and not current_user.is_translator:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not a translator")

    if stage_type == StageType.TIMING and not current_user.is_timeliner:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not a timeliner")

    if stage_type == StageType.TIMING_PROOFREADING and not current_user.is_timeline_proofreader:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not a timeline proofreader")

    stage = next((s for s in task.stages if s.stage_type == stage_type), None)
    if not stage:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Stage not enabled")

    if stage.status != StageStatus.PENDING:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Stage not available")

    if stage_type == StageType.CONSENSUS:
        prev_stage = next((s for s in task.stages if s.stage_type == StageType.PROOFREADING), None)
        if prev_stage and prev_stage.status != StageStatus.COMPLETED:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Previous stage must be completed")

    if stage_type == StageType.PROOFREADING:
        trans_stage = next(s for s in task.stages if s.stage_type == StageType.TRANSLATION)
        if trans_stage.assignee_id == current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Translator cannot be the proofreader")

    if stage_type == StageType.TIMING_PROOFREADING:
        timing_stage = next(s for s in task.stages if s.stage_type == StageType.TIMING)
        if timing_stage.assignee_id == current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Timeliner cannot be the timeline proofreader")

    if stage_type == StageType.CONSENSUS:
        trans_stage = next(s for s in task.stages if s.stage_type == StageType.TRANSLATION)
        if trans_stage.assignee_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only original translator can claim consensus")

    if stage_type == StageType.PUBLISHING:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Publishing stage cannot be claimed")

    if stage.assignee_id is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Stage already claimed")

    stage.assignee_id = current_user.id
    if stage_type == StageType.TRANSLATION:
        stage.status = StageStatus.IN_PROGRESS
    await _sync_task_status(task, db)
    await db.commit()
    task = await _refresh_task(task, db)
    return task


@router.post("/{task_id}/stages/{stage_type}/submit", response_model=TaskOut)
async def submit_stage(
    task_id: uuid.UUID,
    stage_type: StageType,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Task).options(*_task_detail_options()).where(Task.id == task_id)
    result = await db.execute(stmt)
    task = result.scalars().unique().one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    stage = next((s for s in task.stages if s.stage_type == stage_type), None)
    if not stage:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST)

    # Publishing: creator or admin can submit, bypassing assignee check
    if stage_type == StageType.PUBLISHING:
        if not current_user.is_admin and task.creator_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only creator or admin can complete publishing")
        stage.status = StageStatus.COMPLETED
        await _sync_task_status(task, db)
        await db.commit()
        task = await _refresh_task(task, db)
        return task

    if stage.assignee_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not assigned to this stage")
    if stage.status != StageStatus.IN_PROGRESS:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Stage not in progress")

    stage.status = StageStatus.COMPLETED

    # Auto-assign consensus to translator when proofreading completes
    if stage_type == StageType.PROOFREADING and task.enable_consensus:
        trans_stage = next(s for s in task.stages if s.stage_type == StageType.TRANSLATION)
        consensus_stage = next(s for s in task.stages if s.stage_type == StageType.CONSENSUS)
        if not consensus_stage.assignee_id:
            consensus_stage.assignee_id = trans_stage.assignee_id

    await _advance_next_stage(task, stage_type)
    await _sync_task_status(task, db)
    await db.commit()
    task = await _refresh_task(task, db)
    return task


@router.post("/{task_id}/stages/{stage_type}/assign", response_model=TaskOut)
async def assign_stage(
    task_id: uuid.UUID,
    stage_type: StageType,
    data: StageAssign,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Task).options(*_task_detail_options()).where(Task.id == task_id)
    result = await db.execute(stmt)
    task = result.scalars().unique().one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    if not _can_manage_stage(current_user, stage_type, task.creator_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot manage this stage")

    stage = next((s for s in task.stages if s.stage_type == stage_type), None)
    if not stage:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST)

    if stage_type == StageType.PUBLISHING:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Publishing stage cannot be assigned")

    assignee = await db.get(User, data.assignee_id)
    if not assignee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignee not found")

    # Enforce same rules as claim
    if stage_type == StageType.TRANSLATION and not assignee.is_translator:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Assignee is not a translator")
    if stage_type == StageType.PROOFREADING and not assignee.is_proofreader:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Assignee is not a proofreader")
    if stage_type == StageType.TIMING and not assignee.is_timeliner:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Assignee is not a timeliner")
    if stage_type == StageType.TIMING_PROOFREADING and not assignee.is_timeline_proofreader:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Assignee is not a timeline proofreader")
    if stage_type == StageType.PROOFREADING:
        trans_stage = next(s for s in task.stages if s.stage_type == StageType.TRANSLATION)
        if trans_stage.assignee_id == data.assignee_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Translator cannot be the proofreader")
    if stage_type == StageType.CONSENSUS:
        trans_stage = next(s for s in task.stages if s.stage_type == StageType.TRANSLATION)
        if trans_stage.assignee_id != data.assignee_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only original translator can be assigned to consensus")

    stage.assignee_id = data.assignee_id
    await _sync_task_status(task, db)
    await db.commit()
    task = await _refresh_task(task, db)
    return task


@router.post("/{task_id}/stages/{stage_type}/unclaim", response_model=TaskOut)
async def unclaim_stage(
    task_id: uuid.UUID,
    stage_type: StageType,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Task).options(*_task_detail_options()).where(Task.id == task_id)
    result = await db.execute(stmt)
    task = result.scalars().unique().one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    stage = next((s for s in task.stages if s.stage_type == stage_type), None)
    if not stage:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST)

    if stage_type == StageType.PUBLISHING:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Publishing stage cannot be unclaimed")

    if stage.assignee_id != current_user.id and not _can_manage_stage(current_user, stage_type, task.creator_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not assigned to this stage")

    stage.assignee_id = None
    stage.status = StageStatus.PENDING
    await _sync_task_status(task, db)
    await db.commit()
    task = await _refresh_task(task, db)
    return task


@router.post("/{task_id}/stages/{stage_type}/transfer", response_model=TaskOut)
async def transfer_stage(
    task_id: uuid.UUID,
    stage_type: StageType,
    data: StageAssign,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Task).options(*_task_detail_options()).where(Task.id == task_id)
    result = await db.execute(stmt)
    task = result.scalars().unique().one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    # Only the current assignee (or admin/creator) can transfer
    stage = next((s for s in task.stages if s.stage_type == stage_type), None)
    if not stage:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST)

    if stage_type == StageType.PUBLISHING:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Publishing stage cannot be transferred")

    if stage.assignee_id != current_user.id and not _can_manage_stage(current_user, stage_type, task.creator_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the assignee can transfer this stage")

    assignee = await db.get(User, data.assignee_id)
    if not assignee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignee not found")

    # Enforce same rules as claim
    if stage_type == StageType.TRANSLATION and not assignee.is_translator:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Assignee is not a translator")
    if stage_type == StageType.PROOFREADING and not assignee.is_proofreader:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Assignee is not a proofreader")
    if stage_type == StageType.TIMING and not assignee.is_timeliner:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Assignee is not a timeliner")
    if stage_type == StageType.TIMING_PROOFREADING and not assignee.is_timeline_proofreader:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Assignee is not a timeline proofreader")
    if stage_type == StageType.PROOFREADING:
        trans_stage = next(s for s in task.stages if s.stage_type == StageType.TRANSLATION)
        if trans_stage.assignee_id == data.assignee_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Translator cannot be the proofreader")
    if stage_type == StageType.TIMING_PROOFREADING:
        timing_stage = next(s for s in task.stages if s.stage_type == StageType.TIMING)
        if timing_stage.assignee_id == data.assignee_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Timeliner cannot be the timeline proofreader")
    if stage_type == StageType.CONSENSUS:
        trans_stage = next(s for s in task.stages if s.stage_type == StageType.TRANSLATION)
        if trans_stage.assignee_id != data.assignee_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only original translator can be assigned to consensus")

    stage.assignee_id = data.assignee_id
    await _sync_task_status(task, db)
    await db.commit()
    task = await _refresh_task(task, db)
    return task


# ─── Stage Files ─────────────────────────────────────────

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "uploads")

ALLOWED_TIMING_EXT = {".ass", ".srt", ".lrc", ".ssa", ".vtt", ".sub", ".sbv"}


@router.post("/{task_id}/stages/{stage_type}/upload")
async def upload_stage_file(
    task_id: uuid.UUID,
    stage_type: StageType,
    file: UploadFile,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if stage_type not in (StageType.TIMING, StageType.TIMING_PROOFREADING):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Files only allowed for timing stages")

    result = await db.execute(
        select(TaskStage).where(TaskStage.task_id == task_id, TaskStage.stage_type == stage_type)
    )
    stage = result.scalars().one_or_none()
    if not stage:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Stage not found")
    if stage.assignee_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not assigned to this stage")

    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_TIMING_EXT:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported file type: {ext}")

    stage_dir = os.path.join(UPLOAD_DIR, str(stage.id))
    os.makedirs(stage_dir, exist_ok=True)

    saved_name = f"{uuid.uuid4()}{ext}"
    saved_path = os.path.join(stage_dir, saved_name)

    content = await file.read()
    with open(saved_path, "wb") as f:
        f.write(content)

    sf = StageFile(
        stage_id=stage.id,
        filename=file.filename or saved_name,
        file_path=saved_path,
        uploaded_by=current_user.id,
    )
    db.add(sf)
    await db.commit()

    from app.schemas import StageFileOut
    return StageFileOut.model_validate(sf)


@router.get("/{task_id}/stages/{stage_type}/download/{file_id}")
async def download_stage_file(
    task_id: uuid.UUID,
    stage_type: StageType,
    file_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    sf = await db.get(StageFile, file_id)
    if not sf:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    # Verify stage belongs to this task
    stage = await db.get(TaskStage, sf.stage_id)
    if not stage or str(stage.task_id) != str(task_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    if not os.path.exists(sf.file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found on disk")

    return FileResponse(sf.file_path, filename=sf.filename)


# ─── Translation import/export (script type) ─────────────

@router.get("/{task_id}/translation/export")
async def export_translation(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(TaskSegment).where(
        TaskSegment.task_id == task_id
    ).order_by(TaskSegment.segment_index)
    result = await db.execute(stmt)
    segments = result.scalars().all()
    if not segments:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No segments found")

    seg_dicts = [
        {
            "event_type": s.event_type,
            "character_original": s.character_original,
            "character_translated": s.character_translated,
            "translated_text": s.translated_text,
        }
        for s in segments
    ]
    return {"text": export_translation_txt(seg_dicts)}


@router.post("/{task_id}/translation/import")
async def import_translation(
    task_id: uuid.UUID,
    body: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Import a translation TXT file (as reference or initial fill)."""
    txt = body.get("text", "")
    entries = parse_translation_txt(txt)

    stmt = select(TaskSegment).where(
        TaskSegment.task_id == task_id
    ).order_by(TaskSegment.segment_index)
    result = await db.execute(stmt)
    segments = result.scalars().all()

    count = 0
    for i, seg in enumerate(segments):
        if i >= len(entries):
            break
        if entries[i]["body"] and not seg.translated_text:
            seg.translated_text = entries[i]["body"]
            count += 1
        if entries[i]["character"] and not seg.character_translated:
            seg.character_translated = entries[i]["character"]
            count += 1

    await db.commit()
    return {"imported": count}


# ─── Helpers ─────────────────────────────────────────────
async def _get_segment(db: AsyncSession, task_id: uuid.UUID, segment_id: uuid.UUID) -> TaskSegment:
    stmt = (
        select(TaskSegment)
        .options(selectinload(TaskSegment.comments).selectinload(SegmentComment.user))
        .where(TaskSegment.id == segment_id, TaskSegment.task_id == task_id)
    )
    result = await db.execute(stmt)
    segment = result.scalars().unique().one_or_none()
    if not segment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Segment not found")
    return segment


async def _check_stage_assignee(db: AsyncSession, task_id: uuid.UUID, stage_type: StageType, user: User):
    result = await db.execute(
        select(TaskStage).where(TaskStage.task_id == task_id, TaskStage.stage_type == stage_type)
    )
    stage = result.scalars().one_or_none()
    if not stage:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Stage not found")
    if stage.assignee_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not assigned to this stage")
