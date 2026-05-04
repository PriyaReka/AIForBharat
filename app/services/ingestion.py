import json
import instructor
from groq import Groq
from pydantic import BaseModel
from typing import List
from app.models.schemas import ExtractedEvidence, Citation, EligibilityRules

class ExtractedEvidenceList(BaseModel):
    evidences: List[ExtractedEvidence]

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
        return []
