from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from enum import Enum

class CategoryEnum(str, Enum):
    TECHNICAL_SPECIFICATION = "Technical Specification"
    FINANCIAL_THRESHOLD = "Financial Threshold"
    COMPLIANCE_RULE = "Compliance Rule"
    ELIGIBILITY_CONDITION = "Eligibility Condition"
    DOCUMENT_CHECKLIST = "Document Checklist"
    MANDATORY_CERTIFICATION = "Mandatory Certification"

class Criterion(BaseModel):
    criterion_id: str = Field(..., description="Unique identifier for the criterion")
    category: CategoryEnum = Field(..., description="Category of the criterion")
    description: str = Field(..., description="Detailed description of the requirement")
    is_mandatory: bool = Field(..., description="True if mandatory, False if optional")
    evidence_required: str = Field(..., description="Type of document or evidence needed to prove this criterion")

class EligibilityRules(BaseModel):
    tender_name: str = Field(..., description="Name or title of the tender")
    criteria: List[Criterion] = Field(..., description="List of all extracted eligibility criteria")

class TenderExtractionRequest(BaseModel):
    tender_text: str = Field(..., description="The raw text of the tender document to process")

# --- WEEK 2 SCHEMA ADDITIONS: Evidence Verification Engine ---

class VerdictEnum(str, Enum):
    ELIGIBLE = "Eligible"
    NOT_ELIGIBLE = "Not Eligible"
    MANUAL_REVIEW = "Manual Review"

class Citation(BaseModel):
    document_name: str = Field(..., description="Name of the source document")
    page_number: int = Field(..., description="Page number where evidence was found")
    extracted_text: str = Field(..., description="The exact text or value extracted")

class ExtractedEvidence(BaseModel):
    criterion_id: str = Field(..., description="The criterion this evidence maps to")
    value: str = Field(..., description="The specific value extracted (e.g., '₹6.2 Crore')")
    citation: Citation = Field(..., description="Traceable citation for the evidence")
    confidence_score: float = Field(..., description="Confidence score of the OCR/LLM extraction (0.0 to 1.0)")

class BidderSubmission(BaseModel):
    bidder_name: str = Field(..., description="Name of the bidding entity")
    documents: List[str] = Field(..., description="List of document names submitted")

class CriterionVerification(BaseModel):
    criterion: Criterion = Field(..., description="The criterion being evaluated")
    evidence: Optional[ExtractedEvidence] = Field(None, description="The evidence found for this criterion, if any")
    verdict: VerdictEnum = Field(..., description="Deterministic outcome based on rules")
    reasoning: str = Field(..., description="Explanation of why this verdict was reached")

# --- WEEK 3 SCHEMA ADDITIONS: Procurement Memory Engine & Anomalies ---

class AnomalySeverity(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"

class AnomalyReport(BaseModel):
    anomaly_type: str = Field(..., description="Type of anomaly (e.g., 'Duplicate GST', 'Repeat Failure')")
    severity: AnomalySeverity = Field(..., description="Severity of the anomaly")
    description: str = Field(..., description="Detailed description of the flagged issue")

class VerificationResponse(BaseModel):
    bidder_name: str
    overall_verdict: VerdictEnum
    criterion_evaluations: List[CriterionVerification]
    anomalies_detected: List[AnomalyReport] = Field(default_factory=list, description="Historical anomalies found in memory")

class VerificationRequest(BaseModel):
    rules: EligibilityRules
    submission: BidderSubmission
