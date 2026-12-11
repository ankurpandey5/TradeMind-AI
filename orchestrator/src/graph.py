import datetime
import json
import sys
from typing import Literal

from langgraph.graph import END, StateGraph
from pydantic import BaseModel

from orchestrator.llm import get_llm
from orchestrator.agents.utils import extract_clean_json
from orchestrator.agents.opportunity_finder import execute_opportunity_search
from orchestrator.agents.buyer_matcher import execute_buyer_search
from orchestrator.agents.compliance_agent import execute_compliance_check
from orchestrator.agents.market_research_agent import execute_market_research
from orchestrator.agents.profitability_agent import execute_profitability_analysis
from orchestrator.agents.logistics_agent import execute_logistics_plan
from orchestrator.agents.risk_agent import execute_risk_assessment
from orchestrator.agents.hs_code_agent import execute_hs_code_classification
from shared.schemas import AgentState


llm = get_llm(temperature=0)

# ============================================================
# AGENT REGISTRY (SINGLE SOURCE OF TRUTH)
# ============================================================

AGENT_REGISTRY = {
    "opportunity_finder": {
        "executor": execute_opportunity_search,
        "action": "add_opportunity",
    },
    "buyer_matcher": {
        "executor": execute_buyer_search,
        "action": "add_buyers",
    },
    "compliance_agent": {
        "executor": execute_compliance_check,
        "action": "add_compliance",
    },
    "market_research_agent": {
        "executor": execute_market_research,
        "action": "add_market_research",
    },
    "profitability_agent": {
        "executor": execute_profitability_analysis,
        "action": "add_profitability",
    },
    "logistics_agent": {
        "executor": execute_logistics_plan,
        "action": "add_logistics",
    },
    "risk_agent": {
        "executor": execute_risk_assessment,
        "action": "add_risk",
    },
    "hs_code_agent": {
        "executor": execute_hs_code_classification,
        "action": "add_hs_code",
    },
}


# ============================================================
# 1. INTELLIGENT LLM TASK ALLOCATOR
# ============================================================

class RouteDecision(BaseModel):
    agent: Literal[
        "opportunity_finder",
        "buyer_matcher",
        "compliance_agent",
        "market_research_agent",
        "profitability_agent",
        "logistics_agent",
        "risk_agent",
        "hs_code_agent",
    ]


router_llm = llm.with_structured_output(RouteDecision)


def task_allocator(state: AgentState):
    prompt = state["input_prompt"]

    routing_prompt = f"""
You are the Task Allocator for TradeMind-AI. Select the single best specialist agent for the user's request:
- 'opportunity_finder': finding high-demand countries, export opportunities, or best markets to sell a product.
- 'buyer_matcher': finding specific foreign buyers, importers, distributors, wholesalers, or retail chains.
- 'compliance_agent': checking export/import rules, legalities, required documents, certifications, labeling, or restricted goods.
- 'market_research_agent': analyzing market size, industry trends, competitors, market share, or prevailing prices.
- 'profitability_agent': calculating export costs, import duties, RoDTEP incentives, margins, or expected profit.
- 'logistics_agent': planning shipping routes, sea/air freight, ports, Incoterms, transit times, or packaging.
- 'risk_agent': evaluating political, geopolitical, currency/FX, payment, or supply chain risks.
- 'hs_code_agent': identifying product HS codes, ITC-HS classification, DGFT export policy, or Export Promotion Councils.

User Request: {prompt}
"""

    try:
        decision = router_llm.invoke(routing_prompt)
        selected_agent = decision.agent
    except Exception as e:
        print(f"[ALLOCATOR] Fallback routing due to error: {e}", file=sys.stderr)
        selected_agent = "opportunity_finder"

    action = AGENT_REGISTRY[selected_agent]["action"]

    return {
        "target_agent": {
            "agent": selected_agent,
            "action": action,
        }
    }


# ============================================================
# 2. SPECIALIZED AGENT EXECUTION
# ============================================================

def call_specialized_agent(state: AgentState):
    agent = state["target_agent"]["agent"]
    entry = AGENT_REGISTRY.get(agent)

    if entry:
        raw_result = entry["executor"](state["input_prompt"])
    else:
        raw_result = json.dumps({"message": f"No suitable agent found for '{agent}'."})

    clean_result = extract_clean_json(raw_result)

    return {
        "agent_raw_output": clean_result
    }


# ============================================================
# 3. UI CONTROLLER
# ============================================================

def ui_controller(state: AgentState):
    raw_output = state["agent_raw_output"]
    agent = state["target_agent"]["agent"]
    action = AGENT_REGISTRY.get(agent, {}).get("action", "unknown")

    print(f"\n[UI_CONTROLLER] Agent: {agent} | Raw output:\n{raw_output}\n", file=sys.stderr)

    clean_json_str = extract_clean_json(raw_output)

    try:
        parsed_data = json.loads(clean_json_str)
    except (json.JSONDecodeError, TypeError) as e:
        print(f"[UI_CONTROLLER] JSON parse error: {e}", file=sys.stderr)
        parsed_data = {"message": f"{agent} returned unstructured output."}

    if not isinstance(parsed_data, dict):
        parsed_data = {"message": str(parsed_data)}

    # Attach timestamp uniformly to payload
    payload = {
        **parsed_data,
        "timestamp": datetime.datetime.now(datetime.UTC).isoformat(),
    }

    signal = {
        "agent": agent,
        "action": action,
        "payload": payload,
        "status": "success",
    }

    return {
        "agent_raw_output": clean_json_str,
        "ui_signals": [signal],
    }


# ============================================================
# 4. ASSEMBLE LANGGRAPH WORKFLOW
# ============================================================

workflow = StateGraph(AgentState)

workflow.add_node("allocator", task_allocator)
workflow.add_node("specialist", call_specialized_agent)
workflow.add_node("ui_controller", ui_controller)

workflow.set_entry_point("allocator")
workflow.add_edge("allocator", "specialist")
workflow.add_edge("specialist", "ui_controller")
workflow.add_edge("ui_controller", END)

agentic_brain = workflow.compile()


if __name__ == "__main__":
    test_state = {
        "input_prompt": "Find top rice buyers in Singapore",
        "target_agent": "",
        "agent_raw_output": "",
        "ui_signals": [],
    }
    res = agentic_brain.invoke(test_state)
    print(json.dumps(res["ui_signals"], indent=2))