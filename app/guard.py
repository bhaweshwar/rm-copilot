"""Checks on LLM output. The LLM proposes; this code disposes."""
import re
from app.facts import PRIORITY


def numbers(text):
    text = re.sub(r"\b[A-Z]+-?\d+\b", " ", text).replace(",", "")
    return {int(n) for n in re.findall(r"\d+", text)}


def check_brief(lines, cite):
    """Keep lines whose sources exist and whose numbers are in them."""
    kept, dropped = [], []
    for line in lines:
        known = [s for s in line["sources"] if s in cite]
        allowed = set().union(*(numbers(cite[s]) for s in known))
        ok = (known and len(known) == len(line["sources"])
              and numbers(line["text"]) <= allowed)
        (kept if ok else dropped).append(line)
    return kept, dropped


def check_ranking(ranked, complaint_id, cite, candidates):
    """Only candidate actions survive. A hidden complaint blocks selling."""
    if (complaint_id in cite and complaint_id.startswith("INT-")
            and set(candidates) != {"wait"}):
        reason = next((r["reason"] for r in ranked
                       if r["action"] == "resolve_complaint"),
                      "Unlogged complaint found in the notes")
        return [{"action": "resolve_complaint", "reason": reason,
                 "sources": [complaint_id]}]
    out, seen = [], set()
    for r in ranked:
        if r["action"] in candidates and r["action"] not in seen:
            seen.add(r["action"])
            out.append({**r, "sources": candidates[r["action"]]})
    for a in PRIORITY:
        if a in candidates and a not in seen:
            out.append({"action": a, "reason": "Added by rules",
                        "sources": candidates[a]})
    return out


def check_lesson(lesson, customer_name):
    """Lessons are about style. Drop any that carry customer details."""
    lesson = lesson.strip()
    if not lesson or len(lesson) > 200:
        return None
    if any(p.lower() in lesson.lower() for p in customer_name.split()):
        return None
    return lesson
