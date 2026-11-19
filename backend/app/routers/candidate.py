import random
import re
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlparse

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_candidate
from ..models import (
    CandidateProfile,
    EntryApplication,
    Exam,
    ExamRecord,
    ExamVerification,
    Org,
    PaperQuestion,
    Student,
)
from ..redis_client import redis_client
from ..security import new_token
from ..services import (
    application_status_label,
    candidate_context,
    candidate_entry_text,
    exam_stats,
    exam_status,
    is_late,
    late_deadline,
    paper_total,
    score_published,
    student_in_scope,
)
from ..utils.common import QUIZ_TYPE_LABEL, fmt

router = APIRouter(prefix="/api/app", tags=["candidate"])

PHONE_RE = re.compile(r"^1[3-9]\d{9}$")
TYPE_SHORT = {"single": "单选", "multiple": "多选", "judge": "判断"}


class SendCodeBody(BaseModel):
    phone: str


class LoginBody(BaseModel):
    phone: str
    code: str


class ProfileBody(BaseModel):
    name: str
    org_id: int


class ScanBody(BaseModel):
    code: str


class SupplementBody(BaseModel):
    name: str
    org_id: int


class SaveBody(BaseModel):
    answers: dict = {}
    marked: list = []


class SubmitBody(BaseModel):
    answers: dict = {}
    marked: list = []
    submit_type: str = "normal"


class SwitchBody(BaseModel):
    answers: dict = {}
    marked: list = []


def get_exam(db: Session, exam_id: int) -> Exam:
    exam = db.get(Exam, exam_id)
    if not exam or not exam.published:
        raise HTTPException(status_code=404, detail="考试不存在")
    return exam


def profile_of(db: Session, phone: str) -> tuple[Student | None, CandidateProfile | None]:
    student = db.query(Student).filter(Student.phone == phone).first()
    profile = db.query(CandidateProfile).filter(CandidateProfile.phone == phone).first()
    return student, profile


def profile_info(db: Session, phone: str) -> dict:
    student, profile = profile_of(db, phone)
    name = student.name if student else (profile.name if profile else "")
    org = student.org if student else (profile.org if profile else None)
    org_id = student.org_id if student else (profile.org_id if profile else None)
    return {
        "phone": phone,
        "masked_phone": f"{phone[:3]}****{phone[-4:]}" if len(phone) == 11 else phone,
        "name": name,
        "org_id": org_id,
        "org_name": org.name if org else "",
        "has_archive": bool(student),
        "complete": bool(name and org_id),
    }


def verify_record(db: Session, exam: Exam, phone: str) -> ExamVerification | None:
    return (
        db.query(ExamVerification)
        .filter(ExamVerification.exam_id == exam.id, ExamVerification.phone == phone)
        .first()
    )


def can_take(db: Session, exam: Exam, phone: str) -> tuple[bool, str, dict]:
    status = exam_status(exam)
    if status != "ongoing":
        return False, "考试不在进行中", {}
    record = (
        db.query(ExamRecord).filter(ExamRecord.exam_id == exam.id, ExamRecord.phone == phone).first()
    )
    if record and record.submitted_at:
        return False, "您已完成本场考试", {}
    verification = verify_record(db, exam, phone)
    if not verification:
        if is_late(db, exam):
            return False, "已超过允许入场时间", {}
        return False, "请先扫码入场", {}
    student, profile = profile_of(db, phone)
    name = student.name if student else (profile.name if profile else "")
    org_id = student.org_id if student else (profile.org_id if profile else None)
    if not name or not org_id:
        return False, "请先完善基本信息", {}
    return True, "", {"record": record, "student": student, "profile": profile}


def parse_exam_code(raw: str) -> int | None:
    value = (raw or "").strip()
    if not value:
        return None
    if value.startswith("http"):
        qs = parse_qs(urlparse(value).query)
        value = (qs.get("code") or [""])[0]
    m = re.search(r"MINDEXAM[:：]\s*(\d+)", value)
    if m:
        return int(m.group(1))
    if value.isdigit():
        return int(value)
    return None


