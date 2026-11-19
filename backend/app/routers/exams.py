import csv
import io
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_admin
from ..models import (
    Account,
    Category,
    EntryApplication,
    Exam,
    ExamOrg,
    ExamRecord,
    ExamVerification,
    Org,
    Paper,
    PaperQuestion,
    Question,
    Student,
)
from ..services import (
    application_status_label,
    auto_expire_applications,
    category_path_map,
    exam_scope_org_ids,
    exam_scope_student_count,
    exam_scope_student_query,
    exam_scope_text,
    exam_stats,
    exam_status,
    paper_total,
    pending_app_count,
)
from ..utils.common import QUIZ_TYPE_LABEL, QUIZ_TYPE_SHORT, fmt, paginate

router = APIRouter(prefix="/api/admin/exams", tags=["exams"])


class ExamBody(BaseModel):
    name: str
    paper_id: int
    start_time: str
    end_time: str
    org_scope_all: bool = True
    org_ids: list[int] = []
    entry_type: str = "roster"
    late_minutes: int = 15
    score_publish: str = "after_end"
    anti_switch: bool = False
    switch_threshold: int = 3
    switch_rule: str = "auto_submit"
    random_question: bool = False
    random_option: bool = False
    auto_submit: bool = True
    allow_early_submit: bool = True
    description: str = ""


def parse_dt(value: str, label: str) -> datetime:
    value = (value or "").strip()
    for f in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"):
        try:
            return datetime.strptime(value, f)
        except ValueError:
            continue
    raise HTTPException(status_code=400, detail=f"请选择{label}")


def exam_row(db: Session, exam: Exam) -> dict:
    total, score = paper_total(db, exam)
    expected = exam_scope_student_count(db, exam)
    submitted = (
        db.query(ExamRecord)
        .filter(ExamRecord.exam_id == exam.id, ExamRecord.submitted_at.isnot(None))
        .count()
    )
    pending = pending_app_count(db, exam) if exam_status(exam) != "ended" else 0
    return {
        "id": exam.id,
        "name": exam.name,
        "paper_id": exam.paper_id,
        "paper_name": exam.paper.name if exam.paper else "",
        "org_scope_all": exam.org_scope_all,
        "org_scope_text": exam_scope_text(db, exam),
        "start_time": fmt(exam.start_time),
        "end_time": fmt(exam.end_time),
        "status": exam_status(exam),
        "published": exam.published,
        "entry_type": exam.entry_type,
        "expected": expected,
        "submitted": submitted,
        "absent": max(expected - submitted, 0),
        "question_count": total,
        "total_score": score,
        "pending_applications": pending,
        "updated_at": fmt(exam.updated_at),
    }


def exam_detail(db: Session, exam: Exam) -> dict:
    data = exam_row(db, exam)
    data.update(
        {
            "late_minutes": exam.late_minutes,
            "score_publish": exam.score_publish,
            "anti_switch": exam.anti_switch,
            "switch_threshold": exam.switch_threshold,
            "switch_rule": exam.switch_rule,
            "random_question": exam.random_question,
            "random_option": exam.random_option,
            "auto_submit": exam.auto_submit,
            "allow_early_submit": exam.allow_early_submit,
            "description": exam.description,
            "manual_end": exam.manual_end,
            "org_ids": exam_scope_org_ids(db, exam),
        }
    )
    return data


def check_scope_conflict(db: Session, exam: Exam | None, start: datetime, end: datetime, org_ids: list[int]):
    for other in db.query(Exam).all():
        if exam and other.id == exam.id:
            continue
        if other.start_time >= end or other.end_time <= start:
            continue
        if other.org_scope_all or (exam and exam.org_scope_all):
            raise HTTPException(
                status_code=400,
                detail=f"考核时间与已排考试「{other.name}」存在重叠（名单范围重叠），请调整",
            )
        other_ids = set(exam_scope_org_ids(db, other))
        if other_ids & set(org_ids):
            raise HTTPException(
                status_code=400,
                detail=f"考核时间与已排考试「{other.name}」存在重叠（名单范围重叠），请调整",
            )


