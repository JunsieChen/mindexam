from datetime import datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from .models import (
    Category,
    EntryApplication,
    Exam,
    ExamOrg,
    ExamRecord,
    ExamVerification,
    Org,
    Question,
    QuestionCategory,
    Student,
    Syllabus,
)
from .utils.common import QUIZ_TYPE_SHORT, exam_status, fmt, fmt_min


def now() -> datetime:
    return datetime.now().replace(microsecond=0)


# ---------------------------------------------------------------- 大纲 / 分类


def sub_category_ids(db: Session, syllabus_id: int, category_id: int) -> list[int]:
    cats = db.query(Category).filter(Category.syllabus_id == syllabus_id).all()
    children: dict[int, list[int]] = {}
    for c in cats:
        children.setdefault(c.parent_id or 0, []).append(c.id)
    result, stack = [], [category_id]
    while stack:
        cur = stack.pop()
        result.append(cur)
        stack.extend(children.get(cur, []))
    return result


def category_leaf_ids(db: Session, syllabus_id: int) -> list[int]:
    syllabus = db.get(Syllabus, syllabus_id)
    if not syllabus:
        return []
    cats = db.query(Category).filter(Category.syllabus_id == syllabus_id).all()
    return [c.id for c in cats if c.level == syllabus.level]


def category_path_map(db: Session, syllabus_ids: list[int] | None = None) -> dict[int, str]:
    query = db.query(Category)
    if syllabus_ids:
        query = query.filter(Category.syllabus_id.in_(syllabus_ids))
    cats = query.all()
    by_id = {c.id: c for c in cats}
    cache: dict[int, str] = {}

    def build(cid: int) -> str:
        if cid in cache:
            return cache[cid]
        node = by_id.get(cid)
        if not node:
            return ""
        prefix = build(node.parent_id) if node.parent_id else ""
        cache[cid] = f"{prefix} / {node.name}" if prefix else node.name
        return cache[cid]

    for c in cats:
        build(c.id)
    return cache


def syllabus_stats(db: Session, syllabus: Syllabus) -> dict:
    leaf_ids = category_leaf_ids(db, syllabus.id)
    qcount = (
        db.query(func.count(func.distinct(QuestionCategory.question_id)))
        .filter(QuestionCategory.syllabus_id == syllabus.id)
        .scalar()
        or 0
    )
    covered = 0
    if leaf_ids:
        covered = (
            db.query(func.count(func.distinct(QuestionCategory.category_id)))
            .filter(QuestionCategory.category_id.in_(leaf_ids))
            .scalar()
            or 0
        )
    coverage = round(covered / len(leaf_ids) * 100) if leaf_ids else 0
    return {"question_count": qcount, "coverage": coverage, "leaf_count": len(leaf_ids)}


# ---------------------------------------------------------------- 题目


def question_payload(db: Session, q: Question) -> dict:
    paths = category_path_map(db)
    links = []
    for link in q.links:
        cat = link.category
        links.append(
            {
                "syllabus_id": link.syllabus_id,
                "syllabus_name": cat.syllabus.name if cat and cat.syllabus else "",
                "category_id": link.category_id,
                "category_name": cat.name if cat else "",
                "path": paths.get(link.category_id, ""),
            }
        )
    used = db.query(func.count(func.distinct(QuestionCategory.id))).filter(
        QuestionCategory.question_id == q.id
    ).scalar()
    from .models import PaperQuestion

    used_times = db.query(func.count(PaperQuestion.id)).filter(PaperQuestion.question_id == q.id).scalar() or 0
    return {
        "id": q.id,
        "type": q.type,
        "type_label": QUIZ_TYPE_SHORT.get(q.type, q.type),
        "stem": q.stem,
        "options": q.options or [],
        "answer": q.answer or [],
        "analysis": q.analysis or "",
        "images": q.images or [],
        "status": q.status,
        "ref_exam": used_times > 0,
        "used_times": used_times,
        "correct_rate": 0,
        "links": links,
        "syllabus_names": [l["syllabus_name"] for l in links],
        "category_names": [l["category_name"] for l in links],
        "updated_at": fmt(q.updated_at),
    }


# ---------------------------------------------------------------- 考试


def exam_scope_org_ids(db: Session, exam: Exam) -> list[int]:
    return [o.org_id for o in db.query(ExamOrg).filter(ExamOrg.exam_id == exam.id).all()]


def exam_scope_text(db: Session, exam: Exam) -> str:
    if exam.org_scope_all:
        return "全部机构"
    ids = exam_scope_org_ids(db, exam)
    names = [o.name for o in db.query(Org).filter(Org.id.in_(ids)).all()] if ids else []
    return "、".join(names) if names else "全部机构"


def exam_scope_student_query(db: Session, exam: Exam):
    query = db.query(Student)
    if not exam.org_scope_all:
        ids = exam_scope_org_ids(db, exam)
        query = query.filter(Student.org_id.in_(ids)) if ids else query.filter(False)
    return query


def exam_scope_student_count(db: Session, exam: Exam) -> int:
    return exam_scope_student_query(db, exam).count()


def student_in_scope(db: Session, exam: Exam, student: Student | None) -> bool:
    if not student:
        return False
    if exam.org_scope_all:
        return True
    return student.org_id in exam_scope_org_ids(db, exam)


