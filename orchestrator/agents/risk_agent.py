import json
import sys
from langchain_core.messages import HumanMessage, SystemMessage
from orchestrator.llm import get_llm
from orchestrator.agents.utils import extract_clean_json, run_tavily_queries

llm = get_llm(temperature=0.2)


def execute_risk_assessment(prompt: str) -> str:
    try:
        web_context = run_tavily_queries([
            f"{prompt} geopolitical trade sanctions political risk",
            f"{prompt} currency volatility FX payment risk",
            f"{prompt} supply chain port congestion trade barriers",
        ])

        system_instructions = """
You are the Trade Risk Intelligence Agent for TradeMind-AI.
Evaluate political/geopolitical stability, currency/FX risks, buyer default/payment risks, and supply chain disruptions for Indian exporters.

RULES:
- Return ONLY valid JSON matching this exact structure:
{
    "message": "Overall risk assessment summary.",
    "overall_risk_level": "Low / Medium / High",
    "political_regulatory_risks": [],
    "currency_payment_risks": [],
    "supply_chain_operational_risks": [],
    "mitigation_strategies": [],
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
        print(f"[RISK_AGENT] Error: {e}", file=sys.stderr)
        return json.dumps({
            "message": f"Risk assessment failed: {str(e)}",
            "overall_risk_level": "Unknown",
            "political_regulatory_risks": [],
            "currency_payment_risks": [],
            "supply_chain_operational_risks": [],
            "mitigation_strategies": [],
            "sources": []
        })