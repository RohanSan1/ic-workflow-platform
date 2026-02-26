from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum as SQLEnum, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.base import Base


class DealStatus(str, enum.Enum):
    SUBMITTED = "submitted"
    ANALYST_REVIEW = "analyst_review"
    RISK_REVIEW = "risk_review"
    LEGAL_REVIEW = "legal_review"
    IC_PENDING = "ic_pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ON_HOLD = "on_hold"


class DocumentType(str, enum.Enum):
    PITCH_DECK = "pitch_deck"
    OFFERING_MEMO = "offering_memo"
    FINANCIAL_STATEMENTS = "financial_statements"
    LEGAL_DOCS = "legal_docs"
    DD_QUESTIONNAIRE = "dd_questionnaire"
    IC_MEMO = "ic_memo"
    OTHER = "other"


class TaskPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class Deal(Base):
    __tablename__ = "deals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    deal_name: Mapped[str] = mapped_column(String(200), nullable=False)
    deal_type: Mapped[str | None] = mapped_column(String(50))

    target_name: Mapped[str] = mapped_column(String(200), nullable=False)
    industry: Mapped[str | None] = mapped_column(String(100))
    geography: Mapped[str | None] = mapped_column(String(100))

    deal_size: Mapped[float | None] = mapped_column(Float)
    valuation: Mapped[float | None] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(10), default="USD")

    source: Mapped[str | None] = mapped_column(String(100))
    originator: Mapped[str | None] = mapped_column(String(100))

    status: Mapped[DealStatus] = mapped_column(SQLEnum(DealStatus), default=DealStatus.SUBMITTED)
    current_stage: Mapped[str | None] = mapped_column(String(100))
    priority: Mapped[TaskPriority] = mapped_column(SQLEnum(TaskPriority), default=TaskPriority.MEDIUM)

    submitted_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    target_close_date: Mapped[datetime | None] = mapped_column(DateTime)
    actual_close_date: Mapped[datetime | None] = mapped_column(DateTime)

    investment_thesis: Mapped[str | None] = mapped_column(Text)
    key_risks: Mapped[list[str] | None] = mapped_column(JSON)
    key_opportunities: Mapped[list[str] | None] = mapped_column(JSON)
    extracted_metrics: Mapped[dict | None] = mapped_column(JSON)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, onupdate=datetime.utcnow)
    created_by: Mapped[str | None] = mapped_column(String(100))

    documents: Mapped[list[Document]] = relationship(back_populates="deal", cascade="all, delete-orphan")
    tasks: Mapped[list[Task]] = relationship(back_populates="deal", cascade="all, delete-orphan")
    dd_items: Mapped[list[DDItem]] = relationship(back_populates="deal", cascade="all, delete-orphan")
    ic_decisions: Mapped[list[ICDecision]] = relationship(back_populates="deal", cascade="all, delete-orphan")
    comments: Mapped[list[Comment]] = relationship(back_populates="deal", cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    deal_id: Mapped[int] = mapped_column(ForeignKey("deals.id"), nullable=False)

    filename: Mapped[str] = mapped_column(String(500), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_size: Mapped[int | None] = mapped_column(Integer)
    file_type: Mapped[str | None] = mapped_column(String(50))
    document_type: Mapped[DocumentType | None] = mapped_column(SQLEnum(DocumentType))

    is_processed: Mapped[bool] = mapped_column(Boolean, default=False)
    processing_status: Mapped[str | None] = mapped_column(String(50))
    processing_started_at: Mapped[datetime | None] = mapped_column(DateTime)
    processing_completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    processing_error: Mapped[str | None] = mapped_column(Text)

    raw_text: Mapped[str | None] = mapped_column(Text)
    structured_data: Mapped[dict | None] = mapped_column(JSON)
    embedding_ids: Mapped[list[str] | None] = mapped_column(JSON)

    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    uploaded_by: Mapped[str | None] = mapped_column(String(100))

    deal: Mapped[Deal] = relationship(back_populates="documents")


class DDItem(Base):
    __tablename__ = "dd_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    deal_id: Mapped[int] = mapped_column(ForeignKey("deals.id"), nullable=False)

    category: Mapped[str | None] = mapped_column(String(100))
    item_name: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    required_documents: Mapped[list[str] | None] = mapped_column(JSON)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True)

    status: Mapped[str | None] = mapped_column(String(50), default="not_started")
    completion_percentage: Mapped[float] = mapped_column(Float, default=0.0)

    findings: Mapped[str | None] = mapped_column(Text)
    red_flags: Mapped[list[str] | None] = mapped_column(JSON)
    risk_rating: Mapped[str | None] = mapped_column(String(20))

    assigned_to: Mapped[str | None] = mapped_column(String(100))
    due_date: Mapped[datetime | None] = mapped_column(DateTime)
    completed_date: Mapped[datetime | None] = mapped_column(DateTime)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, onupdate=datetime.utcnow)

    deal: Mapped[Deal] = relationship(back_populates="dd_items")


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    deal_id: Mapped[int] = mapped_column(ForeignKey("deals.id"), nullable=False)

    task_type: Mapped[str | None] = mapped_column(String(100))
    task_name: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    assigned_to: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str | None] = mapped_column(String(50), default="pending")
    priority: Mapped[TaskPriority] = mapped_column(SQLEnum(TaskPriority), default=TaskPriority.MEDIUM)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    due_date: Mapped[datetime | None] = mapped_column(DateTime)
    started_at: Mapped[datetime | None] = mapped_column(DateTime)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    is_overdue: Mapped[bool] = mapped_column(Boolean, default=False)

    depends_on_task_ids: Mapped[list[int] | None] = mapped_column(JSON)
    blocks_task_ids: Mapped[list[int] | None] = mapped_column(JSON)

    completion_notes: Mapped[str | None] = mapped_column(Text)
    completed_by: Mapped[str | None] = mapped_column(String(100))

    deal: Mapped[Deal] = relationship(back_populates="tasks")


