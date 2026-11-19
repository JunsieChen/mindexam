from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from .database import get_db
from .models import Account, CandidateProfile, Student
from .redis_client import redis_client


def get_current_admin(
    authorization: str | None = Header(default=None), db: Session = Depends(get_db)
) -> Account:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    token = authorization[7:]
    account_id = redis_client.get(f"admin:token:{token}")
    if not account_id:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    current = redis_client.get(f"admin:uid:{account_id}")
    if current != token:
        redis_client.delete(f"admin:token:{token}")
        raise HTTPException(status_code=401, detail="账号已在其他设备登录，请重新登录")
    account = db.get(Account, int(account_id))
    if not account:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    if account.status != "enabled":
        raise HTTPException(status_code=401, detail="当前账号已被停用，请联系管理员")
    return account


def get_current_candidate(
    authorization: str | None = Header(default=None), db: Session = Depends(get_db)
) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    token = authorization[7:]
    phone = redis_client.get(f"cand:token:{token}")
    if not phone:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    current = redis_client.get(f"cand:uid:{phone}")
    if current != token:
        redis_client.delete(f"cand:token:{token}")
        raise HTTPException(status_code=401, detail="账号已在其他设备登录，请重新登录")
    student = db.query(Student).filter(Student.phone == phone).first()
    profile = db.query(CandidateProfile).filter(CandidateProfile.phone == phone).first()
    return {"phone": phone, "student": student, "profile": profile}
