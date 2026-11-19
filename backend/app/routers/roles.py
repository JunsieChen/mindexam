from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_admin
from ..menus import ALL_MENU_KEYS, MENU_GROUPS
from ..models import Account, Org, Role, RoleOrg
from ..redis_client import redis_client
from ..utils.common import fmt, paginate

router = APIRouter(prefix="/api/admin/roles", tags=["roles"])


class RoleBody(BaseModel):
    name: str
    status: str = "enabled"
    all_orgs: bool = True
    org_ids: list[int] = []
    menu_perms: list[str] = []


def role_row(db: Session, role: Role) -> dict:
    org_ids = [o.org_id for o in role.orgs]
    names = [o.name for o in db.query(Org).filter(Org.id.in_(org_ids)).all()] if org_ids else []
    return {
        "id": role.id,
        "name": role.name,
        "status": role.status,
        "all_orgs": role.all_orgs,
        "org_ids": org_ids,
        "org_names": names,
        "org_scope_text": "全部机构" if role.all_orgs else ("、".join(names) or "未配置"),
        "menu_perms": role.menu_perms or [],
        "account_count": db.query(Account).filter(Account.role_id == role.id).count(),
        "created_at": fmt(role.created_at),
        "updated_at": fmt(role.updated_at),
    }


def validate(db: Session, body: RoleBody, exclude_id: int | None = None):
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入角色名称")
    if len(name) > 30:
        raise HTTPException(status_code=400, detail="角色名称不能超过30个字符")
    if body.status not in ("enabled", "disabled"):
        raise HTTPException(status_code=400, detail="状态不合法")
    dup = db.query(Role).filter(Role.name == name, Role.id != (exclude_id or 0)).first()
    if dup:
        raise HTTPException(status_code=400, detail="角色名称已存在")
    perms = [p for p in body.menu_perms if p in ALL_MENU_KEYS]
    if not perms:
        raise HTTPException(status_code=400, detail="请至少勾选1个菜单权限")
    org_ids = [] if body.all_orgs else list(dict.fromkeys(body.org_ids))
    if not body.all_orgs and not org_ids:
        raise HTTPException(status_code=400, detail="请选择数据权限机构")
    if org_ids:
        valid = {o.id for o in db.query(Org).filter(Org.id.in_(org_ids)).all()}
        if valid != set(org_ids):
            raise HTTPException(status_code=400, detail="存在无效机构")
    return name, perms, org_ids


def kick_role_accounts(db: Session, role_id: int):
    for acc in db.query(Account).filter(Account.role_id == role_id).all():
        token = redis_client.get(f"admin:uid:{acc.id}")
        if token:
            redis_client.delete(f"admin:token:{token}")
            redis_client.delete(f"admin:uid:{acc.id}")


@router.get("/menus")
def menus(_: Account = Depends(get_current_admin)):
    return MENU_GROUPS


@router.get("")
def list_roles(
    keyword: str = "",
    status: str = "",
    page: int = 1,
    page_size: int = 10,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    query = db.query(Role)
    if keyword.strip():
        query = query.filter(Role.name.like(f"%{keyword.strip()}%"))
    if status:
        query = query.filter(Role.status == status)
    query = query.order_by(Role.created_at.desc(), Role.id.desc())
    result = paginate(query, page, page_size)
    return {
        "items": [role_row(db, r) for r in result["items"]],
        "total": result["total"],
        "page": page,
        "page_size": page_size,
    }


@router.get("/{role_id}")
def get_role(role_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)):
    role = db.get(Role, role_id)
    if not role:
        raise HTTPException(status_code=404, detail="角色不存在")
    return role_row(db, role)


@router.post("")
def create_role(
    body: RoleBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    name, perms, org_ids = validate(db, body)
    role = Role(name=name, status=body.status, menu_perms=perms, all_orgs=body.all_orgs)
    db.add(role)
    db.flush()
    for oid in org_ids:
        db.add(RoleOrg(role_id=role.id, org_id=oid))
    db.commit()
    return {"message": "操作成功", "id": role.id}


@router.put("/{role_id}")
def update_role(
    role_id: int,
    body: RoleBody,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    role = db.get(Role, role_id)
    if not role:
        raise HTTPException(status_code=404, detail="角色不存在")
    name, perms, org_ids = validate(db, body, role_id)
    role.name = name
    role.status = body.status
    role.menu_perms = perms
    role.all_orgs = body.all_orgs
    db.query(RoleOrg).filter(RoleOrg.role_id == role_id).delete()
    for oid in org_ids:
        db.add(RoleOrg(role_id=role_id, org_id=oid))
    db.commit()
    kick_role_accounts(db, role_id)
    return {"message": "操作成功"}


@router.delete("/{role_id}")
def delete_role(
    role_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    role = db.get(Role, role_id)
    if not role:
        raise HTTPException(status_code=404, detail="角色不存在")
    if db.query(Account).filter(Account.role_id == role_id).count() > 0:
        raise HTTPException(status_code=400, detail="删除失败，该角色下存在关联账号")
    db.delete(role)
    db.commit()
    return {"message": "删除成功"}
