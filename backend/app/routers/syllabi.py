from datetime import datetime

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_admin
from ..models import Account, Category, QuestionCategory, Syllabus
from ..services import category_leaf_ids, category_path_map, syllabus_stats
from ..utils.common import fmt, paginate
from ..utils.excel import build_workbook, read_table

router = APIRouter(prefix="/api/admin/syllabi", tags=["syllabi"])


class SyllabusBody(BaseModel):
    name: str
    level: int


class RenameBody(BaseModel):
    name: str


class CategoryBody(BaseModel):
    parent_id: int | None = None
    name: str


class PublishBody(BaseModel):
    status: str


def syllabus_row(db: Session, s: Syllabus) -> dict:
    stats = syllabus_stats(db, s)
    return {
        "id": s.id,
        "name": s.name,
        "level": s.level,
        "status": s.status,
        "question_count": stats["question_count"],
        "coverage": stats["coverage"],
        "leaf_count": stats["leaf_count"],
        "updated_at": fmt(s.updated_at),
    }


def build_tree(db: Session, syllabus: Syllabus) -> list[dict]:
    cats = (
        db.query(Category)
        .filter(Category.syllabus_id == syllabus.id)
        .order_by(Category.level, Category.sort, Category.id)
        .all()
    )
    counts = {
        cid: cnt
        for cid, cnt in db.query(
            QuestionCategory.category_id, __import__("sqlalchemy").func.count(QuestionCategory.id)
        )
        .filter(QuestionCategory.syllabus_id == syllabus.id)
        .group_by(QuestionCategory.category_id)
        .all()
    }
    nodes = {
        c.id: {
            "id": c.id,
            "name": c.name,
            "level": c.level,
            "parent_id": c.parent_id,
            "question_count": counts.get(c.id, 0),
            "is_leaf": c.level == syllabus.level,
            "children": [],
        }
        for c in cats
    }
    roots = []
    for c in cats:
        node = nodes[c.id]
        if c.parent_id and c.parent_id in nodes:
            nodes[c.parent_id]["children"].append(node)
        else:
            roots.append(node)
    return roots


@router.get("")
def list_syllabi(
    name: str = "",
    status: str = "",
    page: int = 1,
    page_size: int = 10,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    query = db.query(Syllabus)
    if name.strip():
        query = query.filter(Syllabus.name.like(f"%{name.strip()}%"))
    if status:
        query = query.filter(Syllabus.status == status)
    query = query.order_by(Syllabus.updated_at.desc(), Syllabus.id.desc())
    result = paginate(query, page, page_size)
    return {
        "items": [syllabus_row(db, s) for s in result["items"]],
        "total": result["total"],
        "page": page,
        "page_size": page_size,
    }


@router.get("/options")
def options(db: Session = Depends(get_db), _: Account = Depends(get_current_admin)):
    syllabi = db.query(Syllabus).filter(Syllabus.status == "enabled").order_by(Syllabus.id).all()
    paths = category_path_map(db)
    result = []
    for s in syllabi:
        leaf_ids = category_leaf_ids(db, s.id)
        leaves = []
        if leaf_ids:
            cats = db.query(Category).filter(Category.id.in_(leaf_ids)).all()
            leaves = [{"id": c.id, "name": c.name, "path": paths.get(c.id, c.name)} for c in cats]
        result.append({"id": s.id, "name": s.name, "level": s.level, "leaves": leaves})
    return result


@router.get("/template")
def download_template(_: Account = Depends(get_current_admin)):
    content = build_workbook(
        "大纲模板",
        ["一级分类", "二级分类", "三级分类", "四级分类", "五级分类"],
        [
            ["临床医学", "内科学", "呼吸系统", "", ""],
            ["", "", "消化系统", "", ""],
            ["护理学", "基础护理", "", "", ""],
        ],
        note="此模板为最高层级示例，请根据大纲层级删除列；导入前请删除本说明行及示例数据。一份模板文件对应一个完整大纲，以文件名作为大纲名称。",
    )
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="syllabus_template.xlsx"'},
    )