def apply_body(db: Session, exam: Exam, body: ExamBody):
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入考试名称")
    if len(name) > 30:
        raise HTTPException(status_code=400, detail="考试名称不能超过30个字符")
    dup = db.query(Exam).filter(Exam.name == name, Exam.id != (exam.id or 0)).first()
    if dup:
        raise HTTPException(status_code=400, detail="考试名称已存在")
    paper = db.get(Paper, body.paper_id)
    if not paper:
        raise HTTPException(status_code=400, detail="请选择试卷")
    if paper.status != "enabled":
        raise HTTPException(status_code=400, detail="仅已启用试卷可用于考试")
    start = parse_dt(body.start_time, "考试开始时间")
    end = parse_dt(body.end_time, "考试结束时间")
    if end <= start:
        raise HTTPException(status_code=400, detail="考试结束时间应晚于开始时间")
    if body.late_minutes < 0:
        raise HTTPException(status_code=400, detail="允许入场时限不能为负数")
    org_ids = [] if body.org_scope_all else list(dict.fromkeys(body.org_ids))
    if not body.org_scope_all and not org_ids:
        raise HTTPException(status_code=400, detail="请选择适用机构")
    if org_ids:
        valid = {o.id for o in db.query(Org).filter(Org.id.in_(org_ids)).all()}
        if valid != set(org_ids):
            raise HTTPException(status_code=400, detail="存在无效机构")
    if body.entry_type not in ("roster", "open"):
        raise HTTPException(status_code=400, detail="入场方式不合法")
    if body.score_publish not in ("after_end", "immediate"):
        raise HTTPException(status_code=400, detail="成绩发布方式不合法")
    if body.switch_rule not in ("auto_submit", "warn"):
        raise HTTPException(status_code=400, detail="切屏规则不合法")
    if body.anti_switch and body.switch_threshold <= 0:
        raise HTTPException(status_code=400, detail="允许切屏次数需大于0")
    check_scope_conflict(db, exam, start, end, org_ids)

    exam.name = name
    exam.paper_id = paper.id
    exam.start_time = start
    exam.end_time = end
    exam.org_scope_all = body.org_scope_all
    exam.entry_type = body.entry_type
    exam.late_minutes = body.late_minutes
    exam.score_publish = body.score_publish
    exam.anti_switch = body.anti_switch
    exam.switch_threshold = body.switch_threshold
    exam.switch_rule = body.switch_rule
    exam.random_question = body.random_question
    exam.random_option = body.random_option
    exam.auto_submit = body.auto_submit
    exam.allow_early_submit = body.allow_early_submit
    exam.description = (body.description or "").strip()
    if exam.id is None:
        db.add(exam)
        db.flush()
    db.query(ExamOrg).filter(ExamOrg.exam_id == exam.id).delete()
    for oid in org_ids:
        db.add(ExamOrg(exam_id=exam.id, org_id=oid))


