"""Does one RM edit change later drafts? Compares with and without memory."""
import json
import os
import re
import time
from app import llm
from app.db import ROOT, run
from app.graph import make_plan
from app.guard import check_lesson

CHECKS = {
    "starts_with_namaste": lambda t: t.strip().lower().startswith("namaste"),
    "closing_phrase": lambda t: "call me any time" in t.lower(),
    "under_50_words": lambda t: len(t.split()) <= 50,
}


def pause():
    if not llm.MOCK:
        time.sleep(float(os.getenv("EVAL_DELAY", "4")))


def write(cid, lessons):
    p = make_plan(cid)
    pause()
    top = p["ranking"][0]
    text = llm.draft(p["cite"], top["action"], top["reason"], lessons)
    pause()
    return text


def main():
    teacher, others = "C01", ["C02", "C03", "C04", "C05", "C06", "C13"]
    name = run("SELECT name FROM customers WHERE id = ?", (teacher,))[0]["name"]
    before = write(teacher, [])
    body = " ".join(re.split(r"(?<=[.!?])\s+", before.strip())[1:3])
    after = f"Namaste {name},\n{body}\nCall me any time."
    lesson = check_lesson(llm.learn(before, after), name)
    pause()
    print("Lesson learned:", lesson)
    if not lesson:
        raise SystemExit("No usable lesson was learned")
    scores = {}
    for label, lessons in [("without_memory", []), ("with_memory", [lesson])]:
        drafts = [write(cid, lessons) for cid in others]
        scores[label] = {k: sum(f(d) for d in drafts)
                         for k, f in CHECKS.items()}
        print(label, scores[label], "out of", len(others))
    if llm.MOCK:
        print("MOCK RUN: do not report these numbers")
    else:
        (ROOT / "results").mkdir(exist_ok=True)
        (ROOT / "results/memory.json").write_text(json.dumps(
            {"model": llm.MODEL, "lesson": lesson, "scores": scores,
             "customers": len(others)}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
