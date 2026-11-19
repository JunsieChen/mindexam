from datetime import datetime

from sqlalchemy.orm import Query

TIME_FMT = "%Y-%m-%d %H:%M:%S"
MIN_FMT = "%Y-%m-%d %H:%M"


def fmt(dt: datetime | None) -> str | None:
    return dt.strftime(TIME_FMT) if dt else None


def fmt_min(dt: datetime | None) -> str | None:
    return dt.strftime(MIN_FMT) if dt else None


def paginate(query: Query, page: int, page_size: int) -> dict:
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return {"items": items, "total": total, "page": page, "page_size": page_size}


def mask_phone(phone: str) -> str:
    if phone and len(phone) == 11:
        return f"{phone[:3]}****{phone[-4:]}"
    return phone


def exam_status(exam, now: datetime | None = None) -> str:
    now = now or datetime.now()
    if not exam.published:
        return "draft"
    if exam.manual_end or now >= exam.end_time:
        return "ended"
    if now < exam.start_time:
        return "not_started"
    return "ongoing"


QUIZ_TYPE_LABEL = {"single": "单选题", "multiple": "多选题", "judge": "判断题"}
QUIZ_TYPE_SHORT = {"single": "单选", "multiple": "多选", "judge": "判断"}