class ICDecision(Base):
    __tablename__ = "ic_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    deal_id: Mapped[int] = mapped_column(ForeignKey("deals.id"), nullable=False)

    meeting_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    meeting_attendees: Mapped[list[str] | None] = mapped_column(JSON)

    decision: Mapped[str | None] = mapped_column(String(50))
    vote_results: Mapped[dict | None] = mapped_column(JSON)
    approval_percentage: Mapped[float | None] = mapped_column(Float)

    decision_rationale: Mapped[str | None] = mapped_column(Text)
    key_discussion_points: Mapped[list[str] | None] = mapped_column(JSON)
    conditions: Mapped[list[str] | None] = mapped_column(JSON)

    action_items: Mapped[list[str] | None] = mapped_column(JSON)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    recorded_by: Mapped[str | None] = mapped_column(String(100))

    deal: Mapped[Deal] = relationship(back_populates="ic_decisions")


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    deal_id: Mapped[int] = mapped_column(ForeignKey("deals.id"), nullable=False)

    user: Mapped[str] = mapped_column(String(100), nullable=False)
    comment_text: Mapped[str] = mapped_column(Text, nullable=False)
    tagged_section: Mapped[str | None] = mapped_column(String(100))

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    edited_at: Mapped[datetime | None] = mapped_column(DateTime)

    deal: Mapped[Deal] = relationship(back_populates="comments")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    entity_type: Mapped[str] = mapped_column(String(50))
    entity_id: Mapped[int] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(String(100))

    user: Mapped[str] = mapped_column(String(100), nullable=False)
    user_role: Mapped[str | None] = mapped_column(String(50))

    before_state: Mapped[dict | None] = mapped_column(JSON)
    after_state: Mapped[dict | None] = mapped_column(JSON)

    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    ip_address: Mapped[str | None] = mapped_column(String(50))
    user_agent: Mapped[str | None] = mapped_column(String(500))
