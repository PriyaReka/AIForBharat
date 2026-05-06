from sqlalchemy.orm import Session
from app.models.schemas import BidderSubmission, ExtractedEvidence, AnomalyReport, AnomalySeverity, CriterionVerification
from app.models.db_models import EntityRegistration, FlaggedDocument, BidderFailure
from typing import List
import re

def run_procurement_memory_checks(
    db: Session, 
    submission: BidderSubmission, 
    extracted_evidences: List[ExtractedEvidence]
) -> List[AnomalyReport]:
    """
    Queries the actual SQL database to find historical anomalies.
    """
    anomalies = []
    
    seen_anomaly_keys = set()

    # 1. Check for Duplicate GST across different entities
    for evidence in extracted_evidences:
        gstin_match = re.search(r"\b\d{2}[A-Z]{5}\d{4}[A-Z]\d[Zz][A-Z0-9]\b", evidence.value or "")
        if gstin_match:
            gstin = gstin_match.group(0).upper()
            
            # Query Database
            existing_reg = db.query(EntityRegistration).filter(EntityRegistration.gstin == gstin).first()
            
            if existing_reg and existing_reg.registered_bidder_name != submission.bidder_name:
                key = ("Duplicate GST Registration", gstin, existing_reg.registered_bidder_name)
                if key not in seen_anomaly_keys:
                    seen_anomaly_keys.add(key)
                    anomalies.append(AnomalyReport(
                        anomaly_type="Duplicate GST Registration",
                        severity=AnomalySeverity.HIGH,
                        description=f"GSTIN {gstin} is already registered to '{existing_reg.registered_bidder_name}'. Potential front company detected."
                    ))
    
    # 2. Check for reuse of flagged certificates
    for doc_name in submission.documents:
        flagged = db.query(FlaggedDocument).filter(FlaggedDocument.document_hash_or_name == doc_name).first()
        if flagged:
            key = ("Repeated Use of Flagged Document", doc_name)
            if key not in seen_anomaly_keys:
                seen_anomaly_keys.add(key)
                anomalies.append(AnomalyReport(
                    anomaly_type="Repeated Use of Flagged Document",
                    severity=AnomalySeverity.MEDIUM,
                    description=f"The document '{doc_name}' has been previously flagged. Reason: {flagged.reason}"
                ))

    # 3. Check for repeated compliance failures
    historical_failures = db.query(BidderFailure).filter(BidderFailure.bidder_name == submission.bidder_name).all()
    failure_keywords = [f.failed_criterion_keyword.lower() for f in historical_failures]
    
    for evidence in extracted_evidences:
        for keyword in failure_keywords:
            if keyword in evidence.criterion_id.lower() or keyword in evidence.value.lower():
                 key = ("Recurring Compliance Issue", keyword)
                 if key not in seen_anomaly_keys:
                    seen_anomaly_keys.add(key)
                    anomalies.append(AnomalyReport(
                        anomaly_type="Recurring Compliance Issue",
                        severity=AnomalySeverity.LOW,
                        description=f"Bidder has a history of failing criteria related to '{keyword}'."
                    ))
                 break

    return anomalies

def save_evaluation_to_memory(
    db: Session,
    submission: BidderSubmission,
    extracted_evidences: List[ExtractedEvidence],
    criterion_evaluations: List[CriterionVerification] # Actual models, not dicts
):
    """
    Saves the results of an evaluation to the database so memory grows organically.
    """
    # 1. Save GSTINs
    for evidence in extracted_evidences:
        gstin_match = re.search(r"\b\d{2}[A-Z]{5}\d{4}[A-Z]\d[Zz][A-Z0-9]\b", evidence.value or "")
        if gstin_match:
            gstin = gstin_match.group(0).upper()
            existing_reg = db.query(EntityRegistration).filter(EntityRegistration.gstin == gstin).first()
            if not existing_reg:
                new_reg = EntityRegistration(gstin=gstin, registered_bidder_name=submission.bidder_name)
                db.add(new_reg)
                
    # 2. Save Failures / Flagged Documents
    for evaluation in criterion_evaluations:
        if evaluation.verdict.value != "Eligible":
            # Save the failure keyword
            db.add(BidderFailure(
                bidder_name=submission.bidder_name,
                failed_criterion_keyword=evaluation.criterion.criterion_id
            ))
            
            # Flag the document if it was deemed Not Eligible or Manual Review with low confidence
            if evaluation.evidence and evaluation.evidence.citation:
                doc_name = evaluation.evidence.citation.document_name
                # Avoid duplicates
                existing_flag = db.query(FlaggedDocument).filter(FlaggedDocument.document_hash_or_name == doc_name).first()
                if not existing_flag:
                    db.add(FlaggedDocument(
                        document_hash_or_name=doc_name,
                        reason=evaluation.reasoning
                    ))
                    
    db.commit()
