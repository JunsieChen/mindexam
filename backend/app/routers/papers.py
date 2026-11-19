import random

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_admin
from ..models import Account, Category, Exam, Paper, PaperQuestion, Question, QuestionCategory, Syllabus
from ..services import category_leaf_ids, sub_category_ids
from ..utils.common import paginate, fmt
from ..utils.common import QUIZ_TYPE_LABEL

router = APIRouter(prefix="/api/admin/papers", tags=["papers"])


class PaperQuestionIn(BaseModel):
    question_id: int
    score: int


class PaperBody(BaseModel):
    name: str
    syllabus_id: int
    mode: str = "random"
    category_ids: list[int] = []
    type_config: dict = {}
    status: str = "draft"
    questions: list[PaperQuestionIn] = []


class DrawBody(BaseModel):
    syllabus_id: int
    category_ids: list[int]
    type_config: dict


class StatusBody(BaseModel):
    status: str


def paper_questions(db: Session, paper: Paper) -> list[PaperQuestion]:
    return (
        db.query(PaperQuestion)
        .filter(PaperQuestion.paper_id == paper.id)
        .order_by(PaperQuestion.sort, PaperQuestion.id)
        .all()
    )


def paper_row(db: Session, paper: Paper) -> dict:
    rows = paper_questions(db, paper)
    return {
        "id": paper.id,
        "name": paper.name,
        "status": paper.status,
        "syllabus_id": paper.syllabus_id,
        "syllabus_name": paper.syllabus.name if paper.syllabus else "",
        "mode": paper.mode,
        "question_count": len(rows),
        "total_score": sum(r.score for r in rows),
        "ref_exam": paper.ref_exam,
        "type_config": paper.type_config or {},
        "category_ids": paper.category_ids or [],
        "updated_at": fmt(paper.updated_at),
    }


def paper_detail(db: Session, paper: Paper) -> dict:
    data = paper_row(db, paper)
    rows = paper_questions(db, paper)
    data["questions"] = [
        {
            "id": r.question_id,
            "type": r.qtype,
            "stem": r.question.stem,
            "options": r.question.options,
            "answer": r.question.answer,
            "analysis": r.question.analysis,
            "score": r.score,
            "sort": r.sort,
        }
        for r in rows
    ]
    return data


def validate_categories(db: Session, syllabus_id: int, category_ids: list[int]) -> list[int]:
    syllabus = db.get(Syllabus, syllabus_id)
    if not syllabus:
        raise HTTPException(status_code=400, detail="请选择关联大纲")
    if not category_ids:
        raise HTTPException(status_code=400, detail="请选择分类范围")
    expanded: set[int] = set()
    valid = {c.id for c in db.query(Category).filter(Category.syllabus_id == syllabus_id).all()}
    for cid in category_ids:
        if cid not in valid:
            continue
        expanded.update(sub_category_ids(db, syllabus_id, cid))
    leaf = set(category_leaf_ids(db, syllabus_id))
    return [i for i in expanded if i in leaf]


