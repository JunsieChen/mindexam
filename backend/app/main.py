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

Path(settings.upload_dir, "questions").mkdir(parents=True, exist_ok=True)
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


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


@app.get("/api/health")
def health():
    return {"status": "ok"}
