import os
import sys
import streamlit as st

root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
if root_path not in sys.path:
    sys.path.insert(0, root_path)

try:
    from orchestrator.src.graph import agentic_brain
except ImportError as e:
    st.error(f"Structural Error: {e}")
    st.stop()


def format_signals_for_chat(ui_signals: list, fallback_text: str) -> str:
    if not ui_signals:
        return str(fallback_text)

    md_parts = []
    for signal in ui_signals:
        agent_name = signal.get("agent", "agent").replace("_", " ").title()
        payload = signal.get("payload", {})

        md_parts.append(f"**Agent:** `{agent_name}`\n")
        if payload.get("message"):
            md_parts.append(f"**{payload['message']}**\n")

        for key, value in payload.items():
            if key in ("message", "timestamp") or not value:
                continue

            section_title = key.replace("_", " ").title()
            md_parts.append(f"### {section_title}")

            if isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        lines = [
                            f"- **{k.replace('_', ' ').title()}:** {v}"
                            for k, v in item.items()
                            if v
                        ]
                        md_parts.append("\n".join(lines) + "\n---")
                    else:
                        md_parts.append(f"- {item}")
            elif isinstance(value, dict):
                for k, v in value.items():
                    md_parts.append(f"- **{k.replace('_', ' ').title()}:** {v}")
            else:
                md_parts.append(str(value))

            md_parts.append("")

    return "\n".join(md_parts) if md_parts else str(fallback_text)


st.set_page_config(page_title="TradeMind | Brain Lab", layout="wide")
st.title("🤖 TradeMind Agentic Workstation")
st.subheader("Neural Test Environment for 8-Agent Brain Orchestration")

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

                ui_signals = final_state.get("ui_signals", [])
                raw_output = final_state.get("agent_raw_output", "Agent failed to respond.")

                formatted_response = format_signals_for_chat(ui_signals, raw_output)
                st.markdown(formatted_response)

                with st.expander("📡 Raw UI Signals (Zustand Context)"):
                    st.json(ui_signals)

                st.session_state.messages.append(
                    {"role": "assistant", "content": formatted_response}
                )

            except Exception as e:
                st.error(f"Execution Error: {str(e)}")