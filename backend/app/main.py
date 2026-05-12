from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.api import auth, tasks, users
from app.ws import router as ws_router
from app.database import Base, async_session, engine
from app.models import User
from app.security import hash_password


async def _seed_admin():
    async with async_session() as db:
        # Super admin — all roles
        result = await db.execute(select(User).where(User.username == "admin"))
        if result.scalars().first() is None:
            db.add(User(
                username="admin",
                nickname="系统管理员",
                email="admin@local",
                password_hash=hash_password("admin"),
                is_admin=True,
                is_translator=True,
                is_proofreader=True,
                is_timeliner=True,
                is_timeline_proofreader=True,
                is_publisher=True,
            ))

        # Translation admin
        result = await db.execute(select(User).where(User.username == "trans_admin"))
        if result.scalars().first() is None:
            db.add(User(
                username="trans_admin",
                nickname="翻译管理员",
                email="trans_admin@local",
                password_hash=hash_password("admin"),
                is_admin=True,
                is_translator=True,
                is_proofreader=False,
                is_timeliner=False,
                is_timeline_proofreader=False,
                is_publisher=False,
            ))

        # Proofreading admin
        result = await db.execute(select(User).where(User.username == "proof_admin"))
        if result.scalars().first() is None:
            db.add(User(
                username="proof_admin",
                nickname="校对管理员",
                email="proof_admin@local",
                password_hash=hash_password("admin"),
                is_admin=True,
                is_translator=True,
                is_proofreader=True,
                is_timeliner=False,
                is_timeline_proofreader=False,
                is_publisher=False,
            ))

        # Publisher admin
        result = await db.execute(select(User).where(User.username == "pub_admin"))
        if result.scalars().first() is None:
            db.add(User(
                username="pub_admin",
                nickname="发布管理员",
                email="pub_admin@local",
                password_hash=hash_password("admin"),
                is_admin=True,
                is_translator=False,
                is_proofreader=False,
                is_timeliner=False,
                is_timeline_proofreader=False,
                is_publisher=True,
            ))

        # Timing admin
        result = await db.execute(select(User).where(User.username == "timing_admin"))
        if result.scalars().first() is None:
            db.add(User(
                username="timing_admin",
                nickname="时轴管理员",
                email="timing_admin@local",
                password_hash=hash_password("admin"),
                is_admin=True,
                is_translator=False,
                is_proofreader=False,
                is_timeliner=True,
                is_timeline_proofreader=False,
                is_publisher=False,
            ))

        # Timing proofreading admin
        result = await db.execute(select(User).where(User.username == "timing_proof_admin"))
        if result.scalars().first() is None:
            db.add(User(
                username="timing_proof_admin",
                nickname="轴校管理员",
                email="timing_proof_admin@local",
                password_hash=hash_password("admin"),
                is_admin=True,
                is_translator=False,
                is_proofreader=False,
                is_timeliner=True,
                is_timeline_proofreader=True,
                is_publisher=False,
            ))

        await db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await _seed_admin()
    yield
    await engine.dispose()


app = FastAPI(
    title="Subtitle Workstation",
    description="Subtitle group collaborative translation platform",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(tasks.router, prefix="/api/v1")
app.include_router(ws_router, prefix="/ws/v1/tasks")


@app.get("/health")
async def health():
    return {"status": "ok"}
