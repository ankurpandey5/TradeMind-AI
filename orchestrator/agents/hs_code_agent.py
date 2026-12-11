import json
import sys
from langchain_core.messages import HumanMessage, SystemMessage
from orchestrator.llm import get_llm
from orchestrator.agents.utils import extract_clean_json, run_tavily_queries

llm = get_llm(temperature=0.1)


def execute_hs_code_classification(prompt: str) -> str:
    try:
        web_context = run_tavily_queries([
            f"{prompt} India ITC HS code 8 digit DGFT",
            f"{prompt} export policy export promotion council India",
            f"{prompt} import tariff classification HS code",
        ])

        system_instructions = """
You are the Product & HS-Code Classification Agent for TradeMind-AI.
Identify the likely 6-digit global HS code and 8-digit Indian ITC-HS code, applicable Export Promotion Council (e.g., APEDA, FIEO, EEPC, TEXPROCIL), DGFT export policy status (Free / Restricted / Prohibited), and key trade requirements.

RULES:
- Never fabricate an exact 8-digit code if ambiguous; list candidate codes and state that CHA verification is required.
- Return ONLY valid JSON matching this exact structure:
{
    "message": "Summary of HS classification and export policy.",
    "candidate_hs_codes": [
        {
            "hs_code": "...",
            "description": "...",
            "export_policy": "Free / Restricted / Prohibited",
            "confidence": "High / Medium / Verify with CHA"
        }
    ],
    "export_promotion_council": "...",
    "applicable_requirements": [],
    "sources": []
}
"""
        response = llm.invoke([
            SystemMessage(content=system_instructions),
            HumanMessage(content=f"REQUEST: {prompt}\n\nWEB RESULTS:\n{web_context}")
        ])

        parsed = json.loads(extract_clean_json(response.content))
        return json.dumps(parsed, ensure_ascii=False)

    except Exception as e:
        print(f"[HS_CODE_AGENT] Error: {e}", file=sys.stderr)
        return json.dumps({
            "message": f"HS code classification failed: {str(e)}",
            "candidate_hs_codes": [],
            "export_promotion_council": "",
            "applicable_requirements": [],
            "sources": []
        })