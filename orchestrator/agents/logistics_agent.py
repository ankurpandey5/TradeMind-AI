import json
import sys
from langchain_core.messages import HumanMessage, SystemMessage
from orchestrator.llm import get_llm
from orchestrator.agents.utils import extract_clean_json, run_tavily_queries

llm = get_llm(temperature=0.2)


def execute_logistics_plan(prompt: str) -> str:
    try:
        web_context = run_tavily_queries([
            f"{prompt} sea freight air cargo shipping routes from India",
            f"{prompt} transit time container shipping ports India",
            f"{prompt} cold chain packaging incoterms freight",
        ])

        system_instructions = """
You are the International Logistics & Freight Agent for TradeMind-AI.
Recommend optimal Indian departure ports/airports, destination ports, shipping modes (FCL, LCL, Air), estimated transit times, Incoterms (FOB, CIF, DDP), and packaging/handling requirements.

RULES:
- Return ONLY valid JSON matching this exact structure:
{
    "message": "Summary of recommended shipping routes and freight options.",
    "recommended_routes": [
        {
            "mode": "Sea (FCL/LCL) / Air",
            "origin_port": "...",
            "destination_port": "...",
            "estimated_transit_time": "...",
            "recommended_incoterms": "..."
        }
    ],
    "packaging_handling": [],
    "customs_clearance_notes": [],
    "cost_saving_tips": [],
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
        print(f"[LOGISTICS_AGENT] Error: {e}", file=sys.stderr)
        return json.dumps({
            "message": f"Logistics planning failed: {str(e)}",
            "recommended_routes": [],
            "packaging_handling": [],
            "customs_clearance_notes": [],
            "cost_saving_tips": [],
            "sources": []
        })