def paper_total(db: Session, exam: Exam) -> tuple[int, int]:
    from .models import PaperQuestion

    rows = db.query(PaperQuestion).filter(PaperQuestion.paper_id == exam.paper_id).all()
    return len(rows), sum(r.score for r in rows)


def late_deadline(exam: Exam) -> datetime:
    return exam.start_time + timedelta(minutes=exam.late_minutes)


def is_late(db: Session, exam: Exam, at: datetime | None = None) -> bool:
    at = at or now()
    return at > late_deadline(exam)


def candidate_context(db: Session, exam: Exam, phone: str) -> dict:
    student = db.query(Student).filter(Student.phone == phone).first()
    application = (
        db.query(EntryApplication)
        .filter(EntryApplication.exam_id == exam.id, EntryApplication.phone == phone)
        .first()
    )
    verification = (
        db.query(ExamVerification)
        .filter(ExamVerification.exam_id == exam.id, ExamVerification.phone == phone)
        .first()
    )
    record = (
        db.query(ExamRecord)
        .filter(ExamRecord.exam_id == exam.id, ExamRecord.phone == phone)
        .first()
    )
    return {
        "student": student,
        "application": application,
        "verification": verification,
        "record": record,
        "in_scope": student_in_scope(db, exam, student),
        "late": is_late(db, exam),
        "status": exam_status(exam),
    }


def score_published(exam: Exam, record: ExamRecord, at: datetime | None = None) -> bool:
    if not record or not record.submitted_at:
        return False
    at = at or now()
    if exam.score_publish == "immediate":
        return True
    return at >= exam.end_time or exam.manual_end


def candidate_entry_text(db: Session, exam: Exam, phone: str) -> dict:
    """首页卡片入口文案、考试详情底部按钮所需的状态计算"""
    ctx = candidate_context(db, exam, phone)
    status = ctx["status"]
    app = ctx["application"]
    record = ctx["record"]
    verified = bool(ctx["verification"]) or (app and app.status == "approved")
    if status == "ended":
        if record and record.submitted_at and score_published(exam, record):
            return {"text": "查看成绩", "action": "result", "hint": f"考试已于 {fmt_min(exam.end_time)} 结束"}
        return {"text": "查看详情", "action": "detail", "hint": f"考试已于 {fmt_min(exam.end_time)} 结束"}
    if status == "not_started":
        if app and app.status == "approved":
            return {"text": "已获授权", "action": "detail", "hint": "开考后可直接在本页进入考试，无需再次扫码"}
        if app and app.status == "pending":
            return {"text": "等待核实", "action": "detail", "hint": "入场申请已提交 · 核实通过后开考即可直接进入考试"}
        return {"text": "查看详情", "action": "detail", "hint": "开考后可在本页面进入考试"}
    # ongoing
    if record and record.submitted_at:
        return {"text": "已交卷", "action": "detail", "hint": "已交卷"}
    if ctx["late"] and not verified:
        return {"text": "无法入场", "action": "detail", "hint": "已超过允许入场时间"}
    if app:
        if app.status == "pending":
            return {"text": "等待核实", "action": "detail", "hint": "入场申请待核实"}
        if app.status == "rejected":
            return {"text": "无法入场", "action": "detail", "hint": "入场申请未通过核实"}
    if verified:
        if record and record.started_at:
            return {"text": "继续答题", "action": "answer", "hint": "考试进行中 · 已扫码入场"}
        return {"text": "进入考试", "action": "detail", "hint": "考试进行中 · 已扫码入场"}
    return {"text": "扫码入场", "action": "scan", "hint": "考试进行中 · 请先扫码入场"}


def application_status_label(status: str) -> str:
    return {
        "pending": "待核实",
        "approved": "已授权",
        "rejected": "未通过",
        "expired": "已失效",
    }.get(status, status)


def auto_expire_applications(db: Session) -> int:
    """考试结束后，未处理申请自动失效"""
    ended = db.query(Exam).filter(Exam.published.is_(True)).all()
    changed = 0
    for exam in ended:
        if exam_status(exam) == "ended":
            rows = (
                db.query(EntryApplication)
                .filter(EntryApplication.exam_id == exam.id, EntryApplication.status == "pending")
                .all()
            )
            for row in rows:
                row.status = "expired"
                changed += 1
    if changed:
        db.commit()
    return changed


def exam_stats(db: Session, exam: Exam) -> dict:
    total, full = paper_total(db, exam)
    records = db.query(ExamRecord).filter(ExamRecord.exam_id == exam.id).all()
    submitted = [r for r in records if r.submitted_at]
    scores = [r.score for r in submitted]
    expected = exam_scope_student_count(db, exam)
    return {
        "question_count": total,
        "total_score": full,
        "expected": expected,
        "submitted": len(submitted),
        "absent": max(expected - len(submitted), 0),
        "average": round(sum(scores) / len(scores), 1) if scores else None,
        "highest": max(scores) if scores else None,
        "lowest": min(scores) if scores else None,
    }


def pending_app_count(db: Session, exam: Exam) -> int:
    return (
        db.query(EntryApplication)
        .filter(EntryApplication.exam_id == exam.id, EntryApplication.status == "pending")
        .count()
    )
