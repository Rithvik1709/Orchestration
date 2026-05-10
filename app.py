import json
import os
from pathlib import Path

import streamlit as st

from agents import access_agent, parser_agent, ticket_agent


BASE_DIR = Path(__file__).resolve().parent
EVENTS_PATH = BASE_DIR / "data" / "events.json"
POLICY_PATH = BASE_DIR / "data" / "policy.json"

st.set_page_config(page_title="JML Multi-Agent Pipeline", layout="wide")
st.title("JML Multi-Agent Pipeline")
st.caption("Powered by Groq + Llama 3.3 — Identity Lifecycle Demo")

if not os.environ.get("GROQ_API_KEY"):
    st.warning("GROQ_API_KEY is not set. The demo will load, but agent runs will fail until you add it.")

with POLICY_PATH.open("r", encoding="utf-8") as handle:
    policy = json.load(handle)

with EVENTS_PATH.open("r", encoding="utf-8") as handle:
    events = json.load(handle)

sample_map = {
    "Joiner — Priya Sharma": json.dumps(events[0], indent=2),
    "Mover — James Okafor (has missing fields)": json.dumps(events[1], indent=2),
    "Leaver — Chen Wei": json.dumps(events[2], indent=2),
}

st.sidebar.header("Sample Events")
if st.sidebar.button("Joiner — Priya Sharma", use_container_width=True):
    st.session_state["input"] = sample_map["Joiner — Priya Sharma"]
if st.sidebar.button("Mover — James Okafor (has missing fields)", use_container_width=True):
    st.session_state["input"] = sample_map["Mover — James Okafor (has missing fields)"]
if st.sidebar.button("Leaver — Chen Wei", use_container_width=True):
    st.session_state["input"] = sample_map["Leaver — Chen Wei"]

input_value = st.text_area(
    "Paste HR Event JSON",
    value=st.session_state.get("input", sample_map["Joiner — Priya Sharma"]),
    height=220,
)

run_clicked = st.button("Run Pipeline", type="primary")

if run_clicked:
    try:
        raw_event = json.loads(input_value)
    except json.JSONDecodeError as exc:
        st.error(f"Invalid JSON: {exc}")
    else:
        parsed = None
        access = None
        ticket = None

        with st.status("Agent 1 — Parsing HR event", expanded=True) as status:
            try:
                parsed = parser_agent(raw_event)
                st.success(f"Parsed {parsed.get('event_type')} for {parsed.get('name')}")
                st.json(parsed)
                status.update(label="Agent 1 — Parsing HR event", state="complete")
            except Exception as exc:
                status.update(label="Agent 1 — Parsing HR event", state="error")
                st.error(str(exc))

        if parsed is not None:
            with st.status("Agent 2 — Deciding access", expanded=True) as status:
                try:
                    access = access_agent(parsed, policy)
                    provision = access.get("apps_to_provision", [])
                    revoke = access.get("apps_to_revoke", [])

                    st.markdown("**Apps to provision**")
                    if provision:
                        for app in provision:
                            st.success(app)
                    else:
                        st.success("None")

                    st.markdown("**Apps to revoke**")
                    if revoke:
                        for app in revoke:
                            st.error(app)
                    else:
                        st.error("None")

                    st.json(access)
                    status.update(label="Agent 2 — Deciding access", state="complete")
                except Exception as exc:
                    status.update(label="Agent 2 — Deciding access", state="error")
                    st.error(str(exc))

        if access is not None:
            with st.status("Agent 3 — Writing ITSM ticket", expanded=True) as status:
                try:
                    ticket = ticket_agent(parsed, access)
                    metric_left, metric_right = st.columns(2)
                    metric_left.metric("Ticket ID", ticket.get("ticket_id", ""))
                    metric_right.metric("Priority", ticket.get("priority", ""))
                    st.json(ticket)
                    status.update(label="Agent 3 — Writing ITSM ticket", state="complete")
                except Exception as exc:
                    status.update(label="Agent 3 — Writing ITSM ticket", state="error")
                    st.error(str(exc))

        if ticket is not None:
            st.download_button(
                label="Download full ticket JSON",
                data=json.dumps(ticket, indent=2),
                file_name=f"{ticket.get('ticket_id', 'ticket')}.json",
                mime="application/json",
            )
            st.balloons()
