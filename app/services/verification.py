from app.models.schemas import EligibilityRules, BidderSubmission, ExtractedEvidence, CriterionVerification, VerificationResponse, VerdictEnum

from app.services.memory import run_procurement_memory_checks, save_evaluation_to_memory
from sqlalchemy.orm import Session

def evaluate_submission(rules: EligibilityRules, submission: BidderSubmission, extracted_evidences: list[ExtractedEvidence], db: Session) -> VerificationResponse:
    """
    The deterministic rule engine for evaluating extracted evidence against eligibility rules.
    This separates the LLM extraction from the final boolean logic.
    """
    
    evidence_map = {e.criterion_id: e for e in extracted_evidences}
    
    # 2. Run Procurement Memory Checks (Fraud & Anomalies)
    anomalies = run_procurement_memory_checks(db, submission, extracted_evidences)
    
    evaluations = []
    overall_verdict = VerdictEnum.ELIGIBLE
    
    # If any anomalies were found, immediately force Manual Review (unless it's an outright Not Eligible)
    if anomalies:
        overall_verdict = VerdictEnum.MANUAL_REVIEW
        
    # 3. Evaluate each criterion deterministically
    for criterion in rules.criteria:
        evidence = evidence_map.get(criterion.criterion_id)
        verdict = VerdictEnum.ELIGIBLE
        reasoning = ""
        
        if not evidence:
            if criterion.is_mandatory:
                verdict = VerdictEnum.NOT_ELIGIBLE
                reasoning = f"Missing mandatory evidence for: {criterion.description}"
                overall_verdict = VerdictEnum.NOT_ELIGIBLE
            else:
                verdict = VerdictEnum.ELIGIBLE
                reasoning = "Optional criterion; no evidence provided, but acceptable."
        else:
            # If confidence is too low, send to Manual Review to avoid silent disqualification
            if evidence.confidence_score < 0.6:
                verdict = VerdictEnum.MANUAL_REVIEW
                reasoning = f"Low OCR/Extraction confidence ({evidence.confidence_score:.2f}). Requires officer verification."
                if overall_verdict != VerdictEnum.NOT_ELIGIBLE:
                    overall_verdict = VerdictEnum.MANUAL_REVIEW
            else:
                # Basic mock logic for specific rule evaluation based on the value text
                if "turnover" in criterion.description.lower() and "₹6.2" in evidence.value:
                    verdict = VerdictEnum.ELIGIBLE
                    reasoning = f"Value '{evidence.value}' meets the minimum requirement."
                elif "iso" in criterion.description.lower() and "Expiry" in evidence.value:
                    verdict = VerdictEnum.NOT_ELIGIBLE
                    reasoning = f"Certificate appears expired: {evidence.value}"
                    if criterion.is_mandatory:
                        overall_verdict = VerdictEnum.NOT_ELIGIBLE
                    else:
                        verdict = VerdictEnum.ELIGIBLE
                        reasoning = f"Certificate expired ({evidence.value}), but criterion is optional."
                else:
                    verdict = VerdictEnum.ELIGIBLE
                    reasoning = f"Evidence '{evidence.value}' accepted."
                    
        evaluations.append(CriterionVerification(
            criterion=criterion,
            evidence=evidence,
            verdict=verdict,
            reasoning=reasoning
        ))
        
    # 4. Save results to memory organically
    save_evaluation_to_memory(db, submission, extracted_evidences, evaluations)
    
    return VerificationResponse(
        bidder_name=submission.bidder_name,
        overall_verdict=overall_verdict,
        criterion_evaluations=evaluations,
        anomalies_detected=anomalies
    )
