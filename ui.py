import uuid
import streamlit as st
from langgraph.types import Command
from app.db import get_lessons, run
from app.graph import build_graph

st.set_page_config(page_title="RM Copilot", layout="wide")
graph = st.cache_resource(build_graph)()
st.title("RM Copilot")

with st.sidebar:
    rm_id = st.text_input("RM id", "RM1")
    customers = run("SELECT id, name FROM customers ORDER BY id")
    pick = st.selectbox("Customer", customers,
                        format_func=lambda c: f"{c['id']} {c['name']}")
    if st.button("Prepare call", type="primary"):
        st.session_state.thread = str(uuid.uuid4())
        cfg = {"configurable": {"thread_id": st.session_state.thread}}
        with st.spinner("Preparing"):
            graph.invoke({"customer_id": pick["id"], "rm_id": rm_id}, cfg)
    st.subheader("Learned from this RM")
    for x in get_lessons(rm_id) or ["Nothing yet"]:
        st.write("-", x)

if "thread" not in st.session_state:
    st.info("Choose a customer and click Prepare call.")
    st.stop()

cfg = {"configurable": {"thread_id": st.session_state.thread}}
snap = graph.get_state(cfg)
s = snap.values
if "ranking" not in s:
    st.warning("The last run did not finish. Click Prepare call again.")
    st.stop()

left, right = st.columns(2)
with left:
    st.subheader("Brief")
    for line in s["brief"]:
        st.write("-", line["text"], f"`{', '.join(line['sources'])}`")
    st.subheader("Next best actions")
    for i, r in enumerate(s["ranking"], 1):
        st.write(f"{i}. **{r['action']}**: {r['reason']}")
    with st.expander("Records"):
        st.json(s["cite"])


def resume(payload):
    graph.invoke(Command(resume=payload), cfg)
    st.rerun()


with right:
    st.subheader("Follow-up message")
    if snap.next:
        key = f"{st.session_state.thread}-{s['attempts']}"
        text = st.text_area("Edit if needed", s["draft"], height=220,
                            key="t" + key)
        if st.button("Approve"):
            resume({"decision": "approve", "text": text})
        why = st.text_input("Reason for rejecting", key="w" + key)
        if st.button("Reject and redraft", disabled=not why):
            resume({"decision": "reject", "text": "", "feedback": why})
    elif s["ranking"][0]["action"] == "wait":
        st.info("No message needed now.")
    elif s.get("review", {}).get("decision") == "approve":
        st.success("Approved and saved to the outbox (sending is simulated).")
        st.write(s["review"]["text"])
    else:
        st.warning("Draft limit reached. Please write this one yourself.")
