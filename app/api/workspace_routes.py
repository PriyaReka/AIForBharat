"""Tender workspace lifecycle APIs."""
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user_optional, get_current_user, require_roles
from app.models.database import get_db
from app.models.db_models import (
    BidderSubmissionRow,
    CriterionEvaluation,
    OfficerOverride,
    TenderWorkspace,
    User,
)
from app.models.schemas import (
    BidderCreate,
    BidderOut,
    EligibilityRules,
    OverrideRequest,
    TenderCreate,
    TenderOut,
    UserOut,
    VerificationResponse,
)
from app.services.audit_service import log_audit_event
from app.services.workspace_service import (
    build_audit_report,
    evaluate_bidder_submission,
    extract_rulebook_for_tender,
)
from app.services.workspace_service import save_upload as ws_save_upload

router = APIRouter(tags=["tenders"])


def _tender_out(t: TenderWorkspace) -> TenderOut:
    return TenderOut(
        id=t.id,
        title=t.title,
        reference_no=t.reference_no,
        status=t.status,
        created_at=t.created_at.isoformat() if t.created_at else None,
    )


@router.post("/tenders", response_model=TenderOut)
async def create_tender(
    body: TenderCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("officer", "admin")),
):
    tw = TenderWorkspace(title=body.title, reference_no=body.reference_no, status="draft")
    db.add(tw)
    db.commit()
    db.refresh(tw)
    log_audit_event(
        db,
        "tender_workspace_created",
        {"tender_id": tw.id, "title": tw.title},
        user_id=user.id,
        tender_id=tw.id,
    )
    return _tender_out(tw)


@router.get("/tenders", response_model=List[TenderOut])
def list_tenders(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_current_user_optional),
):
    q = db.query(TenderWorkspace).order_by(TenderWorkspace.created_at.desc())
    rows = q.all()
    if user is None or user.role == "public":
        return [_tender_out(t) for t in rows]
    return [_tender_out(t) for t in rows]


@router.get("/tenders/{tender_id}", response_model=dict)
def get_tender(
    tender_id: int,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_current_user_optional),
):
    t = db.query(TenderWorkspace).filter(TenderWorkspace.id == tender_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Tender not found")
    base = {
        "tender": _tender_out(t).model_dump(),
    }
    if user and user.role in ("officer", "admin"):
        crit = [
            {
                "criterion_id": c.criterion_id,
                "category": c.category,
                "description": c.description,
                "is_mandatory": c.is_mandatory,
            }
            for c in t.criteria
        ]
        base["criteria"] = crit
        base["rulebook_extracted"] = t.rulebook_json is not None
    return base


@router.post("/tenders/{tender_id}/rulebook/upload-extract", response_model=EligibilityRules)
async def upload_extract_rulebook(
    tender_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("officer", "admin")),
):
    t = db.query(TenderWorkspace).filter(TenderWorkspace.id == tender_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Tender not found")
    rules = await extract_rulebook_for_tender(db, t, file, user.id)
    log_audit_event(
        db,
        "rulebook_extracted",
        {"tender_id": tender_id, "criteria_count": len(rules.criteria)},
        user_id=user.id,
        tender_id=tender_id,
    )
    return rules


@router.post("/tenders/{tender_id}/rulebook/approve", response_model=TenderOut)
def approve_rulebook(
    tender_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("officer", "admin")),
):
    t = db.query(TenderWorkspace).filter(TenderWorkspace.id == tender_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Tender not found")
    if not t.rulebook_json:
        raise HTTPException(status_code=400, detail="No rulebook extracted yet")
    t.status = "rulebook_approved"
    t.rulebook_approved_at = datetime.utcnow()
    t.approved_by_user_id = user.id
    t.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(t)
    log_audit_event(
        db,
        "rulebook_approved",
        {"tender_id": tender_id},
        user_id=user.id,
        tender_id=tender_id,
    )
    return _tender_out(t)


@router.get("/tenders/{tender_id}/bidders", response_model=List[BidderOut])
def list_bidders(
    tender_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("officer", "admin")),
):
    rows = (
        db.query(BidderSubmissionRow)
        .filter(BidderSubmissionRow.tender_id == tender_id)
        .order_by(BidderSubmissionRow.id.asc())
        .all()
    )
    return [
        BidderOut(id=b.id, tender_id=b.tender_id, bidder_name=b.bidder_name) for b in rows
    ]


