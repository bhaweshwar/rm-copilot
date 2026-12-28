"""Rules that find facts and candidate actions. No LLM calls here."""
from datetime import date
from app.db import run

AS_OF = date(2026, 12, 28)  # fixed so the synthetic data stays valid
RENEWAL_DAYS, LAPSED_DAYS = 30, 90
PRIORITY = ["resolve_complaint", "follow_up_promise", "renewal_call",
            "recover_lapsed", "offer_health", "offer_term_life", "wait"]


def analyse(customer_id):
    """Returns (citables: id -> text, candidates: action -> evidence ids)."""
    c = run("SELECT * FROM customers WHERE id = ?", (customer_id,))[0]
    pols = run("SELECT * FROM policies WHERE customer_id = ?", (customer_id,))
    ints = run("SELECT * FROM interactions WHERE customer_id = ? ORDER BY day",
               (customer_id,))
    cite = {c["id"]: f"{c['name']}, age {c['age']}, "
                     f"{c['dependents']} dependents"}
    for p in pols:
        cite[p["id"]] = (f"{p['type']} policy, premium {p['premium']}, "
                         f"end date {p['end_date']}")
    for i in ints:
        extra = f" [status: {i['status']}]" if i["status"] else ""
        extra += f" [due: {i['due']}]" if i["due"] else ""
        cite[i["id"]] = f"{i['day']} {i['kind']}: {i['text']}{extra}"

    candidates = {}

    def fact(action, text, *records):
        fid = f"F{sum(k.startswith('F') for k in cite) + 1}"
        cite[fid] = text
        candidates.setdefault(action, []).extend([fid, *records])

    if c["do_not_contact"]:
        fact("wait", "Customer is on the do-not-contact list", c["id"])
        return cite, candidates

    for i in ints:
        if i["kind"] == "complaint" and i["status"] == "open":
            fact("resolve_complaint", "Open complaint, so selling is blocked",
                 i["id"])
    if candidates:
        return cite, candidates  # hard block: nothing else is allowed

    for i in ints:
        if i["kind"] == "promise" and i["status"] == "open" and i["due"]:
            left = (date.fromisoformat(i["due"]) - AS_OF).days
            if left <= 2:
                when = f"{-left} days overdue" if left < 0 else (
                    f"due in {left} days")
                fact("follow_up_promise", f"Promise to customer is {when}",
                     i["id"])
    held = set()
    for p in pols:
        left = (date.fromisoformat(p["end_date"]) - AS_OF).days
        if left < -LAPSED_DAYS:
            continue
        held.add(p["type"])
        if left < 0:
            fact("recover_lapsed",
                 f"{p['type']} policy lapsed {-left} days ago", p["id"])
        elif left <= RENEWAL_DAYS:
            fact("renewal_call",
                 f"{p['type']} policy renewal due in {left} days", p["id"])
    if "health" not in held:
        fact("offer_health", "No health cover with us", c["id"])
    if "life" not in held and c["dependents"] > 0 and c["age"] <= 60:
        fact("offer_term_life", "Has dependents but no life cover with us",
             c["id"])
    fact("wait", "Option to make no contact now", c["id"])
    return cite, candidates


def baseline(candidates):
    """Rule-only choice, used to check whether the LLM adds anything."""
    return min(candidates, key=PRIORITY.index)
