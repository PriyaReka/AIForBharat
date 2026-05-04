from app.models.schemas import EligibilityRules, Criterion, CategoryEnum
import instructor
from groq import Groq
import os

def extract_eligibility_rules(tender_text: str) -> EligibilityRules:
    """
    Extracts eligibility rules from tender text using Groq LLM and Instructor.
    """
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
