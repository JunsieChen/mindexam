import re

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_admin
from ..models import (
    Account,
    Category,
    Paper,
    PaperQuestion,
    Question,
    QuestionCategory,
    Syllabus,
)
from ..services import category_path_map, question_payload
from ..utils.common import paginate
from ..utils.excel import build_workbook, read_table

router = APIRouter(prefix="/api/admin/questions", tags=["questions"])

TYPE_KEYS = {"单选": "single", "多选": "multiple", "判断": "judge", "单选题": "single", "多选题": "multiple", "判断题": "judge"}


class OptionIn(BaseModel):
    key: str
    content: str


class LinkIn(BaseModel):
    syllabus_id: int
    category_id: int


class BatchStatusBody(BaseModel):
    ids: list[int]
    status: str


class QuestionBody(BaseModel):
    type: str
    stem: str
    options: list[OptionIn]
    answer: list[str]
    analysis: str = ""
    images: list[str] = []
    status: str = "enabled"
    links: list[LinkIn]


def validate_question(db: Session, body: QuestionBody):
    if body.type not in ("single", "multiple", "judge"):
        raise HTTPException(status_code=400, detail="请选择题型")
    stem = body.stem.strip()
    if not stem:
        raise HTTPException(status_code=400, detail="请输入题干")
    if len(stem) > 500:
        raise HTTPException(status_code=400, detail="题干不能超过500个字符")
    if len(body.analysis or "") > 500:
        raise HTTPException(status_code=400, detail="解析不能超过500个字符")
    opts = body.options
    if len(opts) < 2:
        raise HTTPException(status_code=400, detail="请完善题目选项及正确答案")
    contents = [o.content.strip() for o in opts]
    if any(not c for c in contents):
        raise HTTPException(status_code=400, detail="请完善题目选项及正确答案")
    if len(set(contents)) != len(contents):
        raise HTTPException(status_code=400, detail="选项内容不可重复")
    if any(len(c) > 100 for c in contents):
        raise HTTPException(status_code=400, detail="选项内容不能超过100个字符")
    if not body.answer:
        raise HTTPException(status_code=400, detail="请完善题目选项及正确答案")
    keys = [o.key for o in opts]
    if any(a not in keys for a in body.answer):
        raise HTTPException(status_code=400, detail="正确答案不合法")
    if body.type == "single" and len(body.answer) != 1:
        raise HTTPException(status_code=400, detail="单选题只能有一个正确答案")
    if body.type == "judge" and len(opts) != 2:
        raise HTTPException(status_code=400, detail="判断题固定两个选项")
    if not body.links:
        raise HTTPException(status_code=400, detail="请选择关联大纲及对应分类")
    seen = set()
    for link in body.links:
        if link.syllabus_id in seen:
            raise HTTPException(status_code=400, detail="同一大纲不可重复关联")
        seen.add(link.syllabus_id)
        s = db.get(Syllabus, link.syllabus_id)
        if not s or s.status != "enabled":
            raise HTTPException(status_code=400, detail="仅启用状态的大纲可关联")
        cat = db.get(Category, link.category_id)
        if not cat or cat.syllabus_id != s.id or cat.level != s.level:
            raise HTTPException(status_code=400, detail="请选择该大纲下的末级分类")


