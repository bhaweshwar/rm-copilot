"""plan -> draft -> human (pauses) -> learn -> end, or back to draft."""
from typing import TypedDict
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from app import llm
from app.db import get_lessons, run
from app.facts import analyse
from app.guard import check_brief, check_lesson, check_ranking

MAX_DRAFTS = 3


class State(TypedDict, total=False):
    customer_id: str
    rm_id: str
    cite: dict
    ranking: list
    brief: list
    dropped: list
    draft: str
    attempts: int
    review: dict
    lesson: str


def make_plan(customer_id):
    cite, candidates = analyse(customer_id)
    p = llm.plan(cite, candidates)
    brief, dropped = check_brief(p["brief"], cite)
    ranking = check_ranking(p["ranked"], p["unlogged_complaint"], cite,
                            candidates)
    return {"cite": cite, "ranking": ranking, "brief": brief,
            "dropped": dropped}


def plan_node(s: State):
    return {**make_plan(s["customer_id"]), "attempts": 0}


def draft_node(s: State):
    top = s["ranking"][0]
    text = llm.draft(s["cite"], top["action"], top["reason"],
                     get_lessons(s["rm_id"]),
                     s.get("review", {}).get("feedback", ""))
    return {"draft": text, "attempts": s["attempts"] + 1}


def human_node(s: State):
    # Resumes with {"decision": "approve"|"reject", "text", "feedback"}
    return {"review": interrupt({"draft": s["draft"]})}


def learn_node(s: State):
    r, lesson = s["review"], ""
    approved = r["decision"] == "approve"
    if approved:
        run("INSERT INTO outbox (rm_id, customer_id, action, message) "
            "VALUES (?,?,?,?)", (s["rm_id"], s["customer_id"],
                                 s["ranking"][0]["action"], r["text"]))
    if not approved or r["text"].strip() != s["draft"].strip():
        name = run("SELECT name FROM customers WHERE id = ?",
                   (s["customer_id"],))[0]["name"]
        lesson = check_lesson(llm.learn(s["draft"], r.get("text", ""),
                                        r.get("feedback", "")), name) or ""
        if lesson:
            run("INSERT INTO lessons (rm_id, lesson) VALUES (?,?)",
                (s["rm_id"], lesson))
    return {"lesson": lesson}


def after_plan(s: State):
    return END if s["ranking"][0]["action"] == "wait" else "draft"


def after_learn(s: State):
    again = s["review"]["decision"] == "reject" and s["attempts"] < MAX_DRAFTS
    return "draft" if again else END


def build_graph():
    g = StateGraph(State)
    g.add_node("plan", plan_node)
    g.add_node("draft", draft_node)
    g.add_node("human", human_node)
    g.add_node("learn", learn_node)
    g.add_edge(START, "plan")
    g.add_conditional_edges("plan", after_plan, ["draft", END])
    g.add_edge("draft", "human")
    g.add_edge("human", "learn")
    g.add_conditional_edges("learn", after_learn, ["draft", END])
    return g.compile(checkpointer=InMemorySaver())
