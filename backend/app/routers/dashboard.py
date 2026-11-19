from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_admin
from ..models import (
    Account,
    EntryApplication,
    Exam,
    ExamOrg,
    Org,
    Question,
    QuestionCategory,
    Syllabus,
    Paper,
    Student,
)
from ..services import auto_expire_applications, exam_status, syllabus_stats
from ..utils.common import fmt

router = APIRouter(prefix="/api/admin/dashboard", tags=["dashboard"])


@router.get("")
def dashboard(db: Session = Depends(get_db), _: Account = Depends(get_current_admin)):
    auto_expire_applications(db)

    exams = db.query(Exam).all()
    exam_counts = {"draft": 0, "not_started": 0, "ongoing": 0, "ended": 0}
    pending = 0
    for e in exams:
        st = exam_status(e)
        exam_counts[st] += 1
        if st != "ended":
            pending += (
                db.query(EntryApplication)
                .filter(EntryApplication.exam_id == e.id, EntryApplication.status == "pending")
                .count()
            )

    q_total = db.query(Question).count()
    q_enabled = db.query(Question).filter(Question.status == "enabled").count()
    q_disabled = q_total - q_enabled
    from ..models import PaperQuestion

    q_ref = (
        db.query(func.count(func.distinct(PaperQuestion.question_id)))
        .join(Paper, Paper.id == PaperQuestion.paper_id)
        .filter(Paper.ref_exam.is_(True))
        .scalar()
        or 0
    )

    papers = db.query(Paper).all()
    p_counts = {"draft": 0, "enabled": 0, "disabled": 0, "ref": 0}
    for p in papers:
        p_counts[p.status] = p_counts.get(p.status, 0) + 1
        if p.ref_exam:
            p_counts["ref"] += 1

    syllabi = db.query(Syllabus).all()
    s_counts = {"draft": 0, "enabled": 0, "disabled": 0}
    for s in syllabi:
        s_counts[s.status] = s_counts.get(s.status, 0) + 1

    students = db.query(Student).all()
    orgs = db.query(Org).all()
    org_map = {o.id: o for o in orgs}
    dist: dict[str, dict] = {}
    for o in orgs:
        dist[o.name] = {"name": o.name, "status": o.status, "count": 0}
    for s in students:
        org = org_map.get(s.org_id)
        if org:
            dist[org.name]["count"] += 1
        elif s.org_id is None:
            dist.setdefault("未分配机构", {"name": "未分配机构", "status": "disabled", "count": 0})[
                "count"
            ] += 1
    org_dist = sorted(dist.values(), key=lambda x: x["count"], reverse=True)
    total_students = len(students)
    for row in org_dist:
        row["percent"] = round(row["count"] / total_students * 100, 1) if total_students else 0

    type_dist = []
    for t, label in [("single", "单选题"), ("multiple", "多选题"), ("judge", "判断题")]:
        en = db.query(Question).filter(Question.type == t, Question.status == "enabled").count()
        dis = db.query(Question).filter(Question.type == t, Question.status == "disabled").count()
        type_dist.append(
            {
                "type": t,
                "label": label,
                "enabled": en,
                "disabled": dis,
                "count": en + dis,
                "percent": round((en + dis) / q_total * 100, 1) if q_total else 0,
            }
        )

    reserve = []
    for s in syllabi:
        if s.status == "draft":
            continue
        st = syllabus_stats(db, s)
        reserve.append(
            {
                "id": s.id,
                "name": s.name,
                "status": s.status,
                "count": st["question_count"],
                "coverage": st["coverage"],
            }
        )
    reserve.sort(key=lambda x: x["count"], reverse=True)

    return {
        "pending_applications": pending,
        "cards": {
            "exams": {"total": len(exams), **exam_counts},
            "questions": {"total": q_total, "enabled": q_enabled, "disabled": q_disabled, "ref": q_ref},
            "papers": {
                "total": len(papers),
                "enabled": p_counts.get("enabled", 0),
                "draft": p_counts.get("draft", 0),
                "disabled": p_counts.get("disabled", 0),
                "ref": p_counts["ref"],
            },
            "syllabi": {"total": len(syllabi), **s_counts},
            "students": {"total": total_students, "org_count": len(org_dist)},
        },
        "org_distribution": org_dist,
        "type_distribution": type_dist,
        "syllabus_reserve": reserve,
        "generated_at": fmt(__import__("datetime").datetime.now()),
    }
