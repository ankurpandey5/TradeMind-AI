import datetime
import json
import re
import sys

from langgraph.graph import StateGraph, END

# Centralized LLM configuration
from orchestrator.llm import get_llm

# Agent imports
from orchestrator.agents.opportunity_finder import execute_opportunity_search
from orchestrator.agents.compliance_agent import execute_compliance_check
from shared.schemas import AgentState


llm = get_llm(temperature=0)


# ============================================================
# HELPER: NORMALIZE GEMINI CONTENT BLOCKS TO CLEAN JSON STRING
# ============================================================

def normalize_agent_output(raw_output) -> str:
    """Extracts plain text from Gemini's list-of-dicts output and strips markdown fences."""
    if isinstance(raw_output, list):
        text = "".join(
            block.get("text", "")
            for block in raw_output
            if isinstance(block, dict) and block.get("type") == "text"
        )
    elif isinstance(raw_output, dict):
        return json.dumps(raw_output)
    else:
        text = str(raw_output)

    return re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())


# ============================================================
# 1. TASK ALLOCATOR
# ============================================================

def task_allocator(state: AgentState):

    if "compliance" in state["input_prompt"].lower():
        return {
            "target_agent": {
                "agent": "compliance_agent",
                "action": "check_compliance"
            }
        }

    return {
        "target_agent": {
            "agent": "opportunity_finder",
            "action": "add_opportunity"
        }
    }


# ============================================================
# 2. SPECIALIZED AGENT EXECUTION
# ============================================================

def call_specialized_agent(state: AgentState):

    agent = state["target_agent"]["agent"]

    if agent == "opportunity_finder":
        result = execute_opportunity_search(
            state["input_prompt"]
        )

    elif agent == "compliance_agent":
        result = execute_compliance_check(
            state["input_prompt"]
        )

    else:
        result = json.dumps({"message": "No suitable agent found."})

    # Normalize immediately so agent_raw_output is always a clean string
    clean_result = normalize_agent_output(result)

    return {
        "agent_raw_output": clean_result
    }


# ============================================================
# 3. UI CONTROLLER
# ============================================================

def ui_controller(state: AgentState):
    """
    Converts the specialized agent's output into a
    standardized UI signal for the frontend.
    """

    raw_output = state["agent_raw_output"]
    agent = state["target_agent"]["agent"]

    print(
        f"\n[UI_CONTROLLER] Raw output from agent:\n"
        f"{raw_output}\n",
        file=sys.stderr
    )

    clean_json_str = normalize_agent_output(raw_output)

    try:
        # Convert JSON string -> Python dictionary
        parsed_data = json.loads(clean_json_str)

        print(
            "[UI_CONTROLLER] Successfully parsed JSON:\n"
            f"{json.dumps(parsed_data, indent=2)}",
            file=sys.stderr
        )

    except (json.JSONDecodeError, TypeError) as e:

        print(
            f"[UI_CONTROLLER] JSON parse error: {e}",
            file=sys.stderr
        )

        # Different fallback depending on agent
        if agent == "opportunity_finder":
            parsed_data = {
                "message": "Opportunity analysis partially failed.",
                "opportunities": []
            }

        elif agent == "compliance_agent":
            parsed_data = {
                "message": "Compliance analysis partially failed.",
                "export_legality": [],
                "import_legality": [],
                "documents": [],
                "certifications_standards": [],
                "customs_requirements": [],
                "duties_taxes": [],
                "labeling_packaging": [],
                "restricted_prohibited": [],
                "compliance_risks": [],
                "recommended_actions": [],
                "sources": []
            }

        else:
            parsed_data = {
                "message": "Analysis partially failed."
            }

    # --------------------------------------------------------
    # Opportunity Finder UI Signal
    # --------------------------------------------------------

    if agent == "opportunity_finder":

        signal = {
            "agent": agent,
            "action": "add_opportunity",
            "payload": {
                "message": parsed_data.get(
                    "message",
                    "Scouting complete."
                ),
                "opportunities": parsed_data.get(
                    "opportunities",
                    []
                ),
                "timestamp": datetime.datetime.now(
                    datetime.UTC
                ).isoformat()
            },
            "status": "success"
        }

    # --------------------------------------------------------
    # Compliance Agent UI Signal
    # --------------------------------------------------------

    elif agent == "compliance_agent":

        signal = {
            "agent": agent,
            "action": "add_compliance",
            "payload": {
                "message": parsed_data.get(
                    "message",
                    "Compliance analysis complete."
                ),
                "export_legality": parsed_data.get("export_legality", []),
                "import_legality": parsed_data.get("import_legality", []),
                "documents": parsed_data.get("documents", []),
                "certifications_standards": parsed_data.get("certifications_standards", []),
                "customs_requirements": parsed_data.get("customs_requirements", []),
                "duties_taxes": parsed_data.get("duties_taxes", []),
                "labeling_packaging": parsed_data.get("labeling_packaging", []),
                "restricted_prohibited": parsed_data.get("restricted_prohibited", []),
                "compliance_risks": parsed_data.get("compliance_risks", []),
                "recommended_actions": parsed_data.get("recommended_actions", []),
                "sources": parsed_data.get("sources", []),
                "timestamp": datetime.datetime.now(
                    datetime.UTC
                ).isoformat()
            },
            "status": "success"
        }

    # --------------------------------------------------------
    # Unknown Agent
    # --------------------------------------------------------

    else:

        signal = {
            "agent": agent,
            "action": "unknown",
            "payload": {
                "message": parsed_data.get(
                    "message",
                    "Agent completed the task."
                ),
                "timestamp": datetime.datetime.now(
                    datetime.UTC
                ).isoformat()
            },
            "status": "success"
        }

    print(
        "[UI_CONTROLLER] Final signal:\n"
        f"{json.dumps(signal, indent=2)}",
        file=sys.stderr
    )

    return {
        "agent_raw_output": clean_json_str,
        "ui_signals": [signal]
    }


# ============================================================
# 4. ASSEMBLE LANGGRAPH WORKFLOW
# ============================================================

workflow = StateGraph(AgentState)

# Add nodes
workflow.add_node("allocator", task_allocator)
workflow.add_node("specialist", call_specialized_agent)
workflow.add_node("ui_controller", ui_controller)

# Define workflow
workflow.set_entry_point("allocator")
workflow.add_edge("allocator", "specialist")
workflow.add_edge("specialist", "ui_controller")
workflow.add_edge("ui_controller", END)

# Compile graph
agentic_brain = workflow.compile()


# ============================================================
# 5. DIRECT TERMINAL EXECUTION (OPTIONAL)
# ============================================================

if __name__ == "__main__":
    test_state = {
        "input_prompt": "Tell me some best opportunity for selling rice",
        "target_agent": "",
        "agent_raw_output": "",
        "ui_signals": []
    }
    final_state = agentic_brain.invoke(test_state)
    print("\n=== FINAL UI SIGNALS ===")
    print(json.dumps(final_state["ui_signals"], indent=2))