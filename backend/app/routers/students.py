import re

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_admin
from ..models import Account, Org, Student
from ..utils.common import fmt, paginate
from ..utils.excel import build_workbook, read_table

router = APIRouter(prefix="/api/admin/students", tags=["students"])

PHONE_RE = re.compile(r"^1[3-9]\d{9}$")


class StudentBody(BaseModel):
    name: str
    phone: str
    org_id: int | None = None


class BatchBody(BaseModel):
    ids: list[int]


def validate(db: Session, body: StudentBody, exclude_id: int | None = None):
    name = body.name.strip()
    phone = body.phone.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入姓名")
    if len(name) > 20:
        raise HTTPException(status_code=400, detail="姓名不能超过20个字符")
    if not PHONE_RE.match(phone):
        raise HTTPException(status_code=400, detail="手机号格式不正确")
    dup = db.query(Student).filter(Student.phone == phone, Student.id != (exclude_id or 0)).first()
    if dup:
        raise HTTPException(status_code=400, detail="手机号已存在")
    if body.org_id:
        if not db.get(Org, body.org_id):
            raise HTTPException(status_code=400, detail="所属机构不存在")
    return name, phone


def row(s: Student) -> dict:
    return {
        "id": s.id,
        "name": s.name,
        "phone": s.phone,
        "org_id": s.org_id,
        "org_name": s.org.name if s.org else "",
        "created_at": fmt(s.created_at),
    }


@router.get("")
def list_students(
    keyword: str = "",
    org_id: int | None = None,
    page: int = 1,
    page_size: int = 10,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    query = db.query(Student)
    if keyword.strip():
        kw = keyword.strip()
        query = query.filter((Student.name.like(f"%{kw}%")) | (Student.phone.like(f"%{kw}%")))
    if org_id:
        query = query.filter(Student.org_id == org_id)
    query = query.order_by(Student.created_at.desc(), Student.id.desc())
    result = paginate(query, page, page_size)
    return {
        "items": [row(s) for s in result["items"]],
        "total": result["total"],
        "page": page,
        "page_size": page_size,
    }


@router.get("/template")
def template(_: Account = Depends(get_current_admin)):
    content = build_workbook(
        "学生模板",
        ["姓名", "手机号", "所属机构"],
        [["张晓明", "13800138000", "第一机构"], ["李静", "13900139000", "第二机构"]],
        note="所属机构须与机构管理中已存在的机构名称完全一致；导入前请删除本说明行及示例数据。",
    )
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="student_template.xlsx"'},
    )


@router.post("/import")
async def import_students(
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
    orgs = {o.name: o for o in db.query(Org).all()}
    results, imported, phones = [], 0, set()
    for line_no, r in enumerate(rows[1:], start=2):
        r = list(r) + [""] * 3
        name, phone, org_name = r[0].strip(), r[1].strip(), r[2].strip()
        try:
            if not name:
                raise ValueError("姓名不能为空")
            if len(name) > 20:
                raise ValueError("姓名超过20个字符")
            if not PHONE_RE.match(phone):
                raise ValueError("手机号格式不正确")
            if phone in phones or db.query(Student).filter(Student.phone == phone).first():
                raise ValueError("手机号重复")
            org = orgs.get(org_name)
            if org_name and not org:
                raise ValueError(f"机构「{org_name}」不存在")
            db.add(Student(name=name, phone=phone, org_id=org.id if org else None))
            phones.add(phone)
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
        raise HTTPException(status_code=400, detail="请选择要删除的学生")
    db.query(Student).filter(Student.id.in_(body.ids)).delete(synchronize_session=False)
    db.commit()
    return {"message": "删除成功"}


@router.post("")
def create_student(
    body: StudentBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    name, phone = validate(db, body)
    s = Student(name=name, phone=phone, org_id=body.org_id)
    db.add(s)
    db.commit()
    return {"message": "操作成功", "id": s.id}


@router.put("/{student_id}")
def update_student(
    student_id: int,
    body: StudentBody,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    s = db.get(Student, student_id)
    if not s:
        raise HTTPException(status_code=404, detail="学生不存在")
    if body.phone.strip() != s.phone:
        raise HTTPException(status_code=400, detail="手机号创建后不可修改")
    name, phone = validate(db, body, student_id)
    s.name, s.org_id = name, body.org_id
    db.commit()
    return {"message": "操作成功"}


@router.delete("/{student_id}")
def delete_student(
    student_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    s = db.get(Student, student_id)
    if not s:
        raise HTTPException(status_code=404, detail="学生不存在")
    db.delete(s)
    db.commit()
    return {"message": "删除成功"}
