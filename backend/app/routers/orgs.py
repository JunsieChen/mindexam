from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_admin
from ..models import Account, ExamOrg, Org, Student
from ..utils.common import fmt, paginate
from ..utils.excel import build_workbook, read_table

router = APIRouter(prefix="/api/admin/orgs", tags=["orgs"])


class OrgBody(BaseModel):
    name: str
    status: str = "enabled"


class BatchBody(BaseModel):
    ids: list[int]


def row(db: Session, org: Org) -> dict:
    count = db.query(Student).filter(Student.org_id == org.id).count()
    return {
        "id": org.id,
        "name": org.name,
        "status": org.status,
        "student_count": count,
        "created_at": fmt(org.created_at),
        "updated_at": fmt(org.updated_at),
    }


def validate(db: Session, body: OrgBody, exclude_id: int | None = None):
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入机构名称")
    if len(name) > 30:
        raise HTTPException(status_code=400, detail="机构名称不能超过30个字符")
    if body.status not in ("enabled", "disabled"):
        raise HTTPException(status_code=400, detail="状态不合法")
    dup = db.query(Org).filter(Org.name == name, Org.id != (exclude_id or 0)).first()
    if dup:
        raise HTTPException(status_code=400, detail="机构名称已存在")
    return name


@router.get("/options")
def options(
    include_disabled: bool = False,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    query = db.query(Org)
    if not include_disabled:
        query = query.filter(Org.status == "enabled")
    return [{"id": o.id, "name": o.name, "status": o.status} for o in query.order_by(Org.id).all()]


@router.get("")
def list_orgs(
    keyword: str = "",
    status: str = "",
    page: int = 1,
    page_size: int = 10,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    query = db.query(Org)
    if keyword.strip():
        query = query.filter(Org.name.like(f"%{keyword.strip()}%"))
    if status:
        query = query.filter(Org.status == status)
    query = query.order_by(Org.created_at.desc(), Org.id.desc())
    result = paginate(query, page, page_size)
    return {
        "items": [row(db, o) for o in result["items"]],
        "total": result["total"],
        "page": page,
        "page_size": page_size,
    }


@router.get("/template")
def template(_: Account = Depends(get_current_admin)):
    content = build_workbook(
        "机构模板",
        ["机构名称", "状态"],
        [["第一机构", "启用"], ["第二机构", "停用"]],
        note="状态填写「启用 / 停用」，留空默认启用；导入前请删除本说明行及示例数据。",
    )
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="org_template.xlsx"'},
    )


@router.post("/import")
async def import_orgs(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="文件不能超过5MB")
    try:
        rows = read_table(file.filename or "", content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if len(rows) < 2:
        raise HTTPException(status_code=400, detail="文件无有效数据")
    results, imported, names = [], 0, set()
    for line_no, r in enumerate(rows[1:], start=2):
        r = list(r) + [""] * 2
        name, status = r[0].strip(), (r[1].strip() or "启用")
        try:
            if not name:
                raise ValueError("机构名称不能为空")
            if len(name) > 30:
                raise ValueError("机构名称超过30个字符")
            if status not in ("启用", "停用"):
                raise ValueError("状态须为启用或停用")
            if name in names or db.query(Org).filter(Org.name == name).first():
                raise ValueError("机构名称重复")
            db.add(Org(name=name, status="enabled" if status == "启用" else "disabled"))
            names.add(name)
            imported += 1
            results.append({"line": line_no, "success": True, "message": "导入成功"})
        except ValueError as exc:
            results.append({"line": line_no, "success": False, "message": str(exc)})
    db.commit()
    return {"imported": imported, "failed": len(results) - imported, "results": results}


@router.post("/batch-delete")
def batch_delete(
    body: BatchBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    if not body.ids:
        raise HTTPException(status_code=400, detail="请选择要删除的机构")
    if db.query(Student).filter(Student.org_id.in_(body.ids)).count() > 0:
        raise HTTPException(status_code=400, detail="部分机构下存在关联学生，不可删除")
    db.query(Org).filter(Org.id.in_(body.ids)).delete(synchronize_session=False)
    db.commit()
    return {"message": "删除成功"}


@router.post("")
def create_org(body: OrgBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)):
    name = validate(db, body)
    org = Org(name=name, status=body.status)
    db.add(org)
    db.commit()
    return {"message": "操作成功", "id": org.id}


@router.put("/{org_id}")
def update_org(
    org_id: int, body: OrgBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    org = db.get(Org, org_id)
    if not org:
        raise HTTPException(status_code=404, detail="机构不存在")
    org.name = validate(db, body, org_id)
    org.status = body.status
    db.commit()
    return {"message": "操作成功"}


@router.delete("/{org_id}")
def delete_org(
    org_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    org = db.get(Org, org_id)
    if not org:
        raise HTTPException(status_code=404, detail="机构不存在")
    if db.query(Student).filter(Student.org_id == org_id).count() > 0:
        raise HTTPException(status_code=400, detail="删除失败，当前机构存在关联学生")
    db.query(ExamOrg).filter(ExamOrg.org_id == org_id).delete(synchronize_session=False)
    db.delete(org)
    db.commit()
    return {"message": "删除成功"}
