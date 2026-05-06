"""
SQLAlchemy models: legacy procurement memory + government-grade audit/workspace tables.
"""
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Boolean,
    Text,
)
from sqlalchemy.orm import relationship
from datetime import datetime
from app.models.database import Base

# --- Legacy procurement memory (retained for backward compatibility) ---


class EntityRegistration(Base):
    """Tracks GSTINs to detect front companies across tenders"""

    __tablename__ = "entity_registrations"

    id = Column(Integer, primary_key=True, index=True)
    gstin = Column(String, unique=True, index=True)
    registered_bidder_name = Column(String)
    first_seen_at = Column(DateTime, default=datetime.utcnow)


class FlaggedDocument(Base):
    """Tracks documents that were previously flagged as invalid/expired"""

    __tablename__ = "flagged_documents"

    id = Column(Integer, primary_key=True, index=True)
    document_hash_or_name = Column(String, unique=True, index=True)
    reason = Column(String)
    flagged_at = Column(DateTime, default=datetime.utcnow)


class BidderFailure(Base):
    """Tracks historical failures of a specific bidder"""

    __tablename__ = "bidder_failures"

    id = Column(Integer, primary_key=True, index=True)
    bidder_name = Column(String, index=True)
    failed_criterion_keyword = Column(String)
    failed_at = Column(DateTime, default=datetime.utcnow)


# --- RBAC ---


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(128), unique=True, index=True, nullable=False)
    email = Column(String(256), unique=True, nullable=True)
    hashed_password = Column(String(256), nullable=False)
    role = Column(String(32), nullable=False, default="public")  # public, officer, admin
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# --- Tender workspace ---


class TenderWorkspace(Base):
    __tablename__ = "tender_workspaces"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(512), nullable=False)
    reference_no = Column(String(128), nullable=True)
    status = Column(
        String(64),
        nullable=False,
        default="draft",
    )  # draft, rulebook_extracted, rulebook_approved, evaluation
    rulebook_json = Column(Text, nullable=True)
    rulebook_approved_at = Column(DateTime, nullable=True)
    approved_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    criteria = relationship("TenderCriterionRow", back_populates="tender", cascade="all, delete-orphan")
    documents = relationship(
        "UploadedDocument",
        back_populates="tender",
        foreign_keys="UploadedDocument.tender_id",
    )
    bidders = relationship("BidderSubmissionRow", back_populates="tender", cascade="all, delete-orphan")


class TenderCriterionRow(Base):
    """Approved or extracted criterion snapshot per tender."""

    __tablename__ = "tender_criteria"

    id = Column(Integer, primary_key=True, index=True)
    tender_id = Column(Integer, ForeignKey("tender_workspaces.id"), nullable=False, index=True)
    criterion_id = Column(String(128), nullable=False)
    category = Column(String(128), nullable=False)
    description = Column(Text, nullable=False)
    is_mandatory = Column(Boolean, nullable=False, default=True)
    evidence_required = Column(Text, nullable=False)
    clause_reference = Column(String(512), nullable=True)

    tender = relationship("TenderWorkspace", back_populates="criteria")


class BidderSubmissionRow(Base):
    __tablename__ = "bidder_submissions"

    id = Column(Integer, primary_key=True, index=True)
    tender_id = Column(Integer, ForeignKey("tender_workspaces.id"), nullable=False, index=True)
    bidder_name = Column(String(512), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    tender = relationship("TenderWorkspace", back_populates="bidders")
    documents = relationship(
        "UploadedDocument",
        back_populates="bidder_submission",
        foreign_keys="UploadedDocument.bidder_submission_id",
    )


class UploadedDocument(Base):
    __tablename__ = "uploaded_documents"

    id = Column(Integer, primary_key=True, index=True)
    tender_id = Column(Integer, ForeignKey("tender_workspaces.id"), nullable=True, index=True)
    bidder_submission_id = Column(Integer, ForeignKey("bidder_submissions.id"), nullable=True, index=True)
    filename = Column(String(512), nullable=False)
    stored_path = Column(String(1024), nullable=False)
    mime_type = Column(String(128), nullable=True)
    document_kind = Column(String(64), nullable=False)  # tender_rulebook, bidder_evidence
    uploaded_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    tender = relationship("TenderWorkspace", back_populates="documents", foreign_keys=[tender_id])
    bidder_submission = relationship(
        "BidderSubmissionRow",
        back_populates="documents",
        foreign_keys=[bidder_submission_id],
    )


class ExtractionRun(Base):
    """LLM / OCR extraction audit trail."""

    __tablename__ = "extraction_runs"

    id = Column(Integer, primary_key=True, index=True)
    tender_id = Column(Integer, ForeignKey("tender_workspaces.id"), nullable=True, index=True)
    uploaded_document_id = Column(Integer, ForeignKey("uploaded_documents.id"), nullable=True)
    bidder_submission_id = Column(Integer, ForeignKey("bidder_submissions.id"), nullable=True, index=True)
    model_name = Column(String(128), nullable=True)
    prompt_summary = Column(Text, nullable=True)
    raw_output_json = Column(Text, nullable=False)
    fallback_used = Column(Boolean, default=False)
    confidence_avg = Column(String(32), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class CriterionEvaluation(Base):
    """Deterministic evaluation trace per criterion per bidder submission."""

    __tablename__ = "criterion_evaluations"

    id = Column(Integer, primary_key=True, index=True)
    bidder_submission_id = Column(Integer, ForeignKey("bidder_submissions.id"), nullable=False, index=True)
    criterion_id_ref = Column(String(128), nullable=False)
    evidence_json = Column(Text, nullable=True)
    comparator_output_json = Column(Text, nullable=True)
    verdict = Column(String(64), nullable=False)
    reasoning = Column(Text, nullable=False)
    extraction_run_id = Column(Integer, ForeignKey("extraction_runs.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    overrides = relationship("OfficerOverride", back_populates="criterion_evaluation", cascade="all, delete-orphan")


class AnomalyRecord(Base):
    __tablename__ = "anomaly_records"

    id = Column(Integer, primary_key=True, index=True)
    bidder_submission_id = Column(Integer, ForeignKey("bidder_submissions.id"), nullable=False, index=True)
    anomaly_type = Column(String(256), nullable=False)
    severity = Column(String(32), nullable=False)
    description = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class OfficerOverride(Base):
    __tablename__ = "officer_overrides"

    id = Column(Integer, primary_key=True, index=True)
    criterion_evaluation_id = Column(Integer, ForeignKey("criterion_evaluations.id"), nullable=False, index=True)
    officer_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    previous_verdict = Column(String(64), nullable=False)
    new_verdict = Column(String(64), nullable=False)
    reason = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    criterion_evaluation = relationship("CriterionEvaluation", back_populates="overrides")


class AuditEvent(Base):
    """Immutable-style audit log for compliance."""

    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String(128), nullable=False)
    payload_json = Column(Text, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    tender_id = Column(Integer, ForeignKey("tender_workspaces.id"), nullable=True, index=True)
    event_ref = Column(String(64), nullable=True, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
