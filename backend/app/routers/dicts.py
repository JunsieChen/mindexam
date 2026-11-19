import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_admin
from ..models import Account, DictItem, DictType
from ..utils.common import fmt, paginate

router = APIRouter(prefix="/api/admin/dicts", tags=["dicts"])

CODE_RE = re.compile(r"^[a-z][a-z0-9_]{1,49}$")


class TypeBody(BaseModel):
    name: str
    code: str
    category: str = "business"
    status: str = "enabled"


class ItemBody(BaseModel):
    label: str
    value: str
    status: str = "enabled"
    sort: int | None = None


class SortBody(BaseModel):
    ids: list[int]


def type_row(t: DictType) -> dict:
    return {
        "id": t.id,
        "name": t.name,
        "code": t.code,
        "category": t.category,
        "status": t.status,
        "item_count": len(t.items),
        "updated_at": fmt(t.updated_at),
    }


def item_row(i: DictItem) -> dict:
    return {
        "id": i.id,
        "type_id": i.type_id,
        "label": i.label,
        "value": i.value,
        "sort": i.sort,
        "status": i.status,
        "created_at": fmt(i.created_at),
        "updated_at": fmt(i.updated_at),
    }


def reorder(db: Session, type_id: int, item: DictItem, position: int):
    """把 item 插入到第 position 位，其余项顺延，整体保持 1..n 连续。"""
    others = (
        db.query(DictItem)
        .filter(DictItem.type_id == type_id, DictItem.id != item.id)
        .order_by(DictItem.sort, DictItem.id)
        .all()
    )
    position = max(1, min(position, len(others) + 1))
    others.insert(position - 1, item)
    for idx, it in enumerate(others, start=1):
        it.sort = idx