@router.get("")
def list_exams(
    name: str = "",
    status: str = "",
    org_id: int | None = None,
    page: int = 1,
    page_size: int = 10,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    auto_expire_applications(db)
    query = db.query(Exam)
    if name.strip():
        query = query.filter(Exam.name.like(f"%{name.strip()}%"))
    if org_id:
        query = query.join(ExamOrg).filter(ExamOrg.org_id == org_id).distinct()
    query = query.order_by(Exam.start_time.desc(), Exam.id.desc())
    if status:
        all_rows = query.all()
        rows = [e for e in all_rows if exam_status(e) == status]
        total = len(rows)
        rows = rows[(page - 1) * page_size : page * page_size]
    else:
        result = paginate(query, page, page_size)
        rows, total = result["items"], result["total"]
    return {
        "items": [exam_row(db, e) for e in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{exam_id}")
def get_exam(exam_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="考试不存在")
    return exam_detail(db, exam)


@router.post("")
def create_exam(body: ExamBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)):
    exam = Exam()
    apply_body(db, exam, body)
    db.commit()
    return {"message": "操作成功", "id": exam.id}


@router.put("/{exam_id}")
def update_exam(
    exam_id: int, body: ExamBody, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="考试不存在")
    apply_body(db, exam, body)
    db.commit()
    return {"message": "操作成功"}


@router.post("/{exam_id}/publish")
def publish_exam(exam_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="考试不存在")
    exam.published = True
    exam.paper.ref_exam = True
    db.commit()
    return {"message": "发布成功"}


@router.post("/{exam_id}/end")
def end_exam(exam_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="考试不存在")
    if exam_status(exam) == "draft":
        raise HTTPException(status_code=400, detail="当前考试尚未发布")
    exam.manual_end = True
    db.commit()
    auto_expire_applications(db)
    return {"message": "考试已结束"}


@router.delete("/{exam_id}")
def delete_exam(exam_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="考试不存在")
    if exam_status(exam) == "ongoing":
        raise HTTPException(status_code=400, detail="删除失败，考试正在进行中")
    if exam_status(exam) == "ended" and not exam.manual_end:
        raise HTTPException(status_code=400, detail="删除失败，考试已结束")
    db.delete(exam)
    db.commit()
    return {"message": "删除成功"}


@router.get("/{exam_id}/applications")
def applications(
    exam_id: int,
    status: str = "",
    keyword: str = "",
    page: int = 1,
    page_size: int = 10,
    db: Session = Depends(get_db),
    _: Account = Depends(get_current_admin),
):
    auto_expire_applications(db)
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="考试不存在")
    query = db.query(EntryApplication).filter(EntryApplication.exam_id == exam_id)
    if status:
        query = query.filter(EntryApplication.status == status)
    if keyword.strip():
        kw = keyword.strip()
        query = query.filter(
            (EntryApplication.name.like(f"%{kw}%"))
            | (EntryApplication.phone.like(f"%{kw}%"))
            | (EntryApplication.org_name.like(f"%{kw}%"))
        )
    query = query.order_by(EntryApplication.created_at.asc())
    result = paginate(query, page, page_size)
    items = []
    for app in result["items"]:
        items.append(
            {
                "id": app.id,
                "name": app.name,
                "phone": app.phone,
                "masked_phone": f"{app.phone[:3]}****{app.phone[-4:]}" if len(app.phone) == 11 else app.phone,
                "org_name": app.org_name,
                "status": app.status,
                "status_label": application_status_label(app.status),
                "in_roster": app.student_id is not None,
                "created_at": fmt(app.created_at),
            }
        )
    return {"items": items, "total": result["total"], "page": page, "page_size": page_size}


@router.post("/{exam_id}/applications/{app_id}/approve")
def approve_application(
    exam_id: int, app_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    app = db.get(EntryApplication, app_id)
    if not app or app.exam_id != exam_id:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app.status != "pending":
        raise HTTPException(status_code=400, detail="该申请已处理")
    exam = db.get(Exam, exam_id)
    if exam_status(exam) == "ended":
        raise HTTPException(status_code=400, detail="考试已结束，无法操作")
    app.status = "approved"
    exists = (
        db.query(ExamVerification)
        .filter(ExamVerification.exam_id == exam_id, ExamVerification.phone == app.phone)
        .first()
    )
    if not exists:
        db.add(ExamVerification(exam_id=exam_id, phone=app.phone, method="approved"))
    db.commit()
    return {"message": "已核实通过，该考生可进入考试"}


@router.post("/{exam_id}/applications/{app_id}/reject")
def reject_application(
    exam_id: int, app_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    app = db.get(EntryApplication, app_id)
    if not app or app.exam_id != exam_id:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app.status != "pending":
        raise HTTPException(status_code=400, detail="该申请已处理")
    app.status = "rejected"
    db.commit()
    return {"message": "已拒绝"}


@router.post("/{exam_id}/applications/{app_id}/create-student")
def create_student(
    exam_id: int, app_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    app = db.get(EntryApplication, app_id)
    if not app or app.exam_id != exam_id:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app.student_id:
        raise HTTPException(status_code=400, detail="该考生已在名单中")
    if db.query(Student).filter(Student.phone == app.phone).first():
        raise HTTPException(status_code=400, detail="该手机号已存在学生档案")
    org = db.query(Org).filter(Org.name == app.org_name).first()
    if not org:
        org = Org(name=app.org_name[:30], status="enabled")
        db.add(org)
        db.flush()
    student = Student(name=app.name, phone=app.phone, org_id=org.id)
    db.add(student)
    db.flush()
    app.student_id = student.id
    db.add(ExamVerification(exam_id=exam_id, phone=app.phone, method="approved"))
    db.commit()
    return {"message": "已创建学生档案，默认账号手机号 / 初始密码123456"}


@router.get("/{exam_id}/results")
def exam_results(
    exam_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="考试不存在")
    stats = exam_stats(db, exam)
    records = db.query(ExamRecord).filter(ExamRecord.exam_id == exam_id).all()
    record_map = {r.phone: r for r in records}
    students = exam_scope_student_query(db, exam).order_by(Student.id).all()
    items = []
    seen = set()
    for s in students:
        seen.add(s.phone)
        r = record_map.get(s.phone)
        items.append(_result_item(s.name, s.phone, s.org.name if s.org else "", r, exam))
    # 名单外但实际参加考试
    for r in records:
        if r.phone not in seen:
            items.append(_result_item(r.name, r.phone, r.org_name, r, exam))
    items.sort(key=lambda x: (x["score"] if x["score"] is not None else -1), reverse=True)
    for idx, item in enumerate(items, start=1):
        item["rank"] = idx if item["status"] != "absent" else None
    return {"stats": stats, "items": items, "total": len(items)}


def _result_item(name: str, phone: str, org_name: str, record: ExamRecord | None, exam: Exam) -> dict:
    if not record or not record.submitted_at:
        return {
            "record_id": record.id if record else None,
            "name": name,
            "phone": phone,
            "masked_phone": f"{phone[:3]}****{phone[-4:]}" if len(phone) == 11 else phone,
            "org_name": org_name,
            "score": None,
            "correct_count": None,
            "duration_seconds": None,
            "submit_type": None,
            "submitted_at": None,
            "status": "absent",
            "status_label": "缺考",
        }
    labels = {"normal": "正常交卷", "timeout": "超时交卷", "violation": "违规交卷"}
    return {
        "record_id": record.id,
        "name": record.name or name,
        "phone": phone,
        "masked_phone": f"{phone[:3]}****{phone[-4:]}" if len(phone) == 11 else phone,
        "org_name": record.org_name or org_name,
        "score": record.score,
        "correct_count": record.correct_count,
        "duration_seconds": record.duration_seconds,
        "submit_type": record.submit_type,
        "submitted_at": fmt(record.submitted_at),
        "status": record.submit_type or "normal",
        "status_label": labels.get(record.submit_type or "normal", "正常交卷"),
    }


@router.get("/{exam_id}/results/export")
def export_results(
    exam_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="考试不存在")
    data = exam_results(exam_id, db, _)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["姓名", "手机号", "机构", "分数", "正确题数", "用时(秒)", "交卷状态", "交卷时间"])
    for item in data["items"]:
        writer.writerow(
            [
                item["name"],
                item["phone"],
                item["org_name"],
                "" if item["score"] is None else item["score"],
                "" if item["correct_count"] is None else item["correct_count"],
                "" if item["duration_seconds"] is None else item["duration_seconds"],
                item["status_label"],
                item["submitted_at"] or "",
            ]
        )
    content = "\ufeff" + buf.getvalue()
    return Response(
        content=content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="exam_{exam_id}_results.csv"'},
    )


@router.get("/{exam_id}/records/{record_id}")
def record_detail(
    exam_id: int, record_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    record = db.get(ExamRecord, record_id)
    if not record or record.exam_id != exam_id:
        raise HTTPException(status_code=404, detail="答卷不存在")
    exam = db.get(Exam, exam_id)
    rows = (
        db.query(PaperQuestion)
        .filter(PaperQuestion.paper_id == exam.paper_id)
        .order_by(PaperQuestion.sort)
        .all()
    )
    names = {"single": "单选题", "multiple": "多选题", "judge": "判断题"}
    questions = []
    for idx, r in enumerate(rows, start=1):
        q = r.question
        user_answer = (record.answers or {}).get(str(q.id), [])
        questions.append(
            {
                "no": idx,
                "id": q.id,
                "type": q.type,
                "type_label": names.get(q.type, q.type),
                "stem": q.stem,
                "options": q.options,
                "answer": q.answer,
                "user_answer": user_answer,
                "correct": sorted(user_answer) == sorted(q.answer),
                "score": r.score,
                "analysis": q.analysis,
            }
        )
    return {
        "name": record.name,
        "phone": record.phone,
        "org_name": record.org_name,
        "score": record.score,
        "total_score": record.total_score,
        "correct_count": record.correct_count,
        "total_count": record.total_count,
        "duration_seconds": record.duration_seconds,
        "submit_type": record.submit_type,
        "submitted_at": fmt(record.submitted_at),
        "questions": questions,
    }


@router.get("/{exam_id}/answer-sheet")
def answer_sheet(
    exam_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="考试不存在")
    rows = (
        db.query(PaperQuestion)
        .filter(PaperQuestion.paper_id == exam.paper_id)
        .order_by(PaperQuestion.sort)
        .all()
    )
    sections = {}
    for idx, r in enumerate(rows, start=1):
        sec = sections.setdefault(
            r.qtype, {"type": r.qtype, "label": QUIZ_TYPE_LABEL.get(r.qtype, r.qtype), "questions": []}
        )
        sec["questions"].append(
            {"no": idx, "id": r.question_id, "score": r.score, "stem": r.question.stem}
        )
    return {
        "exam_name": exam.name,
        "paper_name": exam.paper.name,
        "start_time": fmt(exam.start_time),
        "end_time": fmt(exam.end_time),
        "sections": list(sections.values()),
        "total_score": sum(r.score for r in rows),
        "count": len(rows),
    }


@router.get("/{exam_id}/entry-code")
def entry_code(
    exam_id: int, db: Session = Depends(get_db), _: Account = Depends(get_current_admin)
):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="考试不存在")
    return {
        "exam_id": exam.id,
        "exam_name": exam.name,
        "code": f"MINDEXAM:{exam.id}",
        "url": f"/scan?code=MINDEXAM:{exam.id}",
    }