@router.post("/import")
async def import_syllabus(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="文件不能超过5MB")
    filename = file.filename or "未命名"
    name = filename.rsplit(".", 1)[0].strip()
    if not name:
        raise HTTPException(status_code=400, detail="文件名不能为空")
    if len(name) > 30:
        raise HTTPException(status_code=400, detail="大纲名称不能超过30个字符")
    if db.query(Syllabus).filter(Syllabus.name == name).first():
        raise HTTPException(status_code=400, detail="大纲名称与已有大纲重复，整份文件不导入")
    try:
        rows = read_table(filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if len(rows) < 2:
        raise HTTPException(status_code=400, detail="文件无有效数据")
    data_rows = rows[1:]
    filled = []
    for row in data_rows:
        cells = list(row) + [""] * (5 - len(row))
        cells = cells[:5]
        # 合并单元格 / 留空表示继承上一行同列父级
        filled.append(cells)
    depth = 0
    for cells in filled:
        for i, value in enumerate(cells):
            if value.strip():
                depth = max(depth, i + 1)
    if depth == 0:
        raise HTTPException(status_code=400, detail="未识别到有效分类数据")
    if depth > 5:
        raise HTTPException(status_code=400, detail="分类层级超过5级，整份文件不导入")

    syllabus = Syllabus(name=name, level=depth, status="draft", updated_at=datetime.now())
    db.add(syllabus)
    db.flush()
    path_nodes: dict[tuple, int] = {}
    prev: list[str] = [""] * depth
    for cells in filled:
        for i in range(depth):
            value = cells[i].strip()
            if value:
                prev = prev[:i] + [value] + prev[i + 1 :]
            elif i >= len(cells):
                prev[i] = ""
        parent_id = None
        for level in range(1, depth + 1):
            label = prev[level - 1].strip()
            if not label:
                continue
            key = (parent_id, label)
            if key in path_nodes:
                parent_id = path_nodes[key]
                continue
            cat = Category(
                syllabus_id=syllabus.id,
                parent_id=parent_id,
                name=label[:30],
                level=level,
                sort=level,
            )
            db.add(cat)
            db.flush()
            path_nodes[key] = cat.id
            parent_id = cat.id
    db.commit()
    return {"message": f"大纲导入成功（草稿）：{name}", "id": syllabus.id}


@router.post("")
def create_syllabus(
    body: SyllabusBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入大纲名称")
    if len(name) > 30:
        raise HTTPException(status_code=400, detail="大纲名称不能超过30个字符")
    if body.level not in (1, 2, 3, 4, 5):
        raise HTTPException(status_code=400, detail="请选择大纲层级")
    if db.query(Syllabus).filter(Syllabus.name == name).first():
        raise HTTPException(status_code=400, detail="大纲名称已存在")
    s = Syllabus(name=name, level=body.level, status="draft")
    db.add(s)
    db.commit()
    return {"message": "大纲创建成功", "id": s.id}


@router.get("/{syllabus_id}")
def get_syllabus(
    syllabus_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    s = db.get(Syllabus, syllabus_id)
    if not s:
        raise HTTPException(status_code=404, detail="大纲不存在")
    return {**syllabus_row(db, s), "tree": build_tree(db, s)}


@router.put("/{syllabus_id}")
def rename_syllabus(
    syllabus_id: int,
    body: RenameBody,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    s = db.get(Syllabus, syllabus_id)
    if not s:
        raise HTTPException(status_code=404, detail="大纲不存在")
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入大纲名称")
    if len(name) > 30:
        raise HTTPException(status_code=400, detail="大纲名称不能超过30个字符")
    dup = db.query(Syllabus).filter(Syllabus.name == name, Syllabus.id != syllabus_id).first()
    if dup:
        raise HTTPException(status_code=400, detail="大纲名称已存在")
    s.name = name
    db.commit()
    return {"message": "操作成功"}


@router.delete("/{syllabus_id}")
def delete_syllabus(
    syllabus_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    s = db.get(Syllabus, syllabus_id)
    if not s:
        raise HTTPException(status_code=404, detail="大纲不存在")
    stats = syllabus_stats(db, s)
    if stats["question_count"] > 0:
        raise HTTPException(status_code=400, detail="删除失败，当前大纲存在关联题目")
    db.delete(s)
    db.commit()
    return {"message": "删除成功"}


@router.post("/{syllabus_id}/categories")
def create_category(
    syllabus_id: int,
    body: CategoryBody,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    s = db.get(Syllabus, syllabus_id)
    if not s:
        raise HTTPException(status_code=404, detail="大纲不存在")
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入分类名称")
    if len(name) > 30:
        raise HTTPException(status_code=400, detail="名称不能超过30个字符")
    level = 1
    parent = None
    if body.parent_id:
        parent = db.get(Category, body.parent_id)
        if not parent or parent.syllabus_id != syllabus_id:
            raise HTTPException(status_code=400, detail="父级分类不存在")
        level = parent.level + 1
    if level > s.level:
        raise HTTPException(status_code=400, detail="已达到大纲最大层级，末级不可新增子级")
    dup = (
        db.query(Category)
        .filter(
            Category.syllabus_id == syllabus_id,
            Category.parent_id == (body.parent_id or None),
            Category.name == name,
        )
        .first()
    )
    if dup:
        raise HTTPException(status_code=400, detail="同级下名称已存在")
    sort = db.query(Category).filter(Category.syllabus_id == syllabus_id).count() + 1
    cat = Category(
        syllabus_id=syllabus_id, parent_id=body.parent_id or None, name=name, level=level, sort=sort
    )
    db.add(cat)
    s.updated_at = datetime.now()
    db.commit()
    return {"message": "操作成功", "id": cat.id, "level": level}


@router.put("/{syllabus_id}/categories/{category_id}")
def update_category(
    syllabus_id: int,
    category_id: int,
    body: CategoryBody,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    cat = db.get(Category, category_id)
    if not cat or cat.syllabus_id != syllabus_id:
        raise HTTPException(status_code=404, detail="分类不存在")
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入分类名称")
    if len(name) > 30:
        raise HTTPException(status_code=400, detail="名称不能超过30个字符")
    dup = (
        db.query(Category)
        .filter(
            Category.syllabus_id == syllabus_id,
            Category.parent_id == cat.parent_id,
            Category.name == name,
            Category.id != category_id,
        )
        .first()
    )
    if dup:
        raise HTTPException(status_code=400, detail="同级下名称已存在")
    cat.name = name
    db.commit()
    return {"message": "操作成功"}


@router.delete("/{syllabus_id}/categories/{category_id}")
def delete_category(
    syllabus_id: int,
    category_id: int,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    cat = db.get(Category, category_id)
    if not cat or cat.syllabus_id != syllabus_id:
        raise HTTPException(status_code=404, detail="分类不存在")
    db.delete(cat)
    db.commit()
    return {"message": "操作成功"}


@router.post("/{syllabus_id}/publish")
def publish_syllabus(
    syllabus_id: int,
    body: PublishBody,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    s = db.get(Syllabus, syllabus_id)
    if not s:
        raise HTTPException(status_code=404, detail="大纲不存在")
    if body.status not in ("enabled", "disabled"):
        raise HTTPException(status_code=400, detail="状态不合法")
    if db.query(Category).filter(Category.syllabus_id == syllabus_id).count() == 0:
        raise HTTPException(status_code=400, detail="当前大纲结构至少存在1个分类后可发布")
    s.status = body.status
    s.updated_at = datetime.now()
    db.commit()
    return {"message": "发布成功"}
