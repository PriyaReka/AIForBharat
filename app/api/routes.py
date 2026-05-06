from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from typing import List
from sqlalchemy.orm import Session
import json
from json import JSONDecodeError
from app.models.schemas import EligibilityRules, VerificationResponse, BidderSubmission
from app.models.database import get_db
from app.services.extraction import extract_eligibility_rules
from app.services.verification import evaluate_submission
from app.services.parser import parse_document
from app.services.ingestion import extract_evidence_from_text

router = APIRouter()

@router.post("/tender/upload-and-extract", response_model=EligibilityRules)
async def extract_rules_endpoint(file: UploadFile = File(...)):
    """
    Extracts eligibility rules from the uploaded tender document.
    """
    try:
        parsed_text = await parse_document(file)
        rules = extract_eligibility_rules(parsed_text)
        return rules
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Rule extraction failed: {str(e)}")

@router.post("/tender/upload-submission", response_model=VerificationResponse)
async def verify_submission_endpoint(
    bidder_name: str = Form(...),
    rules_json: str = Form(...),
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db)
):
    """
    Verifies a bidder's submission against the extracted eligibility rules.
    """
    try:
        # Parse rules back from JSON string
        rules_dict = json.loads(rules_json)
        rules = EligibilityRules(**rules_dict)
        
        # Combine all parsed text from uploaded files
        combined_text = ""
        document_names = []
        for file in files:
            document_names.append(file.filename)
            text = await parse_document(file)
            combined_text += f"\n--- Document: {file.filename} ---\n" + text
            
        submission = BidderSubmission(bidder_name=bidder_name, documents=document_names)
        
        # Extract evidence using ingestion service
        evidences = extract_evidence_from_text("Combined Submission Files", combined_text, rules)
        
        response = evaluate_submission(rules, submission, evidences, db)
        return response
    except JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid rules_json: must be valid JSON.")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid verification input: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Submission verification failed: {str(e)}")
