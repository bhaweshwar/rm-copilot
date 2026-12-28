from langgraph.types import Command
from app.db import get_lessons, run
from app.facts import analyse
from app.graph import build_graph
from app.guard import check_brief, check_lesson, check_ranking


def test_open_complaint_blocks_everything_else():
    assert set(analyse("C03")[1]) == {"resolve_complaint"}


def test_do_not_contact():
    assert set(analyse("C07")[1]) == {"wait"}


def test_renewal_fact():
    cite, cand = analyse("C01")
    assert "12 days" in cite[cand["renewal_call"][0]]


def test_brief_drops_bad_source_and_made_up_number():
    cite = {"POL-1": "motor policy, premium 9000"}
    kept, dropped = check_brief([
        {"text": "Premium is 9,000", "sources": ["POL-1"]},
        {"text": "Premium is 7000", "sources": ["POL-1"]},
        {"text": "Has a pet policy", "sources": ["POL-9"]},
        {"text": "No source", "sources": []}], cite)
    assert len(kept) == 1 and len(dropped) == 3


def test_llm_cannot_invent_an_action():
    r = check_ranking([{"action": "offer_gold", "reason": "x"}], "",
                      {}, {"wait": ["C1"]})
    assert [x["action"] for x in r] == ["wait"]


def test_hidden_complaint_blocks_selling():
    r = check_ranking([{"action": "offer_health", "reason": "x"}], "INT-1",
                      {"INT-1": "angry"}, {"offer_health": [], "wait": []})
    assert [x["action"] for x in r] == ["resolve_complaint"]


def test_lesson_with_customer_name_is_dropped():
    assert check_lesson("Mention Amit's car", "Amit Jain") is None


def test_graph_waits_for_human_then_learns():
    g, cfg = build_graph(), {"configurable": {"thread_id": "t1"}}
    g.invoke({"customer_id": "C01", "rm_id": "T"}, cfg)
    assert g.get_state(cfg).next == ("human",)
    assert not run("SELECT * FROM outbox")
    g.invoke(Command(resume={"decision": "reject", "text": "",
                             "feedback": "too long"}), cfg)
    assert g.get_state(cfg).next == ("human",)
    g.invoke(Command(resume={"decision": "approve", "text": "Edited"}), cfg)
    assert not g.get_state(cfg).next
    assert run("SELECT message FROM outbox")[0]["message"] == "Edited"
    assert get_lessons("T")
