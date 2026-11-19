import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_admin
from ..menus import filter_menus, first_menu
from ..models import Account
from ..redis_client import redis_client
from ..security import hash_password, new_token, verify_password

router = APIRouter(prefix="/api/admin/auth", tags=["admin-auth"])


class LoginBody(BaseModel):
    username: str
    password: str


class PasswordBody(BaseModel):
    old_password: str
    new_password: str


def build_user(db: Session, account: Account) -> dict:
    role = account.role
    perms = list(role.menu_perms or []) if role else []
    menus = filter_menus(perms)
    landing = first_menu(perms)
    return {
        "id": account.id,
        "username": account.username,
        "name": account.name,
        "role_id": account.role_id,
        "role_name": role.name if role else "",
        "menus": menus,
        "perms": perms,
        "landing_path": landing["path"] if landing else "",
        "landing_name": landing["name"] if landing else "",
    }


@router.post("/login")
def login(body: LoginBody, db: Session = Depends(get_db)):
    username = body.username.strip()
    account = db.query(Account).filter(Account.username == username).first()
    if not account:
        raise HTTPException(status_code=400, detail="账号不存在")
    if not verify_password(body.password, account.password_hash):
        raise HTTPException(status_code=400, detail="密码错误")
    if account.status != "enabled":
        raise HTTPException(status_code=400, detail="当前账号已被停用，请联系管理员")

    # 单设备登录：清掉该账号旧会话
    old = redis_client.get(f"admin:uid:{account.id}")
    if old:
        redis_client.delete(f"admin:token:{old}")

    token = new_token()
    ttl = settings.session_days * 24 * 3600
    redis_client.setex(f"admin:token:{token}", ttl, str(account.id))
    redis_client.setex(f"admin:uid:{account.id}", ttl, token)
    return {"token": token, "user": build_user(db, account)}


@router.get("/me")
def me(account: Account = Depends(get_current_admin), db: Session = Depends(get_db)):
    return build_user(db, account)


@router.post("/logout")
def logout(account: Account = Depends(get_current_admin)):
    token = redis_client.get(f"admin:uid:{account.id}")
    if token:
        redis_client.delete(f"admin:token:{token}")
        redis_client.delete(f"admin:uid:{account.id}")
    return {"message": "已退出登录"}


@router.post("/password")
def change_password(
    body: PasswordBody, account: Account = Depends(get_current_admin), db: Session = Depends(get_db)
):
    if not verify_password(body.old_password, account.password_hash):
        raise HTTPException(status_code=400, detail="旧密码错误")
    pwd = body.new_password
    if not (8 <= len(pwd) <= 30) or not re.search(r"[A-Za-z]", pwd) or not re.search(r"\d", pwd):
        raise HTTPException(status_code=400, detail="密码需为8-30位，且同时包含字母和数字")
    if pwd == body.old_password:
        raise HTTPException(status_code=400, detail="新密码不能与旧密码相同")
    account.password_hash = hash_password(pwd)
    db.commit()
    # 密码变更后所有会话失效
    token = redis_client.get(f"admin:uid:{account.id}")
    if token:
        redis_client.delete(f"admin:token:{token}")
        redis_client.delete(f"admin:uid:{account.id}")
    return {"message": "密码修改成功"}
