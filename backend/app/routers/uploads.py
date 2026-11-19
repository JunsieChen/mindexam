import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from ..config import settings
from ..deps import get_current_admin
from ..models import Account

router = APIRouter(prefix="/api/admin/upload", tags=["upload"])

ALLOWED = {".jpg", ".jpeg", ".png"}
MAX_SIZE = 5 * 1024 * 1024


@router.post("")
async def upload_image(file: UploadFile = File(...), _: Account = Depends(get_current_admin)):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(status_code=400, detail="仅支持 jpg/png 格式")
    content = await file.read()
    if len(content) > MAX_SIZE:
        raise HTTPException(status_code=400, detail="单张图片不能超过5MB")
    folder = Path(settings.upload_dir) / "questions"
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}{'.jpg' if suffix == '.jpeg' else suffix}"
    (folder / name).write_bytes(content)
    return {"url": f"/uploads/questions/{name}"}