# ---------------------------------------------------------------- 认证 / 个人信息


@router.post("/auth/send-code")
def send_code(body: SendCodeBody):
    phone = body.phone.strip()
    if not PHONE_RE.match(phone):
        raise HTTPException(status_code=400, detail="请输入正确的手机号")
    if redis_client.get(f"sms:limit:{phone}"):
        raise HTTPException(status_code=400, detail="验证码发送过于频繁，请稍后再试")
    code = f"{random.randint(0, 999999):06d}"
    redis_client.setex(f"sms:code:{phone}", 300, code)
    redis_client.setex(f"sms:limit:{phone}", 60, "1")
    return {"message": "验证码已发送", "expires_in": 300, "demo_code": code}


@router.post("/auth/login")
def login(body: LoginBody, db: Session = Depends(get_db)):
    phone = body.phone.strip()
    code = body.code.strip()
    if not PHONE_RE.match(phone):
        raise HTTPException(status_code=400, detail="请输入正确的手机号")
    if not code:
        raise HTTPException(status_code=400, detail="请输入验证码")
    saved = redis_client.get(f"sms:code:{phone}")
    if not saved:
        raise HTTPException(status_code=400, detail="验证码已失效，请重新获取")
    if saved != code:
        raise HTTPException(status_code=400, detail="验证码错误")
    redis_client.delete(f"sms:code:{phone}")

    old = redis_client.get(f"cand:uid:{phone}")
    if old:
        redis_client.delete(f"cand:token:{old}")
    token = new_token()
    ttl = settings.session_days * 24 * 3600
    redis_client.setex(f"cand:token:{token}", ttl, phone)
    redis_client.setex(f"cand:uid:{phone}", ttl, token)
    return {"token": token, "profile": profile_info(db, phone)}


@router.post("/auth/logout")
def logout(cand: dict = Depends(get_current_candidate)):
    phone = cand["phone"]
    token = redis_client.get(f"cand:uid:{phone}")
    if token:
        redis_client.delete(f"cand:token:{token}")
        redis_client.delete(f"cand:uid:{phone}")
    return {"message": "已退出登录"}


@router.get("/auth/me")
def me(cand: dict = Depends(get_current_candidate), db: Session = Depends(get_db)):
    return profile_info(db, cand["phone"])


@router.get("/orgs")
def org_options(db: Session = Depends(get_db), _: dict = Depends(get_current_candidate)):
    orgs = db.query(Org).filter(Org.status == "enabled").order_by(Org.id).all()
    return [{"id": o.id, "name": o.name} for o in orgs]


@router.get("/profile")
def profile(cand: dict = Depends(get_current_candidate), db: Session = Depends(get_db)):
    info = profile_info(db, cand["phone"])
    records = (
        db.query(ExamRecord)
        .filter(ExamRecord.phone == cand["phone"], ExamRecord.submitted_at.isnot(None))
        .all()
    )
    scores = [r.score for r in records]
    info["stats"] = {
        "exam_count": len(records),
        "avg_score": round(sum(scores) / len(scores), 1) if scores else None,
        "highest": max(scores) if scores else None,
    }
    return info


@router.put("/profile")
def update_profile(
    body: ProfileBody,
    cand: dict = Depends(get_current_candidate),
    db: Session = Depends(get_db),
):
    phone = cand["phone"]
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入姓名")
    if len(name) > 20:
        raise HTTPException(status_code=400, detail="姓名不能超过20个字符")
    org = db.get(Org, body.org_id)
    if not org or org.status != "enabled":
        raise HTTPException(status_code=400, detail="请选择所属机构")
    student = db.query(Student).filter(Student.phone == phone).first()
    if student:
        student.name, student.org_id = name, org.id
    else:
        cp = db.query(CandidateProfile).filter(CandidateProfile.phone == phone).first()
        if not cp:
            cp = CandidateProfile(phone=phone)
            db.add(cp)
        cp.name, cp.org_id = name, org.id
    db.commit()
    return {"message": "保存成功", "profile": profile_info(db, phone)}


