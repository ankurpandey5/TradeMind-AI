import json
import sys
from langchain_core.messages import HumanMessage, SystemMessage
from orchestrator.llm import get_llm
from orchestrator.agents.utils import extract_clean_json, run_tavily_queries

llm = get_llm(temperature=0.2)


def execute_buyer_search(prompt: str) -> str:
    try:
        web_context = run_tavily_queries([
            f"{prompt} major importers distributors companies",
            f"{prompt} wholesale buyers B2B trade directory",
            f"{prompt} retail chains procurement importers",
        ])

        system_instructions = """
You are the Buyer Matcher Agent for TradeMind-AI.
Using the retrieved web results, identify real foreign importers, wholesalers, distributors, or retail chains relevant to the user's product and target country.

RULES:
- Only include companies supported by the search results. Do NOT invent fake companies or emails.
- Include the company website or source URL when available.
- Return ONLY valid JSON matching this exact structure:
{
    "message": "Summary of buyer search findings.",
    "buyers": [
        {
            "company_name": "...",
            "country": "...",
            "city": "...",
            "buyer_type": "Importer / Distributor / Retail Chain",
            "products_handled": "...",
            "why_good_fit": "...",
            "source_url": "..."
        }
    ]
}
"""
        response = llm.invoke([
            SystemMessage(content=system_instructions),
            HumanMessage(content=f"REQUEST: {prompt}\n\nWEB RESULTS:\n{web_context}")
        ])

        parsed = json.loads(extract_clean_json(response.content))
        return json.dumps(parsed, ensure_ascii=False)

    except Exception as e:
        print(f"[BUYER_MATCHER] Error: {e}", file=sys.stderr)
        return json.dumps({"message": f"Buyer search failed: {str(e)}", "buyers": []})