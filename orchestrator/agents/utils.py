import json
import re
from dotenv import load_dotenv

try:
    from langchain_tavily import TavilySearch
    _tavily = TavilySearch(max_results=5)
except ImportError:
    from langchain_community.tools.tavily_search import TavilySearchResults
    _tavily = TavilySearchResults(max_results=5)

load_dotenv()


def extract_clean_json(raw_content) -> str:
    """Extracts plain JSON text from Gemini's list-of-dicts output and strips markdown fences."""
    if isinstance(raw_content, list):
        text = "".join(
            block.get("text", "")
            for block in raw_content
            if isinstance(block, dict) and block.get("type") == "text"
        )
    elif isinstance(raw_content, dict):
        return json.dumps(raw_content, ensure_ascii=False)
    else:
        text = str(raw_content)

    return re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())


def run_tavily_queries(queries: list[str]) -> str:
    """Runs multiple Tavily web searches and returns formatted JSON context."""
    all_results = []
    for query in queries:
        try:
            res = _tavily.invoke({"query": query})
            if isinstance(res, dict) and "results" in res:
                all_results.extend(res["results"])
            elif isinstance(res, list):
                all_results.extend(res)
            else:
                all_results.append(res)
        except Exception as e:
            all_results.append({"query": query, "search_error": str(e)})

    return json.dumps(all_results, indent=2, ensure_ascii=False)