# ---------------------------------------------------------------- 考试列表 / 详情


def app_exam_card(db: Session, exam: Exam, phone: str) -> dict:
    entry = candidate_entry_text(db, exam, phone)
    ctx = candidate_context(db, exam, phone)
    total, score = paper_total(db, exam)
    status = exam_status(exam)
    record = ctx["record"]
    app = ctx["application"]
    return {
        "id": exam.id,
        "name": exam.name,
        "paper_name": exam.paper.name,
        "start_time": fmt(exam.start_time),
        "end_time": fmt(exam.end_time),
        "start_at": exam.start_time.isoformat(),
        "end_at": exam.end_time.isoformat(),
        "status": status,
        "question_count": total,
        "total_score": score,
        "org_scope_text": "全部机构" if exam.org_scope_all else "指定机构",
        "entry_text": entry["text"],
        "entry_action": entry["action"],
        "entry_hint": entry["hint"],
        "application_status": app.status if app else None,
        "application_status_label": application_status_label(app.status) if app else None,
        "application_time": fmt(app.created_at) if app else None,
        "record_status": (record.submit_type if record and record.submitted_at else None),
        "score": record.score if record and record.submitted_at and score_published(exam, record) else None,
    }


@router.get("/exams")
def list_exams(cand: dict = Depends(get_current_candidate), db: Session = Depends(get_db)):
    phone = cand["phone"]
    exams = db.query(Exam).filter(Exam.published.is_(True)).all()
    order = {"ongoing": 0, "not_started": 1, "ended": 2}
    exams.sort(key=lambda e: (order[exam_status(e)], e.start_time))
    items = [app_exam_card(db, e, phone) for e in exams]
    return {"items": items, "ongoing": sum(1 for i in items if i["status"] == "ongoing")}


