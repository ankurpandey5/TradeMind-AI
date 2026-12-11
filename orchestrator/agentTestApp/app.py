# import streamlit as st
# import sys
# import os

# # Absolute Path Fix to Project Root (G:\TradeMind-AI)
# root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
# if root_path not in sys.path:
#     sys.path.insert(0, root_path)

# # Import the brain using the full package path
# try:
#     from orchestrator.src.graph import agentic_brain
# except ImportError as e:
#     st.error(f"Structural Error: {e}")
#     st.stop()

# st.set_page_config(page_title="TradeMind | Brain Lab", layout="wide")
# st.title("🤖 TradeMind Agentic Workstation")
# st.subheader("Neural Test Environment for Agentic Brain Orchestration")

# if "messages" not in st.session_state:
#     st.session_state.messages = []

# for message in st.session_state.messages:
#     with st.chat_message(message["role"]):
#         st.markdown(message["content"])

# if prompt := st.chat_input("Enter trade command..."):
#     st.session_state.messages.append({"role": "user", "content": prompt})

#     with st.chat_message("user"):
#         st.markdown(prompt)

#     with st.chat_message("assistant"):
#         with st.spinner("Brain Orchestrating..."):
#             try:
#                 initial_state = {
#                     "input_prompt": prompt,
#                     "target_agent": "",
#                     "agent_raw_output": "",
#                     "ui_signals": [],
#                 }

#                 final_state = agentic_brain.invoke(initial_state)

#                 response_text = final_state.get(
#                     "agent_raw_output", "Agent failed to respond."
#                 )

#                 st.markdown(response_text)

#                 with st.expander("📡 Raw UI Signals (Zustand Context)"):
#                     st.json(final_state.get("ui_signals", []))

#                 st.session_state.messages.append(
#                     {"role": "assistant", "content": response_text}
#                 )

#             except Exception as e:
#                 st.error(f"Execution Error: {str(e)}")

import json
import os
import re
import sys
import streamlit as st

# ==============================================================================
# 1. GLOBAL JSON.LOADS SAFE PATCH
# Prevents `TypeError: the JSON object must be str, bytes or bytearray, not list`
# inside orchestrator/UI_CONTROLLER when Gemini returns content blocks.
# ==============================================================================
_original_json_loads = json.loads


def _extract_text_from_blocks(obj):
    if isinstance(obj, list):
        # Extract 'text' from Gemini content blocks: [{'type': 'text', 'text': '...'}]
        extracted = "".join(
            block.get("text", "")
            for block in obj
            if isinstance(block, dict) and block.get("type") == "text"
        )
        return extracted if extracted else json.dumps(obj)
    if isinstance(obj, dict):
        return json.dumps(obj)
    return obj


def _safe_json_loads(s, *args, **kwargs):
    normalized = _extract_text_from_blocks(s)
    if isinstance(normalized, str):
        normalized = re.sub(
            r"^```(?:json)?\s*|\s*```$", "", normalized.strip()
        )
    return _original_json_loads(normalized, *args, **kwargs)


json.loads = _safe_json_loads
# ==============================================================================

# Absolute Path Fix to Project Root
root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
if root_path not in sys.path:
    sys.path.insert(0, root_path)

# Import the brain using the full package path
try:
    from orchestrator.src.graph import agentic_brain
except ImportError as e:
    st.error(f"Structural Error: {e}")
    st.stop()


def normalize_to_str(raw_output) -> str:
    """Converts Gemini content-block lists or dicts into a clean string."""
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


def render_agent_response(raw_output) -> str:
    """Parses JSON opportunities and renders clean cards on the Streamlit frontend."""
    clean_text = normalize_to_str(raw_output)

    try:
        data = _original_json_loads(clean_text)

        if isinstance(data, dict) and "opportunities" in data:
            md_lines = []
            if data.get("message"):
                md_lines.append(f"**{data['message']}**\n")

            for idx, opp in enumerate(data["opportunities"], start=1):
                title = opp.get("title", "Market Opportunity")
                country = opp.get("country", "Unknown")
                note = opp.get("note", "")
                lat = opp.get("latitude", "")
                lon = opp.get("longitude", "")

                md_lines.append(f"### {idx}. {title} — {country}")
                if lat != "" and lon != "":
                    md_lines.append(f"📍 **Coordinates:** `{lat}, {lon}`")
                if note:
                    md_lines.append(f"\n{note}\n")
                md_lines.append("---")

            formatted_md = "\n".join(md_lines)
            st.markdown(formatted_md)
            return formatted_md

        # Valid JSON without 'opportunities' key
        st.json(data)
        return f"```json\n{json.dumps(data, indent=2)}\n```"

    except (json.JSONDecodeError, TypeError):
        # Standard conversational text response
        st.markdown(clean_text)
        return clean_text


# ==============================================================================
# 2. STREAMLIT UI
# ==============================================================================
st.set_page_config(page_title="TradeMind | Brain Lab", layout="wide")
st.title("🤖 TradeMind Agentic Workstation")
st.subheader("Neural Test Environment for Agentic Brain Orchestration")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Enter trade command..."):
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Brain Orchestrating..."):
            try:
                initial_state = {
                    "input_prompt": prompt,
                    "target_agent": "",
                    "agent_raw_output": "",
                    "ui_signals": [],
                }

                final_state = agentic_brain.invoke(initial_state)

                raw_output = final_state.get(
                    "agent_raw_output", "Agent failed to respond."
                )

                formatted_markdown = render_agent_response(raw_output)

                with st.expander("📡 Raw UI Signals (Zustand Context)"):
                    st.json(final_state.get("ui_signals", []))

                st.session_state.messages.append(
                    {"role": "assistant", "content": formatted_markdown}
                )

            except Exception as e:
                st.error(f"Execution Error: {str(e)}")