@router.get("")
def list_papers(
    name: str = "",
    status: str = "",
    syllabus_id: int | None = None,
    page: int = 1,
    page_size: int = 10,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    query = db.query(Paper)
    if name.strip():
        query = query.filter(Paper.name.like(f"%{name.strip()}%"))
    if status:
        query = query.filter(Paper.status == status)
    if syllabus_id:
        query = query.filter(Paper.syllabus_id == syllabus_id)
    query = query.order_by(Paper.updated_at.desc(), Paper.id.desc())
    result = paginate(query, page, page_size)
    return {
        "items": [paper_row(db, p) for p in result["items"]],
        "total": result["total"],
        "page": page,
        "page_size": page_size,
    }


@router.get("/capacity")
def capacity(
    syllabus_id: int,
    category_ids: str = "",
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    ids = [int(i) for i in category_ids.split(",") if i.strip().isdigit()]
    leaves = validate_categories(db, syllabus_id, ids) if ids else category_leaf_ids(db, syllabus_id)
    counts = {}
    for t in ("single", "multiple", "judge"):
        counts[t] = (
            db.query(Question)
            .join(QuestionCategory, QuestionCategory.question_id == Question.id)
            .filter(
                Question.status == "enabled",
                Question.type == t,
                QuestionCategory.category_id.in_(leaves) if leaves else False,
            )
            .distinct()
            .count()
        )
    return counts


@router.post("/draw")
def draw(
    body: DrawBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    leaves = validate_categories(db, body.syllabus_id, body.category_ids)
    if not leaves:
        raise HTTPException(status_code=400, detail="分类范围内暂无可用题目")
    picked = []
    for t, conf in (body.type_config or {}).items():
        if t not in ("single", "multiple", "judge"):
            continue
        try:
            count = int(conf.get("count", 0))
            score = int(conf.get("score", 0))
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="题数与分值需为整数")
        if count <= 0:
            continue
        if score <= 0:
            raise HTTPException(status_code=400, detail=f"请设置「{QUIZ_TYPE_LABEL[t]}」的分值")
        pool = (
            db.query(Question)
            .join(QuestionCategory, QuestionCategory.question_id == Question.id)
            .filter(
                Question.status == "enabled",
                Question.type == t,
                QuestionCategory.category_id.in_(leaves),
            )
            .distinct()
            .all()
        )
        if len(pool) < count:
            raise HTTPException(
                status_code=400, detail=f"{QUIZ_TYPE_LABEL[t]}题库仅剩 {len(pool)} 题，请调整抽题数量"
            )
        for q in random.sample(pool, count):
            picked.append(
                {
                    "question_id": q.id,
                    "type": q.type,
                    "stem": q.stem,
                    "options": q.options,
                    "answer": q.answer,
                    "analysis": q.analysis,
                    "score": score,
                }
            )
    if not picked:
        raise HTTPException(status_code=400, detail="请至少设置一种题型的抽题数量")
    return {"items": picked, "total": len(picked)}


@router.get("/{paper_id}")
def get_paper(paper_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)):
    p = db.get(Paper, paper_id)
    if not p:
        raise HTTPException(status_code=404, detail="试卷不存在")
    return paper_detail(db, p)


def apply_body(db: Session, paper: Paper, body: PaperBody):
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入试卷名称")
    if len(name) > 30:
        raise HTTPException(status_code=400, detail="试卷名称不能超过30个字符")
    dup = db.query(Paper).filter(Paper.name == name, Paper.id != (paper.id or 0)).first()
    if dup:
        raise HTTPException(status_code=400, detail="试卷名称已存在")
    syllabus = db.get(Syllabus, body.syllabus_id)
    if not syllabus:
        raise HTTPException(status_code=400, detail="请选择关联大纲")
    if body.status == "enabled" and syllabus.status != "enabled":
        raise HTTPException(status_code=400, detail="关联大纲未启用，请先启用大纲")
    if not body.questions:
        raise HTTPException(status_code=400, detail="请先完成抽题")
    if body.mode not in ("random", "manual"):
        raise HTTPException(status_code=400, detail="组卷方式不合法")
    if body.status not in ("draft", "enabled", "disabled"):
        raise HTTPException(status_code=400, detail="状态不合法")
    for item in body.questions:
        if item.score <= 0:
            raise HTTPException(status_code=400, detail="请设置题型分值")
        if not db.get(Question, item.question_id):
            raise HTTPException(status_code=400, detail="存在无效题目")
    paper.name = name
    paper.syllabus_id = body.syllabus_id
    paper.mode = body.mode
    paper.category_ids = body.category_ids
    paper.type_config = body.type_config
    paper.status = body.status
    if paper.id is None:
        db.add(paper)
        db.flush()
    for row in paper_questions(db, paper):
        db.delete(row)
    db.flush()
    for idx, item in enumerate(body.questions):
        q = db.get(Question, item.question_id)
        db.add(
            PaperQuestion(
                paper_id=paper.id,
                question_id=item.question_id,
                qtype=q.type,
                score=item.score,
                sort=idx,
            )
        )
    if body.status in ("enabled", "disabled"):
        paper.ref_exam = paper.ref_exam or False


@router.post("")
def create_paper(
    body: PaperBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    p = Paper()
    apply_body(db, p, body)
    db.commit()
    return {"message": "操作成功", "id": p.id}


@router.put("/{paper_id}")
def update_paper(
    paper_id: int,
    body: PaperBody,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    p = db.get(Paper, paper_id)
    if not p:
        raise HTTPException(status_code=404, detail="试卷不存在")
    apply_body(db, p, body)
    db.commit()
    return {"message": "操作成功"}


@router.post("/{paper_id}/publish")
def publish_paper(
    paper_id: int,
    body: StatusBody,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    paper = db.get(Paper, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="试卷不存在")
    if body.status not in ("enabled", "disabled", "draft"):
        raise HTTPException(status_code=400, detail="状态不合法")
    if body.status == "enabled":
        if not paper_questions(db, paper):
            raise HTTPException(status_code=400, detail="当前试卷未配置题目，不可发布")
        syllabus = db.get(Syllabus, paper.syllabus_id)
        if not syllabus or syllabus.status != "enabled":
            raise HTTPException(status_code=400, detail="关联大纲未启用，请先启用大纲")
    paper.status = body.status
    db.commit()
    return {"message": "操作成功"}


@router.delete("/{paper_id}")
def delete_paper(
    paper_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    p = db.get(Paper, paper_id)
    if not p:
        raise HTTPException(status_code=404, detail="试卷不存在")
    if db.query(Exam).filter(Exam.paper_id == paper_id).count() > 0:
        raise HTTPException(status_code=400, detail="删除失败，该试卷已被引用")
    db.delete(p)
    db.commit()
    return {"message": "删除成功"}