@router.get("/exams/{exam_id}")
def exam_detail(exam_id: int, cand: dict = Depends(get_current_candidate), db: Session = Depends(get_db)):
    phone = cand["phone"]
    exam = get_exam(db, exam_id)
    ctx = candidate_context(db, exam, phone)
    status = ctx["status"]
    record = ctx["record"]
    app = ctx["application"]
    verified = bool(ctx["verification"]) or (app and app.status == "approved")
    total, score = paper_total(db, exam)
    rows = (
        db.query(PaperQuestion)
        .filter(PaperQuestion.paper_id == exam.paper_id)
        .order_by(PaperQuestion.sort)
        .all()
    )
    sections = {}
    for r in rows:
        sec = sections.setdefault(
            r.qtype, {"type": r.qtype, "label": QUIZ_TYPE_LABEL[r.qtype], "count": 0, "score": r.score}
        )
        sec["count"] += 1
    duration = int((exam.end_time - exam.start_time).total_seconds() // 60)

    # 详情页按钮状态
    if status == "not_started":
        action, action_text = "waiting", "考试未开始"
    elif status == "ended":
        if record and record.submitted_at and score_published(exam, record):
            action, action_text = "result", "查看成绩"
        else:
            action, action_text = "ended", "考试已结束"
    elif record and record.submitted_at:
        action, action_text = ("result", "查看成绩") if score_published(exam, record) else ("submitted", "已交卷")
    elif verified:
        action, action_text = ("resume" if record and record.started_at else "enter"), (
            "继续答题" if record and record.started_at else "进入考试"
        )
    elif ctx["late"]:
        action, action_text = "late", "已超过入场时间"
    elif app and app.status == "pending":
        action, action_text = "pending", "等待核实"
    elif app and app.status == "rejected":
        action, action_text = "rejected", "无法入场"
    else:
        action, action_text = "scan", "扫码入场"

    notice = []
    if exam.description:
        notice.append(exam.description)
    if exam.entry_type == "open":
        notice.append("本场考试支持扫码开放入场，入场前需完善基本信息。")
    else:
        notice.append("本场考试仅限名单内考生参加，如需入场请扫码提交申请。")
    notice.append(f"开考 {exam.late_minutes} 分钟内可入场，逾期将无法进入考试。")
    notice.append("考试过程中请勿切换页面或退出，切屏行为将被记录。")

    return {
        "id": exam.id,
        "name": exam.name,
        "paper_name": exam.paper.name,
        "description": exam.description,
        "start_time": fmt(exam.start_time),
        "end_time": fmt(exam.end_time),
        "start_at": exam.start_time.isoformat(),
        "end_at": exam.end_time.isoformat(),
        "status": status,
        "duration_minutes": duration,
        "question_count": total,
        "total_score": score,
        "sections": list(sections.values()),
        "late_minutes": exam.late_minutes,
        "late_deadline": fmt(late_deadline(exam)),
        "entry_type": exam.entry_type,
        "org_scope_text": "全部机构" if exam.org_scope_all else "指定机构",
        "action": action,
        "action_text": action_text,
        "action_hint": candidate_entry_text(db, exam, phone)["hint"],
        "application_status": app.status if app else None,
        "application_status_label": application_status_label(app.status) if app else None,
        "application_reason": None,
        "application_time": fmt(app.created_at) if app else None,
        "record": {
            "submitted": bool(record and record.submitted_at),
            "started": bool(record and record.started_at),
            "score": record.score if record and record.submitted_at and score_published(exam, record) else None,
            "score_available": bool(record and score_published(exam, record)),
        },
        "notice": notice,
        "score_publish": exam.score_publish,
        "anti_switch": exam.anti_switch,
        "switch_threshold": exam.switch_threshold,
        "switch_rule": exam.switch_rule,
        "auto_submit": exam.auto_submit,
        "allow_early_submit": exam.allow_early_submit,
    }


# ---------------------------------------------------------------- 扫码 / 补录 / 入场


@router.post("/scan")
def scan(body: ScanBody, cand: dict = Depends(get_current_candidate), db: Session = Depends(get_db)):
    phone = cand["phone"]
    exam_id = parse_exam_code(body.code)
    if not exam_id:
        return {"result": "error", "title": "二维码无效", "message": "未识别到有效的考试二维码，请确认后重试"}
    exam = db.query(Exam).filter(Exam.id == exam_id, Exam.published.is_(True)).first()
    if not exam:
        return {"result": "error", "title": "二维码无效", "message": "未找到对应的考试，请联系监考人员"}
    base = {"exam_id": exam.id, "exam_name": exam.name, "exam_id_code": f"MINDEXAM:{exam.id}"}
    status = exam_status(exam)
    if status == "not_started":
        return {
            **base,
            "result": "warning",
            "title": "考试未开始",
            "message": f"当前考试还未开始，开考时间为 {exam.start_time.strftime('%Y-%m-%d %H:%M')}",
            "next": "detail",
        }
    if status == "ended":
        return {**base, "result": "info", "title": "考试已结束", "message": "本场考试已结束，无法入场", "next": "detail"}

    record = db.query(ExamRecord).filter(ExamRecord.exam_id == exam.id, ExamRecord.phone == phone).first()
    if record and record.submitted_at:
        return {**base, "result": "info", "title": "您已完成本场考试", "message": "本场考试已交卷", "next": "detail"}
    app = (
        db.query(EntryApplication)
        .filter(EntryApplication.exam_id == exam.id, EntryApplication.phone == phone)
        .first()
    )
    verification = verify_record(db, exam, phone)
    if app and app.status == "rejected":
        return {
            **base,
            "result": "error",
            "title": "无法入场",
            "message": "入场申请未通过核实，请联系监考人员",
            "next": "detail",
        }
    if app and app.status == "approved" and not verification:
        db.add(ExamVerification(exam_id=exam.id, phone=phone, method="approved"))
        db.commit()
        verification = verify_record(db, exam, phone)

    if verification:
        next_page = "answer" if record and record.started_at else "detail"
        return {
            **base,
            "result": "success",
            "title": "核验通过",
            "message": "身份核验成功，可以进入考试",
            "next": next_page,
        }

    if app and app.status == "pending":
        return {
            **base,
            "result": "info",
            "title": "等待核实",
            "message": "入场申请已提交，请等待监考人员核实",
            "next": "detail",
        }

    if is_late(db, exam):
        return {
            **base,
            "result": "error",
            "title": "无法入场",
            "message": f"已超过允许入场时间（开考后 {exam.late_minutes} 分钟内可入场）",
            "next": "detail",
        }

    student, profile = profile_of(db, phone)
    info = profile_info(db, phone)
    in_scope = student_in_scope(db, exam, student)
    if in_scope:
        db.add(ExamVerification(exam_id=exam.id, phone=phone, method="roster"))
        db.commit()
        return {
            **base,
            "result": "success",
            "title": "核验通过",
            "message": "身份核验成功，可以进入考试",
            "next": "detail",
        }
    # 名单外
    if exam.entry_type == "open" and info["complete"]:
        db.add(ExamVerification(exam_id=exam.id, phone=phone, method="open"))
        db.commit()
        return {
            **base,
            "result": "success",
            "title": "核验通过",
            "message": "本场考试开放入场，已为您开通考试权限",
            "next": "detail",
        }
    return {
        **base,
        "result": "warning",
        "title": "身份信息未匹配",
        "message": "未在名单中匹配到您的信息，请完善基本信息后提交入场申请",
        "next": "supplement",
        "need_profile": not info["complete"],
        "entry_type": exam.entry_type,
        "name": info["name"],
        "org_id": info["org_id"],
    }


@router.post("/exams/{exam_id}/supplement")
def supplement(
    exam_id: int,
    body: SupplementBody,
    cand: dict = Depends(get_current_candidate),
    db: Session = Depends(get_db),
):
    phone = cand["phone"]
    exam = get_exam(db, exam_id)
    if exam_status(exam) == "ended":
        raise HTTPException(status_code=400, detail="考试已结束")
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="请输入姓名")
    if len(name) > 20:
        raise HTTPException(status_code=400, detail="姓名不能超过20个字符")
    org = db.get(Org, body.org_id)
    if not org or org.status != "enabled":
        raise HTTPException(status_code=400, detail="请选择所属机构")

    # 双端信息同步：已有档案时同步更新学生档案，否则保存待建档信息
    student = db.query(Student).filter(Student.phone == phone).first()
    if student:
        student.name, student.org_id = name, org.id
    else:
        cp = db.query(CandidateProfile).filter(CandidateProfile.phone == phone).first()
        if not cp:
            cp = CandidateProfile(phone=phone)
            db.add(cp)
        cp.name, cp.org_id = name, org.id

    if exam_status(exam) != "ongoing":
        db.commit()
        return {"message": "信息已保存，开考后可继续入场", "state": "saved"}

    if student_in_scope(db, exam, student):
        if not verify_record(db, exam, phone):
            db.add(ExamVerification(exam_id=exam.id, phone=phone, method="roster"))
        db.commit()
        return {"message": "信息核验通过，可以进入考试", "state": "verified"}

    if exam.entry_type == "open":
        if not verify_record(db, exam, phone):
            db.add(ExamVerification(exam_id=exam.id, phone=phone, method="open"))
        db.commit()
        return {"message": "信息已完善，可以进入考试", "state": "verified"}

    app = (
        db.query(EntryApplication)
        .filter(EntryApplication.exam_id == exam.id, EntryApplication.phone == phone)
        .first()
    )
    if not app:
        app = EntryApplication(exam_id=exam.id, phone=phone, student_id=student.id if student else None)
        db.add(app)
    app.name = name
    app.org_name = org.name
    app.status = "pending"
    db.commit()
    return {"message": "入场申请已提交，请等待核实", "state": "pending"}