@router.get("/template")
def template(_: Account = Depends(get_current_admin), db: Session = Depends(get_db)):
    syllabi = db.query(Syllabus).filter(Syllabus.status == "enabled").all()
    paths = category_path_map(db)
    leaves = []
    if syllabi:
        leaves = (
            db.query(Category)
            .filter(Category.syllabus_id.in_([s.id for s in syllabi]))
            .all()
        )
    leaf_paths = [paths.get(c.id, c.name) for c in leaves if any(c.level == s.level and c.syllabus_id == s.id for s in syllabi)]
    example_note = "；".join([f"{s.name}：{(leaf_paths[0] if leaf_paths else '')}" for s in syllabi])[:200]
    content = build_workbook(
        "题库模板",
        ["题型", "题干", "选项一", "选项二", "选项三", "正确答案", "关联大纲", "分类路径", "答案解析"],
        [
            ["单选", "正常成人心率范围是？", "40-60次/分", "60-100次/分", "100-120次/分", "2", syllabi[0].name if syllabi else "", leaf_paths[0] if leaf_paths else "", "成人心率正常范围 60-100 次/分"],
            ["判断", "成人正常体温为36-37℃。", "正确", "错误", "", "正确", syllabi[0].name if syllabi else "", leaf_paths[0] if leaf_paths else "", "腋测法正常范围 36-37℃"],
        ],
        note="正确答案填选项序号（1=选项一），多选用逗号分隔；判断题填「正确 / 错误」。关联大纲仅支持启用大纲。",
    )
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="question_template.xlsx"'},
    )


def get_or_create_question(db: Session, q: Question, body: QuestionBody):
    q.type = body.type
    q.stem = body.stem.strip()
    q.options = [{"key": o.key, "content": o.content.strip()} for o in body.options]
    q.answer = body.answer
    q.analysis = (body.analysis or "").strip()
    q.images = body.images or []
    q.status = body.status
    if q.id is None:
        db.add(q)
        db.flush()
    for link in list(q.links):
        db.delete(link)
    db.flush()
    for link in body.links:
        db.add(
            QuestionCategory(
                question_id=q.id,
                syllabus_id=link.syllabus_id,
                category_id=link.category_id,
            )
        )
    return q


