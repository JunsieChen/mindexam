import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import Base, engine
from .routers import (
    accounts,
    auth,
    candidate,
    dashboard,
    dicts,
    exams,
    orgs,
    papers,
    questions,
    roles,
    students,
    syllabi,
    uploads,
)

app = FastAPI(title="考核平台 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_upload_dir = Path(settings.upload_dir)
try:
    (_upload_dir / "questions").mkdir(parents=True, exist_ok=True)
except OSError:
    # Serverless 只允许写 /tmp
    _upload_dir = Path("/tmp/uploads")
    (_upload_dir / "questions").mkdir(parents=True, exist_ok=True)
settings.upload_dir = str(_upload_dir)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

for module in (
    auth,
    dashboard,
    syllabi,
    questions,
    papers,
    exams,
    students,
    orgs,
    accounts,
    roles,
    dicts,
    uploads,
    candidate,
):
    app.include_router(module.router)


def init_db():
    Base.metadata.create_all(bind=engine)
    if os.getenv("SEED_ON_START", "0") == "1":
        try:
            from .seed import seed

            seed()
        except Exception:
            # 并发冷启动可能重复插入，忽略即可（seed 内部会先检查数据是否存在）
            pass


# Serverless 环境下 startup 事件不保证触发，这里在模块导入时兜底初始化
try:
    init_db()
except Exception:
    pass


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/api/health")
def health():
    return {"status": "ok"}