@router.get("/exams/{exam_id}/entry")
def entry_status(exam_id: int, cand: dict = Depends(get_current_candidate), db: Session = Depends(get_db)):
    exam = get_exam(db, exam_id)
    return candidate_entry_text(db, exam, cand["phone"])


# ---------------------------------------------------------------- 答题


def paper_for_candidate(db: Session, exam: Exam, record: ExamRecord) -> list[dict]:
    rows = (
        db.query(PaperQuestion)
        .filter(PaperQuestion.paper_id == exam.paper_id)
        .order_by(PaperQuestion.sort)
        .all()
    )
    by_id = {r.question_id: r for r in rows}
    order = record.question_order or [r.question_id for r in rows]
    questions = []
    for no, qid in enumerate(order, start=1):
        r = by_id.get(qid)
        if not r:
            continue
        q = r.question
        display_keys = (record.option_orders or {}).get(str(qid))
        options = q.options or []
        if display_keys:
            om = {o["key"]: o for o in options}
            options = [om[k] for k in display_keys if k in om]
        questions.append(
            {
                "no": no,
                "id": q.id,
                "type": q.type,
                "type_label": TYPE_SHORT.get(q.type, q.type),
                "stem": q.stem,
                "images": q.images or [],
                "options": options,
                "score": r.score,
            }
        )
    return questions


