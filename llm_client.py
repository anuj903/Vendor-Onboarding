import os
import json
import re
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# Configure API
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
# Use a fast, capable model
MODEL = os.getenv("MODEL_NAME", "models/gemini-2.5-flash") 

model = genai.GenerativeModel(MODEL)

def extract_json(text_response):
    """
    Extracts JSON from an LLM response, handling code blocks and preambles.
    """
    # 1. Try to find content between ```json and ```
    pattern = r"```json(.*?)```"
    matches = re.findall(pattern, text_response, re.DOTALL)
    if matches:
        return matches[0].strip()
    
    # 2. Try to find content between first { and last }
    text_response = text_response.strip()
    start_idx = text_response.find('{')
    end_idx = text_response.rfind('}')
    
    if start_idx != -1 and end_idx != -1:
        return text_response[start_idx : end_idx + 1]
    
    return text_response

def calculate_fallback_score(document_text: str) -> dict:
    """Calculate compliance scores using keyword matching (Backup logic)"""
    doc_lower = document_text.lower()
    scores = {}
    
    # --- Legal & Regulatory ---
    legal_score = 0
    if "pan available: yes" in doc_lower: legal_score += 20
    if "gst registered: yes" in doc_lower: legal_score += 20
    if "cin" in doc_lower and "yes" in doc_lower: legal_score += 20
    if "registered address provided: yes" in doc_lower: legal_score += 20
    if "legal disputes declared: no" in doc_lower: legal_score += 20
    scores["Legal & Regulatory"] = legal_score
    
    # --- Financials ---
    financial_score = 0
    if "net worth positive: yes" in doc_lower: financial_score += 25
    if "audited financials submitted: yes" in doc_lower: financial_score += 25
    # Updated: Accept 'stable' as well as 'increasing'
    if "profit trend" in doc_lower and ("increasing" in doc_lower or "stable" in doc_lower): 
        financial_score += 25
    if "debt-to-equity ratio" in doc_lower:
        match = re.search(r'debt-to-equity ratio:\s*([\d.]+)', doc_lower)
        if match:
            ratio = float(match.group(1))
            if ratio <= 1.0: financial_score += 25
    scores["Financials"] = financial_score
    
    # --- Certifications ---
    cert_score = 0
    if "iso 9001 certified: yes" in doc_lower: cert_score += 20
    if "iatf 16949 certified: yes" in doc_lower: cert_score += 30
    if "iso 14001 certified: yes" in doc_lower: cert_score += 20
    if "iso 45001 certified: yes" in doc_lower: cert_score += 20
    if "certification expiry valid: yes" in doc_lower: cert_score += 10
    scores["Certifications"] = cert_score
    
    # --- Manufacturing ---
    mfg_score = 0
    if "installed capacity adequate: yes" in doc_lower: mfg_score += 25
    if "critical automotive parts experience: yes" in doc_lower: mfg_score += 25
    if "automation level: high" in doc_lower: mfg_score += 25
    elif "automation level: medium" in doc_lower: mfg_score += 15 # Give points for medium
    if "industry 4.0 adoption" in doc_lower and ("yes" in doc_lower or "partial" in doc_lower):
        mfg_score += 25
    scores["Manufacturing & Capability"] = mfg_score
    
    # --- Sustainability ---
    esg_score = 0
    if "environmental policy documented: yes" in doc_lower: esg_score += 20
    if "energy usage monitoring" in doc_lower and ("yes" in doc_lower or "partial" in doc_lower): esg_score += 20
    if "waste management process defined: yes" in doc_lower: esg_score += 20
    if "child labor compliance declared: yes" in doc_lower: esg_score += 20
    if "code of conduct accepted: yes" in doc_lower: esg_score += 20
    scores["Sustainability & ESG"] = esg_score
    
    # --- IT ---
    it_score = 0
    if "erp system implemented: yes" in doc_lower: it_score += 35
    if "sap compatibility: yes" in doc_lower: it_score += 35
    if "cybersecurity policy available: yes" in doc_lower: it_score += 30
    scores["IT & Digital Readiness"] = it_score
    
    # --- Experience ---
    exp_score = 0
    if "automotive oem experience: yes" in doc_lower: exp_score += 40
    if "existing oem customers listed: yes" in doc_lower: exp_score += 30
    if "years of automotive experience" in doc_lower:
        match = re.search(r'years of automotive experience:\s*(\d+)', doc_lower)
        if match:
            years = int(match.group(1))
            if years >= 5: exp_score += 30
            else: exp_score += 10
    scores["Experience & References"] = exp_score
    
    overall = sum(scores.values()) / len(scores) if scores else 0
    return {"compliance_scores": scores, "overall_score": round(overall)}