@router.post("/tenders/{tender_id}/bidders", response_model=BidderOut)
def add_bidder(
    tender_id: int,
    body: BidderCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("officer", "admin")),
):
    t = db.query(TenderWorkspace).filter(TenderWorkspace.id == tender_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Tender not found")
    b = BidderSubmissionRow(tender_id=tender_id, bidder_name=body.bidder_name)
    db.add(b)
    db.commit()
    db.refresh(b)
    log_audit_event(
        db,
        "bidder_added",
        {"tender_id": tender_id, "bidder_id": b.id, "name": b.bidder_name},
        user_id=user.id,
        tender_id=tender_id,
    )
    return BidderOut(id=b.id, tender_id=b.tender_id, bidder_name=b.bidder_name)


@router.post("/tenders/{tender_id}/bidders/{bidder_id}/documents", response_model=List[str])
async def upload_bidder_documents(
    tender_id: int,
    bidder_id: int,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("officer", "admin")),
):
    b = (
        db.query(BidderSubmissionRow)
        .filter(
            BidderSubmissionRow.id == bidder_id,
            BidderSubmissionRow.tender_id == tender_id,
        )
        .first()
    )
    if not b:
        raise HTTPException(status_code=404, detail="Bidder not found")
    names = []
    for f in files:
        doc = await ws_save_upload(tender_id, f, "bidder_evidence", bidder_id, user.id, db)
        names.append(doc.filename)
    log_audit_event(
        db,
        "bidder_documents_uploaded",
        {"tender_id": tender_id, "bidder_id": bidder_id, "files": names},
        user_id=user.id,
        tender_id=tender_id,
    )
    return names


@router.post(
    "/tenders/{tender_id}/bidders/{bidder_id}/evaluate",
    response_model=VerificationResponse,
)
async def evaluate_bidder(
    tender_id: int,
    bidder_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("officer", "admin")),
):
    t = db.query(TenderWorkspace).filter(TenderWorkspace.id == tender_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Tender not found")
    b = (
        db.query(BidderSubmissionRow)
        .filter(
            BidderSubmissionRow.id == bidder_id,
            BidderSubmissionRow.tender_id == tender_id,
        )
        .first()
    )
    if not b:
        raise HTTPException(status_code=404, detail="Bidder not found")
    try:
        result = await evaluate_bidder_submission(db, t, b)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    log_audit_event(
        db,
        "evaluation_completed",
        {
            "tender_id": tender_id,
            "bidder_id": bidder_id,
            "overall": result.overall_verdict.value,
        },
        user_id=user.id,
        tender_id=tender_id,
    )
    return result


@router.get("/tenders/{tender_id}/audit-report")
def audit_report(
    tender_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("officer", "admin")),
):
    try:
        return build_audit_report(db, tender_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/evaluations/{evaluation_id}/override")
def override_evaluation(
    evaluation_id: int,
    body: OverrideRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("officer", "admin")),
):
    ev = db.query(CriterionEvaluation).filter(CriterionEvaluation.id == evaluation_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    ovr = OfficerOverride(
        criterion_evaluation_id=evaluation_id,
        officer_user_id=user.id,
        previous_verdict=ev.verdict,
        new_verdict=body.new_verdict.value,
        reason=body.reason,
    )
    ev.verdict = body.new_verdict.value
    db.add(ovr)
    db.commit()
    log_audit_event(
        db,
        "officer_override",
        {
            "evaluation_id": evaluation_id,
            "previous": ovr.previous_verdict,
            "new": ovr.new_verdict,
        },
        user_id=user.id,
        tender_id=None,
    )
    return {"status": "ok", "evaluation_id": evaluation_id, "new_verdict": ev.verdict}
