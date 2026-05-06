from app.models.schemas import EligibilityRules, Criterion, CategoryEnum
import instructor
from groq import Groq
import os
import re

def _fallback_extract_eligibility_rules(tender_text: str) -> EligibilityRules:
    """
    Deterministic fallback extractor to keep evaluation flow running
    when LLM/API calls fail.
    """
    text = tender_text or ""
    lower = text.lower()
    criteria: list[Criterion] = []

    turnover_match = re.search(r"(?:minimum\s+)?(?:annual\s+)?turnover.*?([0-9]+(?:\.[0-9]+)?)\s*(crore|cr|lakh|lac)", lower)
    if turnover_match:
        amount, unit = turnover_match.group(1), turnover_match.group(2)
        criteria.append(
            Criterion(
                criterion_id="FIN_TURNOVER_MIN",
                category=CategoryEnum.FINANCIAL_THRESHOLD,
                description=f"Minimum Annual Turnover: {amount} {unit}",
                is_mandatory=True,
                evidence_required="Audited financial statements / balance sheet",
            )
        )

    projects_match = re.search(r"(?:minimum\s+)?([0-9]+)\s+(?:similar\s+)?projects?", lower)
    if projects_match:
        project_count = projects_match.group(1)
        criteria.append(
            Criterion(
                criterion_id="TECH_SIMILAR_PROJECTS",
                category=CategoryEnum.ELIGIBILITY_CONDITION,
                description=f"Minimum similar projects completed: {project_count}",
                is_mandatory=True,
                evidence_required="Work orders and completion certificates",
            )
        )

    if "gst" in lower:
        criteria.append(
            Criterion(
                criterion_id="COMP_GST_VALID",
                category=CategoryEnum.COMPLIANCE_RULE,
                description="Valid GST registration is mandatory",
                is_mandatory=True,
                evidence_required="GST registration certificate",
            )
        )

    if "iso 9001" in lower or "iso-9001" in lower or "iso9001" in lower:
        criteria.append(
            Criterion(
                criterion_id="CERT_ISO_9001",
                category=CategoryEnum.MANDATORY_CERTIFICATION,
                description="ISO 9001 certification required",
                is_mandatory=True,
                evidence_required="Valid ISO 9001 certificate",
            )
        )

    if not criteria:
        # Safe minimum criterion set to avoid empty rule outputs.
        criteria.append(
            Criterion(
                criterion_id="DOC_GENERAL_COMPLIANCE",
                category=CategoryEnum.DOCUMENT_CHECKLIST,
                description="Required eligibility documents must be submitted and verifiable",
                is_mandatory=True,
                evidence_required="Tender eligibility and compliance documents",
            )
        )

    return EligibilityRules(tender_name="Extracted Tender", criteria=criteria)

def extract_eligibility_rules(tender_text: str) -> EligibilityRules:
    """
    Extracts eligibility rules from tender text using Groq LLM and Instructor.
    """
    try:
        client = instructor.from_groq(Groq())
        
        prompt = """
        You are an expert procurement analyst. Analyze the following tender document text 
        and extract all eligibility rules and criteria.
        Specifically look for and classify into:
        - Technical Specifications
        - Financial Thresholds
        - Compliance Rules
        - Eligibility Conditions
        - Document Checklists
        - Mandatory Certifications
        
        Return the extracted rules as structured data.
        """
        
        rules = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            response_model=EligibilityRules,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": tender_text[:30000]} # Cap to prevent context issues
            ]
        )
        return rules
    except Exception as e:
        print(f"LLM rule extraction failed, using fallback: {e}")
        return _fallback_extract_eligibility_rules(tender_text)
