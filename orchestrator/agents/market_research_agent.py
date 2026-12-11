import json
import sys
from langchain_core.messages import HumanMessage, SystemMessage
from orchestrator.llm import get_llm
from orchestrator.agents.utils import extract_clean_json, run_tavily_queries

llm = get_llm(temperature=0.2)


def execute_market_research(prompt: str) -> str:
    try:
        web_context = run_tavily_queries([
            f"{prompt} market size growth trends 2025 2026",
            f"{prompt} import export prices wholesale rate",
            f"{prompt} major competitors market share",
        ])

        system_instructions = """
You are the Market Research Agent for TradeMind-AI for Indian MSMEs.
Analyze market size, demand trends, prevailing wholesale/FOB/CIF price ranges, and key competing exporting countries using the retrieved web data.

RULES:
- Do NOT invent statistics or prices; cite source URLs where available.
- Return ONLY valid JSON matching this exact structure:
{
    "message": "Executive summary of market research.",
    "market_size_growth": [],
    "price_trends": [],
    "demand_drivers": [],
    "key_competitors": [],
    "market_entry_strategy": [],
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
        print(f"[MARKET_RESEARCH] Error: {e}", file=sys.stderr)
        return json.dumps({
            "message": f"Market research failed: {str(e)}",
            "market_size_growth": [],
            "price_trends": [],
            "demand_drivers": [],
            "key_competitors": [],
            "market_entry_strategy": [],
            "sources": []
        })