def make_record(db: Session, exam: Exam, phone: str, info: dict) -> ExamRecord:
    rows = (
        db.query(PaperQuestion)
        .filter(PaperQuestion.paper_id == exam.paper_id)
        .order_by(PaperQuestion.sort)
        .all()
    )
    order = [r.question_id for r in rows]
    if exam.random_question:
        random.shuffle(order)
    option_orders = {}
    if exam.random_option:
        for r in rows:
            keys = [o["key"] for o in (r.question.options or [])]
            random.shuffle(keys)
            option_orders[str(r.question_id)] = keys
    total, full = paper_total(db, exam)
    record = ExamRecord(
        exam_id=exam.id,
        phone=phone,
        name=info["name"],
        org_name=info["org_name"],
        started_at=datetime.now().replace(microsecond=0),
        total_count=total,
        total_score=full,
        answers={},
        marked=[],
        question_order=order,
        option_orders=option_orders,
    )
    db.add(record)
    db.flush()
    return record


@router.post("/exams/{exam_id}/start")
def start_exam(exam_id: int, cand: dict = Depends(get_current_candidate), db: Session = Depends(get_db)):
    phone = cand["phone"]
    exam = get_exam(db, exam_id)
    ok, message, extra = can_take(db, exam, phone)
    if not ok:
        raise HTTPException(status_code=400, detail=message)
    record = extra["record"]
    info = profile_info(db, phone)
    if not record:
        record = make_record(db, exam, phone, info)
        db.commit()
    now = datetime.now()
    remaining = int((exam.end_time - now).total_seconds())
    if remaining <= 0:
        raise HTTPException(status_code=400, detail="考试已结束")
    return {
        "exam": {
            "id": exam.id,
            "name": exam.name,
            "start_time": fmt(exam.start_time),
            "end_time": fmt(exam.end_time),
            "end_at": exam.end_time.isoformat(),
            "anti_switch": exam.anti_switch,
            "switch_threshold": exam.switch_threshold,
            "switch_rule": exam.switch_rule,
            "allow_early_submit": exam.allow_early_submit,
            "random_option": exam.random_option,
            "total_score": record.total_score,
            "question_count": record.total_count,
        },
        "record": {
            "id": record.id,
            "answers": record.answers or {},
            "marked": record.marked or [],
            "started_at": fmt(record.started_at),
            "switch_count": record.switch_count,
            "remaining_seconds": remaining,
        },
        "server_time": fmt(now),
        "questions": paper_for_candidate(db, exam, record),
    }


