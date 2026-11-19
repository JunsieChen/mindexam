import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_admin
from ..models import Account, Role
from ..redis_client import redis_client
from ..security import hash_password
from ..utils.common import fmt, paginate

router = APIRouter(prefix="/api/admin/accounts", tags=["accounts"])

INITIAL_PASSWORD = "12345678"
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{6,20}$")


class AccountBody(BaseModel):
    username: str
    name: str
    role_id: int | None = None
    status: str = "enabled"


class AccountUpdate(BaseModel):
    name: str
    role_id: int | None = None
    status: str = "enabled"


class StatusBody(BaseModel):
    status: str


def kick(account_id: int):
    token = redis_client.get(f"admin:uid:{account_id}")
    if token:
        redis_client.delete(f"admin:token:{token}")
        redis_client.delete(f"admin:uid:{account_id}")


def row(a: Account) -> dict:
    return {
        "id": a.id,
        "username": a.username,
        "name": a.name,
        "role_id": a.role_id,
        "role_name": a.role.name if a.role else "",
        "role_status": a.role.status if a.role else "",
        "status": a.status,
        "created_at": fmt(a.created_at),
    }


@router.get("")
def list_accounts(
    keyword: str = "",
    role_id: int | None = None,
    status: str = "",
    page: int = 1,
    page_size: int = 10,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    query = db.query(Account)
    if keyword.strip():
        kw = keyword.strip()
        query = query.filter((Account.name.like(f"%{kw}%")) | (Account.username.like(f"%{kw}%")))
    if role_id:
        query = query.filter(Account.role_id == role_id)
    if status:
        query = query.filter(Account.status == status)
    query = query.order_by(Account.created_at.desc(), Account.id.desc())
    result = paginate(query, page, page_size)
    return {
        "items": [row(a) for a in result["items"]],
        "total": result["total"],
        "page": page,
        "page_size": page_size,
    }


@router.post("")
def create_account(
    body: AccountBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    username = body.username.strip()
    if not USERNAME_RE.match(username):
        raise HTTPException(status_code=400, detail="账号需为6-20位字母、数字或下划线")
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入姓名")
    if len(name) > 20:
        raise HTTPException(status_code=400, detail="姓名不能超过20个字符")
    if db.query(Account).filter(Account.username == username).first():
        raise HTTPException(status_code=400, detail="登录账号已存在")
    if not body.role_id or not db.get(Role, body.role_id):
        raise HTTPException(status_code=400, detail="请选择角色")
    a = Account(
        username=username,
        name=name,
        role_id=body.role_id,
        status=body.status,
        password_hash=hash_password(INITIAL_PASSWORD),
    )
    db.add(a)
    db.commit()
    return {"message": f"账号创建成功，初始密码为 {INITIAL_PASSWORD}", "id": a.id}


@router.put("/{account_id}")
def update_account(
    account_id: int,
    body: AccountUpdate,
    db: Session = Depends(get_db),
    current: Account = Depends(get_current_admin),
):
    a = db.get(Account, account_id)
    if not a:
        raise HTTPException(status_code=404, detail="账号不存在")
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入姓名")
    if len(name) > 20:
        raise HTTPException(status_code=400, detail="姓名不能超过20个字符")
    if not body.role_id or not db.get(Role, body.role_id):
        raise HTTPException(status_code=400, detail="请选择角色")
    if a.id == current.id and body.status != "enabled":
        raise HTTPException(status_code=400, detail="不能停用当前登录账号")
    changed = (a.role_id != body.role_id) or (a.status != body.status)
    a.name = name
    a.role_id = body.role_id
    a.status = body.status
    db.commit()
    if changed:
        kick(a.id)
    return {"message": "操作成功"}


@router.post("/{account_id}/status")
def set_status(
    account_id: int,
    body: StatusBody,
    db: Session = Depends(get_db),
    current: Account = Depends(get_current_admin),
):
    a = db.get(Account, account_id)
    if not a:
        raise HTTPException(status_code=404, detail="账号不存在")
    if body.status not in ("enabled", "disabled"):
        raise HTTPException(status_code=400, detail="状态不合法")
    if a.id == current.id and body.status == "disabled":
        raise HTTPException(status_code=400, detail="不能停用当前登录账号")
    a.status = body.status
    db.commit()
    kick(a.id)
    return {"message": "操作成功"}


@router.post("/{account_id}/reset-password")
def reset_password(
    account_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    a = db.get(Account, account_id)
    if not a:
        raise HTTPException(status_code=404, detail="账号不存在")
    a.password_hash = hash_password(INITIAL_PASSWORD)
    db.commit()
    kick(a.id)
    return {"message": f"密码已重置为 {INITIAL_PASSWORD}"}


@router.post("/{account_id}/kick")
def force_logout(
    account_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    a = db.get(Account, account_id)
    if not a:
        raise HTTPException(status_code=404, detail="账号不存在")
    kick(a.id)
    return {"message": "该账号当前会话已强制下线"}


@router.delete("/{account_id}")
def delete_account(
    account_id: int,
    db: Session = Depends(get_db),
    current: Account = Depends(get_current_admin),
):
    a = db.get(Account, account_id)
    if not a:
        raise HTTPException(status_code=404, detail="账号不存在")
    if a.id == current.id:
        raise HTTPException(status_code=400, detail="不能删除当前登录账号")
    kick(a.id)
    db.delete(a)
    db.commit()
    return {"message": "删除成功"}
