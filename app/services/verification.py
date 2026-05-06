from app.models.schemas import EligibilityRules, BidderSubmission, ExtractedEvidence, CriterionVerification, VerificationResponse, VerdictEnum

from app.services.memory import run_procurement_memory_checks, save_evaluation_to_memory
from sqlalchemy.orm import Session
import re

def _extract_first_number(text: str) -> float | None:
    match = re.search(r"([0-9]+(?:\.[0-9]+)?)", text or "")
    return float(match.group(1)) if match else None

def _as_crore(value_text: str) -> float | None:
    if not value_text:
        return None
    number = _extract_first_number(value_text)
    if number is None:
        return None
    lower = value_text.lower()
    if "lakh" in lower or "lac" in lower:
        return number / 100.0
    return number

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
                desc = criterion.description.lower()
                rule_text = f"{criterion.description} {criterion.evidence_required}".lower()
                evidence_text = (evidence.value or "").lower()

                if "turnover" in desc:
                    required_crore = _as_crore(rule_text)
                    actual_crore = _as_crore(evidence.value)
                    if required_crore is not None and actual_crore is not None:
                        if actual_crore >= required_crore:
                            verdict = VerdictEnum.ELIGIBLE
                            reasoning = f"Turnover {actual_crore:.2f} Cr meets minimum {required_crore:.2f} Cr."
                        else:
                            verdict = VerdictEnum.NOT_ELIGIBLE if criterion.is_mandatory else VerdictEnum.MANUAL_REVIEW
                            reasoning = f"Turnover {actual_crore:.2f} Cr is below required {required_crore:.2f} Cr."
                            if criterion.is_mandatory:
                                overall_verdict = VerdictEnum.NOT_ELIGIBLE
                            elif overall_verdict != VerdictEnum.NOT_ELIGIBLE:
                                overall_verdict = VerdictEnum.MANUAL_REVIEW
                    else:
                        verdict = VerdictEnum.MANUAL_REVIEW
                        reasoning = "Unable to confidently parse turnover values. Officer review required."
                        if overall_verdict != VerdictEnum.NOT_ELIGIBLE:
                            overall_verdict = VerdictEnum.MANUAL_REVIEW
                elif "project" in desc or "similar work" in desc:
                    required_projects = _extract_first_number(rule_text)
                    actual_projects = _extract_first_number(evidence.value)
                    if required_projects is not None and actual_projects is not None:
                        if actual_projects >= required_projects:
                            verdict = VerdictEnum.ELIGIBLE
                            reasoning = f"Completed projects {int(actual_projects)} meets minimum {int(required_projects)}."
                        else:
                            verdict = VerdictEnum.NOT_ELIGIBLE if criterion.is_mandatory else VerdictEnum.MANUAL_REVIEW
                            reasoning = f"Completed projects {int(actual_projects)} below minimum {int(required_projects)}."
                            if criterion.is_mandatory:
                                overall_verdict = VerdictEnum.NOT_ELIGIBLE
                            elif overall_verdict != VerdictEnum.NOT_ELIGIBLE:
                                overall_verdict = VerdictEnum.MANUAL_REVIEW
                    else:
                        verdict = VerdictEnum.MANUAL_REVIEW
                        reasoning = "Project count could not be verified from submission evidence."
                        if overall_verdict != VerdictEnum.NOT_ELIGIBLE:
                            overall_verdict = VerdictEnum.MANUAL_REVIEW
                elif "gst" in desc:
                    gstin_match = re.search(r"\b\d{2}[A-Z]{5}\d{4}[A-Z]\d[Zz][A-Z0-9]\b", evidence.value or "")
                    if gstin_match:
                        verdict = VerdictEnum.ELIGIBLE
                        reasoning = f"Valid GSTIN format found: {gstin_match.group(0).upper()}."
                    else:
                        verdict = VerdictEnum.NOT_ELIGIBLE if criterion.is_mandatory else VerdictEnum.MANUAL_REVIEW
                        reasoning = "GST evidence present but no valid GSTIN detected."
                        if criterion.is_mandatory:
                            overall_verdict = VerdictEnum.NOT_ELIGIBLE
                        elif overall_verdict != VerdictEnum.NOT_ELIGIBLE:
                            overall_verdict = VerdictEnum.MANUAL_REVIEW
                elif "iso" in desc:
                    if "expir" in evidence_text or "invalid" in evidence_text:
                        verdict = VerdictEnum.NOT_ELIGIBLE if criterion.is_mandatory else VerdictEnum.MANUAL_REVIEW
                        reasoning = f"ISO certificate appears invalid/expired: {evidence.value}"
                        if criterion.is_mandatory:
                            overall_verdict = VerdictEnum.NOT_ELIGIBLE
                        elif overall_verdict != VerdictEnum.NOT_ELIGIBLE:
                            overall_verdict = VerdictEnum.MANUAL_REVIEW
                    else:
                        verdict = VerdictEnum.ELIGIBLE
                        reasoning = f"ISO evidence accepted: {evidence.value}"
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