@router.post("/exams/{exam_id}/save")
def save_progress(
    exam_id: int,
    body: SaveBody,
    cand: dict = Depends(get_current_candidate),
    db: Session = Depends(get_db),
):
    phone = cand["phone"]
    exam = get_exam(db, exam_id)
    record = db.query(ExamRecord).filter(ExamRecord.exam_id == exam_id, ExamRecord.phone == phone).first()
    if not record or not record.started_at:
        raise HTTPException(status_code=400, detail="尚未进入考试")
    if record.submitted_at:
        raise HTTPException(status_code=400, detail="考试已交卷")
    if exam_status(exam) != "ongoing":
        raise HTTPException(status_code=400, detail="考试已结束")
    record.answers = body.answers
    record.marked = body.marked
    db.commit()
    return {"message": "已保存", "saved_at": fmt(datetime.now())}


def grade(db: Session, exam: Exam, record: ExamRecord) -> None:
    rows = (
        db.query(PaperQuestion).filter(PaperQuestion.paper_id == exam.paper_id).all()
    )
    score = 0
    correct = 0
    for r in rows:
        user = [str(a) for a in (record.answers or {}).get(str(r.question_id), [])]
        right = [str(a) for a in (r.question.answer or [])]
        if sorted(user) == sorted(right) and len(right) > 0:
            score += r.score
            correct += 1
    record.score = score
    record.correct_count = correct
    record.total_count = len(rows)
    record.total_score = sum(r.score for r in rows)


@router.post("/exams/{exam_id}/submit")
def submit_exam(
    exam_id: int,
    body: SubmitBody,
    cand: dict = Depends(get_current_candidate),
    db: Session = Depends(get_db),
):
    phone = cand["phone"]
    exam = get_exam(db, exam_id)
    record = db.query(ExamRecord).filter(ExamRecord.exam_id == exam_id, ExamRecord.phone == phone).first()
    if not record or not record.started_at:
        raise HTTPException(status_code=400, detail="尚未进入考试")
    if record.submitted_at:
        return {"message": "已交卷", "score": record.score}
    submit_type = body.submit_type if body.submit_type in ("normal", "timeout", "violation") else "normal"
    now = datetime.now().replace(microsecond=0)
    if exam_status(exam) == "ended" and submit_type == "normal":
        submit_type = "timeout"
    record.answers = body.answers
    record.marked = body.marked
    grade(db, exam, record)
    record.submitted_at = now
    record.duration_seconds = int((now - record.started_at).total_seconds()) if record.started_at else 0
    record.submit_type = submit_type
    db.commit()
    return {
        "message": "交卷成功",
        "score": record.score,
        "score_available": score_published(exam, record),
        "submit_type": submit_type,
    }


@router.post("/exams/{exam_id}/switch")
def report_switch(
    exam_id: int,
    body: SwitchBody,
    cand: dict = Depends(get_current_candidate),
    db: Session = Depends(get_db),
):
    phone = cand["phone"]
    exam = get_exam(db, exam_id)
    record = db.query(ExamRecord).filter(ExamRecord.exam_id == exam_id, ExamRecord.phone == phone).first()
    if not record or record.submitted_at:
        return {"switch_count": 0, "auto_submitted": False}
    record.switch_count += 1
    record.answers = body.answers
    record.marked = body.marked
    auto = False
    if exam.anti_switch and exam.switch_rule == "auto_submit" and record.switch_count > exam.switch_threshold:
        grade(db, exam, record)
        now = datetime.now().replace(microsecond=0)
        record.submitted_at = now
        record.submit_type = "violation"
        record.duration_seconds = int((now - record.started_at).total_seconds())
        auto = True
    db.commit()
    return {
        "switch_count": record.switch_count,
        "threshold": exam.switch_threshold,
        "rule": exam.switch_rule,
        "auto_submitted": auto,
        "message": "切屏行为已记录，超过阈值将自动交卷" if not auto else "切屏次数超过限制，已自动交卷",
    }