@router.get("")
def list_questions(
    stem: str = "",
    status: str = "",
    type: str = "",
    syllabus_id: int | None = None,
    category_id: int | None = None,
    page: int = 1,
    page_size: int = 10,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    query = db.query(Question)
    if stem.strip():
        query = query.filter(Question.stem.like(f"%{stem.strip()}%"))
    if status:
        query = query.filter(Question.status == status)
    if type:
        query = query.filter(Question.type == type)
    if syllabus_id:
        query = query.join(QuestionCategory).filter(QuestionCategory.syllabus_id == syllabus_id).distinct()
    if category_id:
        query = query.join(QuestionCategory).filter(QuestionCategory.category_id == category_id).distinct()
    query = query.order_by(Question.updated_at.desc(), Question.id.desc())
    result = paginate(query, page, page_size)
    return {
        "items": [question_payload(db, q) for q in result["items"]],
        "total": result["total"],
        "page": page,
        "page_size": page_size,
    }


@router.get("/{question_id}")
def get_question(
    question_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    q = db.get(Question, question_id)
    if not q:
        raise HTTPException(status_code=404, detail="题目不存在")
    return question_payload(db, q)


@router.post("")
def create_question(
    body: QuestionBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    validate_question(db, body)
    q = Question()
    get_or_create_question(db, q, body)
    db.commit()
    return {"message": "操作成功", "id": q.id}


@router.put("/{question_id}")
def update_question(
    question_id: int,
    body: QuestionBody,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    q = db.get(Question, question_id)
    if not q:
        raise HTTPException(status_code=404, detail="题目不存在")
    validate_question(db, body)
    get_or_create_question(db, q, body)
    db.commit()
    return {"message": "操作成功"}


@router.delete("/{question_id}")
def delete_question(
    question_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    q = db.get(Question, question_id)
    if not q:
        raise HTTPException(status_code=404, detail="题目不存在")
    ref = (
        db.query(PaperQuestion)
        .join(Paper, Paper.id == PaperQuestion.paper_id)
        .filter(PaperQuestion.question_id == question_id, Paper.ref_exam.is_(True))
        .first()
    )
    if ref:
        raise HTTPException(status_code=400, detail="删除失败，该题目已被引用")
    db.delete(q)
    db.commit()
    return {"message": "删除成功"}


@router.post("/batch-status")
def batch_status(
    body: BatchStatusBody,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    if not body.ids:
        raise HTTPException(status_code=400, detail="请选择题目")
    if body.status not in ("enabled", "disabled"):
        raise HTTPException(status_code=400, detail="状态不合法")
    db.query(Question).filter(Question.id.in_(body.ids)).update(
        {Question.status: body.status}, synchronize_session=False
    )
    db.commit()
    return {"message": "操作成功"}


@router.post("/import")
async def import_questions(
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
    header = rows[0]
    # 定位选项列
    option_cols = [i for i, h in enumerate(header) if h.startswith("选项")]
    def col(name: str) -> int:
        for i, h in enumerate(header):
            if h.strip() == name:
                return i
        return -1

    idx = {
        "type": col("题型"),
        "stem": col("题干"),
        "answer": col("正确答案"),
        "syllabus": col("关联大纲"),
        "category": col("分类路径"),
        "analysis": col("答案解析"),
    }
    if min(idx.values()) < 0 or not option_cols:
        raise HTTPException(status_code=400, detail="模板列不完整，请使用下载模板")
    paths = category_path_map(db)
    enabled = {s.name: s for s in db.query(Syllabus).filter(Syllabus.status == "enabled").all()}
    results = []
    imported = 0
    for line_no, row in enumerate(rows[1:], start=2):
        row = list(row) + [""] * (len(header) - len(row))
        try:
            type_label = row[idx["type"]].strip()
            qtype = TYPE_KEYS.get(type_label)
            if not qtype:
                raise ValueError("题型须为单选 / 多选 / 判断")
            stem = row[idx["stem"]].strip()
            if not stem:
                raise ValueError("题干不能为空")
            if len(stem) > 500:
                raise ValueError("题干超过500字")
            options = []
            for order, ci in enumerate(option_cols):
                text = row[ci].strip()
                if text:
                    if len(text) > 100:
                        raise ValueError("选项内容超过100字")
                    options.append({"key": chr(65 + order), "content": text})
            if len(options) < 2:
                raise ValueError("至少需要2个选项")
            answer_raw = row[idx["answer"]].strip()
            if qtype == "judge":
                if answer_raw not in ("正确", "错误"):
                    raise ValueError("判断题答案须为「正确 / 错误」")
                answer = ["A"] if answer_raw == "正确" else ["B"]
                options = [{"key": "A", "content": "正确"}, {"key": "B", "content": "错误"}]
            else:
                nums = [n for n in re.split(r"[,，\s]+", answer_raw) if n]
                if not nums:
                    raise ValueError("请填写正确答案")
                try:
                    answer = [chr(64 + int(n)) for n in nums]
                except ValueError as exc:
                    raise ValueError("正确答案须填选项序号") from exc
                if any(ord(a) - 64 > len(options) for a in answer):
                    raise ValueError("答案序号超出选项范围")
                if qtype == "single" and len(answer) != 1:
                    raise ValueError("单选题只能有一个正确答案")
            s_name = row[idx["syllabus"]].strip()
            s = enabled.get(s_name)
            if not s:
                raise ValueError("关联大纲不存在或未启用")
            cat_path = row[idx["category"]].strip()
            leaf = None
            for c in db.query(Category).filter(Category.syllabus_id == s.id, Category.level == s.level).all():
                if paths.get(c.id, "") == cat_path or c.name == cat_path:
                    leaf = c
                    break
            if not leaf:
                raise ValueError("分类路径不存在或不是末级分类")
            body = QuestionBody(
                type=qtype,
                stem=stem,
                options=[OptionIn(**o) for o in options],
                answer=answer,
                analysis=row[idx["analysis"]].strip(),
                links=[LinkIn(syllabus_id=s.id, category_id=leaf.id)],
            )
            validate_question(db, body)
            q = Question()
            get_or_create_question(db, q, body)
            imported += 1
            results.append({"line": line_no, "success": True, "message": "导入成功"})
        except ValueError as exc:
            results.append({"line": line_no, "success": False, "message": str(exc)})
        except HTTPException as exc:
            results.append({"line": line_no, "success": False, "message": str(exc.detail)})
    db.commit()
    failed = len(results) - imported
    return {"imported": imported, "failed": failed, "results": results}