SYSTEM_PROMPT = """
You are a specialized Vendor Onboarding AI. 
Analyze the provided document text and return a STRICT JSON object.

SCORING RULES:
1. "Approved" requires IATF 16949, ISO 9001, and NO legal disputes.
2. Accept "Stable" profit trend as positive.
3. Accept "Medium" automation and "Partial" Industry 4.0 as valid but slightly lower score than "High"/"Yes".
4. Calculate category scores (0-100) based on the evidence.

OUTPUT FORMAT:
Return ONLY raw JSON. Do not include markdown formatting (```json) or introductory text.
"""

def evaluate_vendor(document_text: str) -> dict:
    prompt = f"""
    {SYSTEM_PROMPT}

    DATA TO ANALYZE:
    {document_text}

    JSON SCHEMA:
    {{
        "decision": "Approve" | "Reject" | "Needs Clarification",
        "overall_score": <integer 0-100>,
        "compliance_scores": {{
            "Legal & Regulatory": <int>,
            "Financials": <int>,
            "Certifications": <int>,
            "Manufacturing & Capability": <int>,
            "Sustainability & ESG": <int>,
            "IT & Digital Readiness": <int>,
            "Experience & References": <int>
        }},
        "risk_factors": {{
            "financial_risk": <int 1-10>,
            "compliance_risk": <int 1-10>,
            "operational_risk": <int 1-10>,
            "reputation_risk": <int 1-10>
        }},
        "key_strengths": ["list", "of", "strengths"],
        "key_concerns": ["list", "of", "concerns"],
        "mandatory_checks": {{
            "PAN Available": "Yes/No",
            "GST Registered": "Yes/No",
            "IATF 16949 Certified": "Yes/No",
            "No Legal Disputes": "Yes/No",
            "No Blacklisting": "Yes/No"
        }}
    }}
    """
    
    try:
        response = model.generate_content(prompt)
        raw_text = response.text
        
        # 1. Clean the JSON
        cleaned_json_text = extract_json(raw_text)
        
        # 2. Parse
        parsed_result = json.loads(cleaned_json_text)
        
        # 3. Validation Logic
        # (This ensures that even if LLM gives a score, we sanity check it against strict rules)
        mandatory = parsed_result.get("mandatory_checks", {})
        critical_fail = False
        if mandatory.get("IATF 16949 Certified") == "No": critical_fail = True
        if mandatory.get("No Legal Disputes") == "No": critical_fail = True
        if mandatory.get("No Blacklisting") == "No": critical_fail = True
        
        if critical_fail:
            parsed_result["decision"] = "Reject"
            parsed_result["overall_score"] = min(parsed_result["overall_score"], 45)

        return parsed_result

    except Exception as e:
        print(f"LLM Error: {e}")
        # FALLBACK MECHANISM
        # If LLM fails, we calculate strictly based on regex
        fallback_data = calculate_fallback_score(document_text)
        
        # Determine decision based on fallback score
        score = fallback_data["overall_score"]
        decision = "Needs Clarification"
        if score >= 75: decision = "Approve"
        if score < 50: decision = "Reject"
        
        return {
            "decision": decision,
            "overall_score": score,
            "compliance_scores": fallback_data["compliance_scores"],
            "risk_factors": {"financial_risk": 5, "compliance_risk": 5, "operational_risk": 5, "reputation_risk": 5},
            "key_strengths": ["Extracted via Backup Logic: Check document details"],
            "key_concerns": ["LLM Processing failed, showing raw score calculation"],
            "mandatory_checks": {},
            "error": str(e) # Useful for debugging
        }