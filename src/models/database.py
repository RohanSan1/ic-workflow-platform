from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Enum as SQLEnum, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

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

    id = Column(Integer, primary_key=True)
    deal_name = Column(String(200), nullable=False)
    deal_type = Column(String(50))

    target_name = Column(String(200), nullable=False)
    industry = Column(String(100))
    geography = Column(String(100))

    deal_size = Column(Float)
    valuation = Column(Float)
    currency = Column(String(10), default="USD")

    source = Column(String(100))
    originator = Column(String(100))

    status = Column(SQLEnum(DealStatus), default=DealStatus.SUBMITTED)
    current_stage = Column(String(100))
    priority = Column(SQLEnum(TaskPriority), default=TaskPriority.MEDIUM)

    submitted_date = Column(DateTime, default=datetime.utcnow)
    target_close_date = Column(DateTime)
    actual_close_date = Column(DateTime)

    investment_thesis = Column(Text)
    key_risks = Column(JSON)
    key_opportunities = Column(JSON)
    extracted_metrics = Column(JSON)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, onupdate=datetime.utcnow)
    created_by = Column(String(100))

    documents = relationship("Document", back_populates="deal", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="deal", cascade="all, delete-orphan")
    dd_items = relationship("DDItem", back_populates="deal", cascade="all, delete-orphan")
    ic_decisions = relationship("ICDecision", back_populates="deal", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="deal", cascade="all, delete-orphan")
    alerts = relationship("MonitoringAlert", back_populates="deal", cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True)
    deal_id = Column(Integer, ForeignKey("deals.id"), nullable=False)

    filename = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)
    file_size = Column(Integer)
    file_type = Column(String(50))
    document_type = Column(SQLEnum(DocumentType))

    is_processed = Column(Boolean, default=False)
    processing_status = Column(String(50))
    processing_started_at = Column(DateTime)
    processing_completed_at = Column(DateTime)
    processing_error = Column(Text)

    raw_text = Column(Text)
    structured_data = Column(JSON)
    embedding_ids = Column(JSON)

    uploaded_at = Column(DateTime, default=datetime.utcnow)
    uploaded_by = Column(String(100))

    deal = relationship("Deal", back_populates="documents")


class DDItem(Base):
    __tablename__ = "dd_items"

    id = Column(Integer, primary_key=True)
    deal_id = Column(Integer, ForeignKey("deals.id"), nullable=False)

    category = Column(String(100))
    item_name = Column(String(500), nullable=False)
    description = Column(Text)

    required_documents = Column(JSON)
    is_mandatory = Column(Boolean, default=True)

    status = Column(String(50), default="not_started")
    completion_percentage = Column(Float, default=0.0)

    findings = Column(Text)
    red_flags = Column(JSON)
    risk_rating = Column(String(20))

    assigned_to = Column(String(100))
    due_date = Column(DateTime)
    completed_date = Column(DateTime)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, onupdate=datetime.utcnow)

    deal = relationship("Deal", back_populates="dd_items")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True)
    deal_id = Column(Integer, ForeignKey("deals.id"), nullable=False)

    task_type = Column(String(100))
    task_name = Column(String(500), nullable=False)
    description = Column(Text)

    assigned_to = Column(String(100))
    status = Column(String(50), default="pending")
    priority = Column(SQLEnum(TaskPriority), default=TaskPriority.MEDIUM)

    created_at = Column(DateTime, default=datetime.utcnow)
    due_date = Column(DateTime)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    is_overdue = Column(Boolean, default=False)

    depends_on_task_ids = Column(JSON)
    blocks_task_ids = Column(JSON)

    completion_notes = Column(Text)
    completed_by = Column(String(100))

    deal = relationship("Deal", back_populates="tasks")


class ICDecision(Base):
    __tablename__ = "ic_decisions"

    id = Column(Integer, primary_key=True)
    deal_id = Column(Integer, ForeignKey("deals.id"), nullable=False)

    meeting_date = Column(DateTime, nullable=False)
    meeting_attendees = Column(JSON)

    decision = Column(String(50))
    vote_results = Column(JSON)
    approval_percentage = Column(Float)

    decision_rationale = Column(Text)
    key_discussion_points = Column(JSON)
    conditions = Column(JSON)

    action_items = Column(JSON)

    created_at = Column(DateTime, default=datetime.utcnow)
    recorded_by = Column(String(100))

    deal = relationship("Deal", back_populates="ic_decisions")


class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True)
    deal_id = Column(Integer, ForeignKey("deals.id"), nullable=False)

    user = Column(String(100), nullable=False)
    comment_text = Column(Text, nullable=False)
    tagged_section = Column(String(100))

    created_at = Column(DateTime, default=datetime.utcnow)
    edited_at = Column(DateTime)

    deal = relationship("Deal", back_populates="comments")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True)

    entity_type = Column(String(50))
    entity_id = Column(Integer)
    action = Column(String(100))

    user = Column(String(100), nullable=False)
    user_role = Column(String(50))

    before_state = Column(JSON)
    after_state = Column(JSON)

    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    ip_address = Column(String(50))
    user_agent = Column(String(500))


class MonitoringAlert(Base):
    __tablename__ = "monitoring_alerts"

    id = Column(Integer, primary_key=True)
    deal_id = Column(Integer, ForeignKey("deals.id"), nullable=True)

    severity = Column(String(20), nullable=False, default="medium")
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    source = Column(String(100), nullable=False, default="monitoring")
    status = Column(String(50), nullable=False, default="open")
    details = Column(JSON)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    resolved_at = Column(DateTime)

    deal = relationship("Deal", back_populates="alerts")
