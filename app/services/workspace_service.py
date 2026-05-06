"""Tender workspace orchestration: uploads, extraction audit trail, evaluation persistence."""
from __future__ import annotations

import json
import os
import shutil
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any, List, Optional

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.models.db_models import (
    AnomalyRecord,
    BidderSubmissionRow,
    CriterionEvaluation,
    ExtractionRun,
    OfficerOverride,
    TenderCriterionRow,
    TenderWorkspace,
    UploadedDocument,
)
from app.models.schemas import BidderSubmission, EligibilityRules, VerificationResponse
from app.services.extraction import extract_eligibility_rules
from app.services.ingestion import extract_evidence_from_text
from app.services.parser import parse_document
from app.services.verification import evaluate_submission

UPLOAD_ROOT = Path(__file__).resolve().parents[2] / "uploads"


def ensure_upload_dirs() -> None:
    UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)


def _safe_segment(s: str) -> str:
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in s)[:200]


async def save_upload_bytes(
    tender_id: int,
    filename: str,
    raw: bytes,
    content_type: Optional[str],
    kind: str,
    bidder_id: Optional[int],
    user_id: Optional[int],
    db: Session,
) -> UploadedDocument:
    ensure_upload_dirs()
    sub = f"tender_{tender_id}"
    if bidder_id is not None:
        sub += f"/bidder_{bidder_id}"
    dest_dir = UPLOAD_ROOT / sub
    dest_dir.mkdir(parents=True, exist_ok=True)
    fname = filename or "upload.bin"
    dest_path = dest_dir / _safe_segment(fname)
    dest_path.write_bytes(raw)

    row = UploadedDocument(
        tender_id=tender_id,
        bidder_submission_id=bidder_id,
        filename=fname,
        stored_path=str(dest_path.resolve()),
        mime_type=content_type,
        document_kind=kind,
        uploaded_by_user_id=user_id,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


async def save_upload(
    tender_id: int,
    file: UploadFile,
    kind: str,
    bidder_id: Optional[int],
    user_id: Optional[int],
    db: Session,
) -> UploadedDocument:
    raw = await file.read()
    return await save_upload_bytes(
        tender_id,
        file.filename or "upload.bin",
        raw,
        file.content_type,
        kind,
        bidder_id,
        user_id,
        db,
    )


def sync_criteria_from_rules(db: Session, tender_id: int, rules: EligibilityRules) -> None:
    db.query(TenderCriterionRow).filter(TenderCriterionRow.tender_id == tender_id).delete()
    for c in rules.criteria:
        db.add(
            TenderCriterionRow(
                tender_id=tender_id,
                criterion_id=c.criterion_id,
                category=c.category.value,
                description=c.description,
                is_mandatory=c.is_mandatory,
                evidence_required=c.evidence_required,
                clause_reference=None,
            )
        )
    db.commit()


async def parse_stored_document(filename: str, stored_path: str) -> str:
    data = Path(stored_path).read_bytes()
    bio = BytesIO(data)
    uf = UploadFile(filename=filename, file=bio)
    return await parse_document(uf)


async def extract_rulebook_for_tender(
    db: Session,
    tender: TenderWorkspace,
    file: UploadFile,
    user_id: Optional[int],
) -> EligibilityRules:
    """Parse tender file, run LLM extraction, persist criteria + extraction audit row."""
    raw = await file.read()
    fname = file.filename or "tender.pdf"
    uf = UploadFile(filename=fname, file=BytesIO(raw))
    parsed_text = await parse_document(uf)
    rules = extract_eligibility_rules(parsed_text)

    tender.rulebook_json = rules.model_dump_json()
    tender.status = "rulebook_extracted"
    tender.updated_at = datetime.utcnow()
    sync_criteria_from_rules(db, tender.id, rules)

    doc_row = await save_upload_bytes(
        tender.id,
        fname,
        raw,
        file.content_type,
        "tender_rulebook",
        None,
        user_id,
        db,
    )

    raw_payload: dict[str, Any] = {
        "tender_name": rules.tender_name,
        "criteria": [c.model_dump() for c in rules.criteria],
        "parsed_text_preview": parsed_text[:8000],
    }
    run = ExtractionRun(
        tender_id=tender.id,
        uploaded_document_id=doc_row.id,
        bidder_submission_id=None,
        model_name=os.getenv("EXTRACTION_MODEL_NAME", "groq+instructor"),
        prompt_summary="extract_eligibility_rules",
        raw_output_json=json.dumps(raw_payload, default=str),
        fallback_used="Extracted Tender" in (rules.tender_name or ""),
        confidence_avg=None,
    )
    db.add(run)
    db.commit()
    return rules


async def evaluate_bidder_submission(
    db: Session,
    tender: TenderWorkspace,
    bidder_row: BidderSubmissionRow,
) -> VerificationResponse:
    """
    Parse stored bidder docs, extract evidence with audit row, run deterministic engine,
    persist criterion evaluations + anomalies.
    """
    if tender.status != "rulebook_approved":
        raise ValueError("Rulebook must be approved before evaluation.")
    if not tender.rulebook_json:
        raise ValueError("Rulebook not present for this tender.")

    rules = EligibilityRules.model_validate_json(tender.rulebook_json)

    doc_rows = (
        db.query(UploadedDocument)
        .filter(
            UploadedDocument.bidder_submission_id == bidder_row.id,
            UploadedDocument.document_kind == "bidder_evidence",
        )
        .all()
    )
    if not doc_rows:
        raise ValueError("No bidder documents uploaded.")

    combined_text = ""
    names: List[str] = []
    for dr in doc_rows:
        names.append(dr.filename)
        text = await parse_stored_document(dr.filename, dr.stored_path)
        combined_text += f"\n--- Document: {dr.filename} ---\n" + text

    evidences = extract_evidence_from_text("Combined Submission Files", combined_text, rules)

    evidences_payload = [e.model_dump() for e in evidences]
    avg_conf = (
        sum(e.confidence_score for e in evidences) / len(evidences) if evidences else None
    )
    extraction_run = ExtractionRun(
        tender_id=tender.id,
        uploaded_document_id=None,
        bidder_submission_id=bidder_row.id,
        model_name=os.getenv("EVIDENCE_MODEL_NAME", "groq+instructor"),
        prompt_summary="extract_evidence_from_text",
        raw_output_json=json.dumps(evidences_payload, default=str),
        fallback_used=len(evidences) > 0 and all(e.confidence_score < 0.61 for e in evidences),
        confidence_avg=str(round(avg_conf, 4)) if avg_conf is not None else None,
    )
    db.add(extraction_run)
    db.commit()
    db.refresh(extraction_run)

    submission = BidderSubmission(bidder_name=bidder_row.bidder_name, documents=names)
    response = evaluate_submission(rules, submission, evidences, db)

    # Persist anomalies
    db.query(AnomalyRecord).filter(
        AnomalyRecord.bidder_submission_id == bidder_row.id
    ).delete()
    for a in response.anomalies_detected:
        db.add(
            AnomalyRecord(
                bidder_submission_id=bidder_row.id,
                anomaly_type=a.anomaly_type,
                severity=a.severity.value,
                description=a.description,
            )
        )

    # Persist criterion evaluations (replace prior run for this bidder)
    old_ce = (
        db.query(CriterionEvaluation)
        .filter(CriterionEvaluation.bidder_submission_id == bidder_row.id)
        .all()
    )
    old_ids = [x.id for x in old_ce]
    if old_ids:
        db.query(OfficerOverride).filter(
            OfficerOverride.criterion_evaluation_id.in_(old_ids)
        ).delete(synchronize_session=False)
    db.query(CriterionEvaluation).filter(
        CriterionEvaluation.bidder_submission_id == bidder_row.id
    ).delete(synchronize_session=False)
    for ev in response.criterion_evaluations:
        comp = {
            "verdict": ev.verdict.value,
            "reasoning": ev.reasoning,
            "criterion_id": ev.criterion.criterion_id,
        }
        db.add(
            CriterionEvaluation(
                bidder_submission_id=bidder_row.id,
                criterion_id_ref=ev.criterion.criterion_id,
                evidence_json=json.dumps(ev.evidence.model_dump(), default=str)
                if ev.evidence
                else None,
                comparator_output_json=json.dumps(comp, default=str),
                verdict=ev.verdict.value,
                reasoning=ev.reasoning,
                extraction_run_id=extraction_run.id,
            )
        )

    tender.status = "evaluation"
    db.commit()
    return response


def build_audit_report(db: Session, tender_id: int) -> dict[str, Any]:
    tender = db.query(TenderWorkspace).filter(TenderWorkspace.id == tender_id).first()
    if not tender:
        raise ValueError("Tender not found")

    bidders = db.query(BidderSubmissionRow).filter(BidderSubmissionRow.tender_id == tender_id).all()
    report_bidders: list[dict[str, Any]] = []

    for b in bidders:
        eval_rows = (
            db.query(CriterionEvaluation)
            .filter(CriterionEvaluation.bidder_submission_id == b.id)
            .all()
        )
        anomalies = (
            db.query(AnomalyRecord).filter(AnomalyRecord.bidder_submission_id == b.id).all()
        )
        report_bidders.append(
            {
                "bidder_id": b.id,
                "bidder_name": b.bidder_name,
                "criterion_evaluations": [
                    {
                        "id": er.id,
                        "criterion_id": er.criterion_id_ref,
                        "verdict": er.verdict,
                        "reasoning": er.reasoning,
                        "evidence_json": er.evidence_json,
                        "comparator_output_json": er.comparator_output_json,
                        "extraction_run_id": er.extraction_run_id,
                        "officer_overrides": [
                            {
                                "id": o.id,
                                "officer_user_id": o.officer_user_id,
                                "previous_verdict": o.previous_verdict,
                                "new_verdict": o.new_verdict,
                                "reason": o.reason,
                                "created_at": o.created_at.isoformat()
                                if o.created_at
                                else None,
                            }
                            for o in db.query(OfficerOverride)
                            .filter(
                                OfficerOverride.criterion_evaluation_id == er.id
                            )
                            .all()
                        ],
                    }
                    for er in eval_rows
                ],
                "anomalies": [
                    {"type": a.anomaly_type, "severity": a.severity, "description": a.description}
                    for a in anomalies
                ],
            }
        )

    extraction_runs = (
        db.query(ExtractionRun).filter(ExtractionRun.tender_id == tender_id).all()
    )

    return {
        "tender": {
            "id": tender.id,
            "title": tender.title,
            "reference_no": tender.reference_no,
            "status": tender.status,
            "rulebook_json": tender.rulebook_json,
        },
        "extraction_runs": [
            {
                "id": r.id,
                "model_name": r.model_name,
                "fallback_used": r.fallback_used,
                "raw_output_json": r.raw_output_json,
                "bidder_submission_id": r.bidder_submission_id,
            }
            for r in extraction_runs
        ],
        "bidders": report_bidders,
    }
