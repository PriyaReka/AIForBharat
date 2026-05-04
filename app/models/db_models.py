from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from app.models.database import Base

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
