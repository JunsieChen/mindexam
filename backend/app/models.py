from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def now() -> datetime:
    return datetime.now().replace(microsecond=0)


class Org(Base):
    __tablename__ = "org"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(10), default="enabled")  # enabled / disabled
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)


class Role(Base):
    __tablename__ = "role"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(10), default="enabled")
    menu_perms: Mapped[list] = mapped_column(JSON, default=list)
    all_orgs: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

    orgs: Mapped[list["RoleOrg"]] = relationship(back_populates="role", cascade="all, delete-orphan")


class RoleOrg(Base):
    __tablename__ = "role_org"
    __table_args__ = (UniqueConstraint("role_id", "org_id", name="uk_role_org"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("role.id", ondelete="CASCADE"))
    org_id: Mapped[int] = mapped_column(ForeignKey("org.id", ondelete="CASCADE"))

    role: Mapped[Role] = relationship(back_populates="orgs")


class Account(Base):
    __tablename__ = "account"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(20), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role_id: Mapped[int | None] = mapped_column(ForeignKey("role.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(10), default="enabled")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

    role: Mapped[Role | None] = relationship()


class Student(Base):
    __tablename__ = "student"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(20), nullable=False)
    phone: Mapped[str] = mapped_column(String(11), unique=True, nullable=False)
    org_id: Mapped[int | None] = mapped_column(ForeignKey("org.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

    org: Mapped[Org | None] = relationship()


class CandidateProfile(Base):
    """考生端提交的待建档信息（完善信息 ≠ 建档）"""

    __tablename__ = "candidate_profile"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    phone: Mapped[str] = mapped_column(String(11), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(20), nullable=False)
    org_id: Mapped[int | None] = mapped_column(ForeignKey("org.id", ondelete="SET NULL"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

    org: Mapped[Org | None] = relationship()


class Syllabus(Base):
    __tablename__ = "syllabus"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    level: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(10), default="draft")  # draft/enabled/disabled
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

    categories: Mapped[list["Category"]] = relationship(
        back_populates="syllabus", cascade="all, delete-orphan"
    )


class Category(Base):
    __tablename__ = "category"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    syllabus_id: Mapped[int] = mapped_column(ForeignKey("syllabus.id", ondelete="CASCADE"))
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("category.id", ondelete="CASCADE"), nullable=True)
    name: Mapped[str] = mapped_column(String(30), nullable=False)
    level: Mapped[int] = mapped_column(Integer, nullable=False)
    sort: Mapped[int] = mapped_column(Integer, default=0)

    syllabus: Mapped[Syllabus] = relationship(back_populates="categories")


class Question(Base):
    __tablename__ = "question"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    type: Mapped[str] = mapped_column(String(10), nullable=False)  # single/multiple/judge
    stem: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list] = mapped_column(JSON, default=list)
    answer: Mapped[list] = mapped_column(JSON, default=list)
    analysis: Mapped[str] = mapped_column(Text, default="")
    images: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(10), default="enabled")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

    links: Mapped[list["QuestionCategory"]] = relationship(
        back_populates="question", cascade="all, delete-orphan"
    )


class QuestionCategory(Base):
    __tablename__ = "question_category"
    __table_args__ = (UniqueConstraint("question_id", "category_id", name="uk_question_category"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("question.id", ondelete="CASCADE"))
    category_id: Mapped[int] = mapped_column(ForeignKey("category.id", ondelete="CASCADE"))
    syllabus_id: Mapped[int] = mapped_column(ForeignKey("syllabus.id", ondelete="CASCADE"))

    question: Mapped[Question] = relationship(back_populates="links")
    category: Mapped[Category] = relationship()


class Paper(Base):
    __tablename__ = "paper"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    syllabus_id: Mapped[int] = mapped_column(ForeignKey("syllabus.id"))
    status: Mapped[str] = mapped_column(String(10), default="draft")
    mode: Mapped[str] = mapped_column(String(10), default="random")  # random/manual
    category_ids: Mapped[list] = mapped_column(JSON, default=list)
    type_config: Mapped[dict] = mapped_column(JSON, default=dict)
    ref_exam: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

    syllabus: Mapped[Syllabus] = relationship()
    questions: Mapped[list["PaperQuestion"]] = relationship(
        back_populates="paper", cascade="all, delete-orphan", order_by="PaperQuestion.sort"
    )


class PaperQuestion(Base):
    __tablename__ = "paper_question"
    __table_args__ = (UniqueConstraint("paper_id", "question_id", name="uk_paper_question"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    paper_id: Mapped[int] = mapped_column(ForeignKey("paper.id", ondelete="CASCADE"))
    question_id: Mapped[int] = mapped_column(ForeignKey("question.id", ondelete="CASCADE"))
    qtype: Mapped[str] = mapped_column(String(10), nullable=False)
    score: Mapped[int] = mapped_column(Integer, default=2)
    sort: Mapped[int] = mapped_column(Integer, default=0)

    paper: Mapped[Paper] = relationship(back_populates="questions")
    question: Mapped[Question] = relationship()


class Exam(Base):
    __tablename__ = "exam"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    paper_id: Mapped[int] = mapped_column(ForeignKey("paper.id"))
    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    org_scope_all: Mapped[bool] = mapped_column(Boolean, default=True)
    entry_type: Mapped[str] = mapped_column(String(20), default="roster")  # roster/open
    late_minutes: Mapped[int] = mapped_column(Integer, default=15)
    score_publish: Mapped[str] = mapped_column(String(20), default="after_end")  # after_end/immediate
    anti_switch: Mapped[bool] = mapped_column(Boolean, default=False)
    switch_threshold: Mapped[int] = mapped_column(Integer, default=3)
    switch_rule: Mapped[str] = mapped_column(String(20), default="auto_submit")  # auto_submit/warn
    random_question: Mapped[bool] = mapped_column(Boolean, default=False)
    random_option: Mapped[bool] = mapped_column(Boolean, default=False)
    auto_submit: Mapped[bool] = mapped_column(Boolean, default=True)
    allow_early_submit: Mapped[bool] = mapped_column(Boolean, default=True)
    description: Mapped[str] = mapped_column(String(200), default="")
    published: Mapped[bool] = mapped_column(Boolean, default=False)
    manual_end: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

    paper: Mapped[Paper] = relationship()
    orgs: Mapped[list["ExamOrg"]] = relationship(back_populates="exam", cascade="all, delete-orphan")


class ExamOrg(Base):
    __tablename__ = "exam_org"
    __table_args__ = (UniqueConstraint("exam_id", "org_id", name="uk_exam_org"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exam.id", ondelete="CASCADE"))
    org_id: Mapped[int] = mapped_column(ForeignKey("org.id", ondelete="CASCADE"))

    exam: Mapped[Exam] = relationship(back_populates="orgs")


class EntryApplication(Base):
    __tablename__ = "entry_application"
    __table_args__ = (UniqueConstraint("exam_id", "phone", name="uk_app_exam_phone"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exam.id", ondelete="CASCADE"))
    phone: Mapped[str] = mapped_column(String(11), index=True)
    name: Mapped[str] = mapped_column(String(20), default="")
    org_name: Mapped[str] = mapped_column(String(30), default="")
    student_id: Mapped[int | None] = mapped_column(ForeignKey("student.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending/approved/rejected/expired
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

    exam: Mapped[Exam] = relationship()
    student: Mapped[Student | None] = relationship()


class ExamVerification(Base):
    __tablename__ = "exam_verification"
    __table_args__ = (UniqueConstraint("exam_id", "phone", name="uk_verify_exam_phone"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exam.id", ondelete="CASCADE"))
    phone: Mapped[str] = mapped_column(String(11), index=True)
    method: Mapped[str] = mapped_column(String(20), default="roster")  # roster/open/approved
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class ExamRecord(Base):
    __tablename__ = "exam_record"
    __table_args__ = (UniqueConstraint("exam_id", "phone", name="uk_record_exam_phone"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exam.id", ondelete="CASCADE"))
    phone: Mapped[str] = mapped_column(String(11), index=True)
    name: Mapped[str] = mapped_column(String(20), default="")
    org_name: Mapped[str] = mapped_column(String(30), default="")
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    score: Mapped[int] = mapped_column(Integer, default=0)
    total_score: Mapped[int] = mapped_column(Integer, default=0)
    correct_count: Mapped[int] = mapped_column(Integer, default=0)
    total_count: Mapped[int] = mapped_column(Integer, default=0)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    submit_type: Mapped[str | None] = mapped_column(String(20), nullable=True)  # normal/timeout/violation
    answers: Mapped[dict] = mapped_column(JSON, default=dict)
    marked: Mapped[list] = mapped_column(JSON, default=list)
    question_order: Mapped[list] = mapped_column(JSON, default=list)
    option_orders: Mapped[dict] = mapped_column(JSON, default=dict)
    switch_count: Mapped[int] = mapped_column(Integer, default=0)


class DictType(Base):
    __tablename__ = "dict_type"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(10), default="business")  # business/system
    status: Mapped[str] = mapped_column(String(10), default="enabled")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

    items: Mapped[list["DictItem"]] = relationship(back_populates="type", cascade="all, delete-orphan")


class DictItem(Base):
    __tablename__ = "dict_item"
    __table_args__ = (Index("ix_dict_item_type_sort", "type_id", "sort"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    type_id: Mapped[int] = mapped_column(ForeignKey("dict_type.id", ondelete="CASCADE"))
    label: Mapped[str] = mapped_column(String(30), nullable=False)
    value: Mapped[str] = mapped_column(String(50), nullable=False)
    sort: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(10), default="enabled")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

    type: Mapped[DictType] = relationship(back_populates="items")
