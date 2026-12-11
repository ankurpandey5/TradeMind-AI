import json
import sys
from langchain_core.messages import HumanMessage, SystemMessage
from orchestrator.llm import get_llm
from orchestrator.agents.utils import extract_clean_json, run_tavily_queries

llm = get_llm(temperature=0.1)


def execute_profitability_analysis(prompt: str) -> str:
    try:
        web_context = run_tavily_queries([
            f"{prompt} export FOB price India cost breakdown",
            f"{prompt} import tariff customs duty rate",
            f"{prompt} Indian export incentives RoDTEP drawback",
        ])

        system_instructions = """
You are the Profitability & Unit Economics Agent for TradeMind-AI.
Break down estimated export costs, freight/insurance, import duties, Indian export incentives (e.g., RoDTEP, duty drawback), and net profit margin scenarios for an Indian MSME.

RULES:
- Clearly mark assumed figures vs. verified rates.
- Return ONLY valid JSON matching this exact structure:
{
    "message": "Summary of unit economics and expected margins.",
    "cost_breakdown": [
        {"item": "...", "estimated_value": "...", "notes": "..."}
    ],
    "applicable_duties_taxes": [],
    "export_incentives": [],
    "margin_estimate": {
        "conservative_margin": "...",
        "target_margin": "...",
        "break_even_notes": "..."
    },
    "recommendations": [],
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
        print(f"[PROFITABILITY_AGENT] Error: {e}", file=sys.stderr)
        return json.dumps({
            "message": f"Profitability analysis failed: {str(e)}",
            "cost_breakdown": [],
            "applicable_duties_taxes": [],
            "export_incentives": [],
            "margin_estimate": {},
            "recommendations": [],
            "sources": []
        })