@router.get("/exams/{exam_id}/result")
def exam_result(exam_id: int, cand: dict = Depends(get_current_candidate), db: Session = Depends(get_db)):
    phone = cand["phone"]
    exam = get_exam(db, exam_id)
    record = db.query(ExamRecord).filter(ExamRecord.exam_id == exam_id, ExamRecord.phone == phone).first()
    if not record or not record.submitted_at:
        raise HTTPException(status_code=400, detail="暂无成绩")
    if not score_published(exam, record):
        return {
            "available": False,
            "message": "成绩将在考试结束后发布" if exam.score_publish == "after_end" else "成绩暂未发布",
            "exam_name": exam.name,
        }
    rows = (
        db.query(PaperQuestion)
        .filter(PaperQuestion.paper_id == exam.paper_id)
        .order_by(PaperQuestion.sort)
        .all()
    )
    by_id = {r.question_id: r for r in rows}
    order = record.question_order or [r.question_id for r in rows]
    questions = []
    for no, qid in enumerate(order, start=1):
        r = by_id.get(qid)
        if not r:
            continue
        q = r.question
        user = [str(a) for a in (record.answers or {}).get(str(qid), [])]
        questions.append(
            {
                "no": no,
                "id": q.id,
                "type": q.type,
                "type_label": TYPE_SHORT.get(q.type, q.type),
                "stem": q.stem,
                "options": q.options or [],
                "images": q.images or [],
                "answer": q.answer or [],
                "user_answer": user,
                "correct": sorted(user) == sorted([str(a) for a in (q.answer or [])]),
                "score": r.score,
                "analysis": q.analysis or "",
            }
        )
    better = (
        db.query(ExamRecord)
        .filter(
            ExamRecord.exam_id == exam_id,
            ExamRecord.submitted_at.isnot(None),
            ExamRecord.score > record.score,
        )
        .count()
    )
    rank = better + 1
    total_people = (
        db.query(ExamRecord)
        .filter(ExamRecord.exam_id == exam_id, ExamRecord.submitted_at.isnot(None))
        .count()
    )
    return {
        "available": True,
        "exam_id": exam.id,
        "exam_name": exam.name,
        "student_name": record.name,
        "org_name": record.org_name,
        "score": record.score,
        "total_score": record.total_score,
        "correct_count": record.correct_count,
        "total_count": record.total_count,
        "duration_seconds": record.duration_seconds,
        "submit_type": record.submit_type,
        "submitted_at": fmt(record.submitted_at),
        "rank": rank,
        "rank_total": total_people,
        "questions": questions,
    }


@router.get("/records")
def my_records(cand: dict = Depends(get_current_candidate), db: Session = Depends(get_db)):
    phone = cand["phone"]
    records = (
        db.query(ExamRecord)
        .filter(ExamRecord.phone == phone)
        .order_by(ExamRecord.started_at.desc())
        .all()
    )
    items = []
    for r in records:
        exam = db.get(Exam, r.exam_id)
        if not exam or not exam.published:
            continue
        published = score_published(exam, r)
        items.append(
            {
                "exam_id": exam.id,
                "exam_name": exam.name,
                "start_time": fmt(exam.start_time),
                "end_time": fmt(exam.end_time),
                "submitted_at": fmt(r.submitted_at),
                "submitted": bool(r.submitted_at),
                "score": r.score if published else None,
                "total_score": r.total_score,
                "score_available": published,
                "status": exam_status(exam),
                "submit_type": r.submit_type,
            }
        )
    return {"items": items}
