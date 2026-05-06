import json
import instructor
from groq import Groq
from pydantic import BaseModel
from typing import List
import re
from app.models.schemas import ExtractedEvidence, Citation, EligibilityRules

class ExtractedEvidenceList(BaseModel):
    evidences: List[ExtractedEvidence]

def _fallback_extract_evidence(parsed_text: str, rules: EligibilityRules, document_name: str) -> list[ExtractedEvidence]:
    """
    Deterministic regex-based fallback when LLM extraction fails.
    Keeps the pipeline usable and auditable under API outages/noisy OCR.
    """
    evidences: list[ExtractedEvidence] = []
    lines = [line.strip() for line in parsed_text.splitlines() if line.strip()]
    condensed = " ".join(lines)

    turnover_match = re.search(r"(?:rs\.?|inr|₹)?\s*([0-9]+(?:\.[0-9]+)?)\s*(crore|cr|lakh|lac)?", condensed, re.IGNORECASE)
    gstin_match = re.search(r"\b\d{2}[A-Z]{5}\d{4}[A-Z]\d[Zz][A-Z0-9]\b", condensed)
    iso_match = re.search(r"\bISO\s*[-:]?\s*(9001|14001|45001)\b", condensed, re.IGNORECASE)
    project_count_match = re.search(r"(?:completed|projects?)\D{0,25}(\d+)", condensed, re.IGNORECASE)

    for criterion in rules.criteria:
        desc = criterion.description.lower()
        value = None
        extracted_text = None

        if "turnover" in desc and turnover_match:
            amount = turnover_match.group(1)
            unit = (turnover_match.group(2) or "").strip()
            value = f"{amount} {unit}".strip()
            extracted_text = value
        elif ("gst" in desc or "gstin" in desc) and gstin_match:
            value = gstin_match.group(0).upper()
            extracted_text = value
        elif "iso" in desc and iso_match:
            iso_number = iso_match.group(1)
            value = f"ISO {iso_number}"
            extracted_text = value
        elif ("project" in desc or "similar" in desc) and project_count_match:
            value = project_count_match.group(1)
            extracted_text = f"Projects completed: {value}"

        if value:
            evidences.append(
                ExtractedEvidence(
                    criterion_id=criterion.criterion_id,
                    value=value,
                    citation=Citation(
                        document_name=document_name,
                        page_number=1,
                        extracted_text=extracted_text or value,
                    ),
                    confidence_score=0.55,
                )
            )

    return evidences

def extract_evidence_from_text(document_name: str, parsed_text: str, rules: EligibilityRules) -> list[ExtractedEvidence]:
    """
    Extracts evidence from parsed document text against a set of eligibility rules using Groq LLM.
    """
    try:
        client = instructor.from_groq(Groq())
        
        criteria_prompts = "\n".join([f"- {c.criterion_id}: {c.description}" for c in rules.criteria])
        
        prompt = f"""
        You are an expert AI document analyzer. Read the following parsed document text
        and extract evidence for these specific eligibility criteria:
        
        {criteria_prompts}
        
        If evidence is found, provide the exact text from the document supporting it.
        If evidence is not found for a criterion, do not include it.
        Ensure confidence scores are between 0.0 and 1.0.
        Set the document_name to: {document_name}
        page_number can be 1.
        """
        
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            response_model=ExtractedEvidenceList,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": parsed_text[:20000]} # Cap length to prevent context issues
            ]
        )
        
        return response.evidences
    except Exception as e:
        print(f"Error extracting evidence: {e}")
        return _fallback_extract_evidence(parsed_text, rules, document_name)