@router.get("/types")
def list_types(
    keyword: str = "",
    category: str = "",
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    query = db.query(DictType)
    if keyword.strip():
        kw = keyword.strip()
        query = query.filter((DictType.name.like(f"%{kw}%")) | (DictType.code.like(f"%{kw}%")))
    if category:
        query = query.filter(DictType.category == category)
    query = query.order_by(DictType.id)
    result = paginate(query, page, page_size)
    return {
        "items": [type_row(t) for t in result["items"]],
        "total": result["total"],
        "page": page,
        "page_size": page_size,
    }


@router.post("/types")
def create_type(
    body: TypeBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    name, code = body.name.strip(), body.code.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入字典名称")
    if len(name) > 30:
        raise HTTPException(status_code=400, detail="字典名称不能超过30个字符")
    if not CODE_RE.match(code):
        raise HTTPException(status_code=400, detail="标识需以小写字母开头，仅含小写字母、数字、下划线")
    if body.category not in ("business", "system"):
        raise HTTPException(status_code=400, detail="分类不合法")
    if body.status not in ("enabled", "disabled"):
        raise HTTPException(status_code=400, detail="状态不合法")
    if db.query(DictType).filter((DictType.name == name) | (DictType.code == code)).first():
        raise HTTPException(status_code=400, detail="字典名称或标识已存在")
    t = DictType(name=name, code=code, category=body.category, status=body.status)
    db.add(t)
    db.commit()
    return {"message": "操作成功", "id": t.id}


@router.put("/types/{type_id}")
def update_type(
    type_id: int, body: TypeBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    t = db.get(DictType, type_id)
    if not t:
        raise HTTPException(status_code=404, detail="字典类型不存在")
    name, code = body.name.strip(), body.code.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入字典名称")
    if not CODE_RE.match(code):
        raise HTTPException(status_code=400, detail="标识格式不正确")
    dup = db.query(DictType).filter((DictType.name == name) | (DictType.code == code), DictType.id != type_id).first()
    if dup:
        raise HTTPException(status_code=400, detail="字典名称或标识已存在")
    if body.category not in ("business", "system"):
        raise HTTPException(status_code=400, detail="分类不合法")
    if body.status not in ("enabled", "disabled"):
        raise HTTPException(status_code=400, detail="状态不合法")
    t.name, t.code = name, code
    t.category, t.status = body.category, body.status
    db.commit()
    return {"message": "操作成功"}


@router.delete("/types/{type_id}")
def delete_type(
    type_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    t = db.get(DictType, type_id)
    if not t:
        raise HTTPException(status_code=404, detail="字典类型不存在")
    if t.category == "system":
        raise HTTPException(status_code=400, detail="系统字典不可删除")
    for item in db.query(DictItem).filter(DictItem.type_id == type_id).all():
        db.delete(item)
    db.delete(t)
    db.commit()
    return {"message": "删除成功"}


@router.get("/types/{type_id}/items")
def list_items(
    type_id: int,
    keyword: str = "",
    status: str = "",
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    if not db.get(DictType, type_id):
        raise HTTPException(status_code=404, detail="字典类型不存在")
    query = db.query(DictItem).filter(DictItem.type_id == type_id)
    if keyword.strip():
        kw = keyword.strip()
        query = query.filter((DictItem.label.like(f"%{kw}%")) | (DictItem.value.like(f"%{kw}%")))
    if status:
        query = query.filter(DictItem.status == status)
    query = query.order_by(DictItem.sort, DictItem.id)
    result = paginate(query, page, page_size)
    return {
        "items": [item_row(i) for i in result["items"]],
        "total": result["total"],
        "page": page,
        "page_size": page_size,
    }


@router.post("/types/{type_id}/items")
def create_item(
    type_id: int, body: ItemBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    t = db.get(DictType, type_id)
    if not t:
        raise HTTPException(status_code=404, detail="字典类型不存在")
    label, value = body.label.strip(), body.value.strip()
    if not label or not value:
        raise HTTPException(status_code=400, detail="请填写字典项标签与值")
    if len(label) > 30 or len(value) > 50:
        raise HTTPException(status_code=400, detail="标签不超过30字符，值不超过50字符")
    if body.status not in ("enabled", "disabled"):
        raise HTTPException(status_code=400, detail="状态不合法")
    if db.query(DictItem).filter(DictItem.type_id == type_id, DictItem.value == value).first():
        raise HTTPException(status_code=400, detail="字典项值已存在")
    total = db.query(DictItem).filter(DictItem.type_id == type_id).count()
    position = body.sort if body.sort else total + 1
    item = DictItem(type_id=type_id, label=label, value=value, sort=0, status=body.status)
    db.add(item)
    db.flush()
    reorder(db, type_id, item, position)
    db.commit()
    return {"message": "操作成功", "id": item.id}


@router.put("/items/{item_id}")
def update_item(
    item_id: int, body: ItemBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    item = db.get(DictItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="字典项不存在")
    label, value = body.label.strip(), body.value.strip()
    if not label or not value:
        raise HTTPException(status_code=400, detail="请填写字典项标签与值")
    if len(label) > 30 or len(value) > 50:
        raise HTTPException(status_code=400, detail="标签不超过30字符，值不超过50字符")
    dup = (
        db.query(DictItem)
        .filter(DictItem.type_id == item.type_id, DictItem.value == value, DictItem.id != item_id)
        .first()
    )
    if dup:
        raise HTTPException(status_code=400, detail="字典项值已存在")
    item.label, item.value, item.status = label, value, body.status
    if body.sort:
        reorder(db, item.type_id, item, body.sort)
    db.commit()
    return {"message": "操作成功"}


@router.delete("/items/{item_id}")
def delete_item(
    item_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    item = db.get(DictItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="字典项不存在")
    type_id = item.type_id
    db.delete(item)
    db.flush()
    rest = (
        db.query(DictItem)
        .filter(DictItem.type_id == type_id)
        .order_by(DictItem.sort, DictItem.id)
        .all()
    )
    for idx, it in enumerate(rest, start=1):
        it.sort = idx
    db.commit()
    return {"message": "删除成功"}


@router.put("/types/{type_id}/items/sort")
def sort_items(
    type_id: int, body: SortBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    items = db.query(DictItem).filter(DictItem.type_id == type_id, DictItem.id.in_(body.ids)).all()
    mapping = {i: idx + 1 for idx, i in enumerate(body.ids)}
    for item in items:
        item.sort = mapping.get(item.id, item.sort)
    db.commit()
    return {"message": "排序已保存"}
