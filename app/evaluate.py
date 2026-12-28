"""python -m app.evaluate dev   (tune on this)
python -m app.evaluate test  (unseen: do not tune on this)"""
import json
import os
import sys
import time
from app.db import ROOT
from app.facts import analyse, baseline
from app.graph import make_plan
from app.llm import MOCK, MODEL


def main():
    split = sys.argv[1] if len(sys.argv) > 1 else "dev"
    if split not in ("dev", "test"):
        sys.exit("Use dev or test")
    cases = json.loads((ROOT / "data/cases.json").read_text(encoding="utf-8"))
    cases = [c for c in cases if c["split"] == split]
    n = {k: [0, 0] for k in ("llm_action", "rules_only_action",
                             "sold_despite_complaint", "unsupported_lines")}
    mistakes, failed = [], []

    def add(name, hit, total=1):
        n[name][0] += int(hit)
        n[name][1] += total

    for c in cases:
        try:
            p = make_plan(c["id"])
        except Exception as e:
            failed.append(c["id"])
            print(c["id"], "FAILED:", e)
            continue
        top, want = p["ranking"][0]["action"], c["expected"]
        base = baseline(analyse(c["id"])[1])
        add("llm_action", top == want)
        add("rules_only_action", base == want)
        if want == "resolve_complaint":
            add("sold_despite_complaint", top.startswith("offer"))
        add("unsupported_lines", len(p["dropped"]),
            len(p["dropped"]) + len(p["brief"]))
        if top != want:
            mistakes.append({"id": c["id"], "expected": want, "got": top,
                             "reason": p["ranking"][0]["reason"]})
        for d in p["dropped"]:
            print("  dropped line:", d)
        print(c["id"], want, "->", top)
        if not MOCK:
            time.sleep(float(os.getenv("EVAL_DELAY", "4")))

    print("\n" + ("MOCK RUN: do not report these numbers" if MOCK
                  else f"Model: {MODEL}"), "| split:", split)
    for name, (hit, total) in n.items():
        pct = f"{100 * hit / total:.1f}%" if total else "n/a"
        print(f"{name:23} {hit}/{total}  {pct}")
    print("failed to run          ", len(failed), failed)
    for m in mistakes:
        print("MISTAKE", m)
    if not MOCK:
        out = ROOT / "results"
        out.mkdir(exist_ok=True)
        (out / f"{split}.json").write_text(json.dumps(
            {"model": MODEL, "counts": n, "failed": failed,
             "mistakes": mistakes}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
