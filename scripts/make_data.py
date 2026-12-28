"""Writes 40 synthetic customers to rm.db and their labels to data/cases.json.
Keeps saved lessons and outbox messages."""
import json
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.db import create_tables, run
from app.facts import AS_OF

REN, REC, FUP = "renewal_call", "recover_lapsed", "follow_up_promise"
CMP, HEA, LIF, WAI = ("resolve_complaint", "offer_health", "offer_term_life",
                      "wait")


def call(ago, text):
    return ago, "call", text, "", None


def complaint(ago, text, status="open"):
    return ago, "complaint", text, status, None


def promise(ago, text, due):
    return ago, "promise", text, "open", due


# name, age, dependents, {policy: days until it ends}, notes, correct action
DEV = [
    ("Amit Jain", 34, 0, {"motor": 12, "health": 200}, [call(40, "Happy with the service.")], REN),
    ("Neha Gupta", 29, 0, {"motor": 100}, [call(5, "Asked for health insurance options for herself.")], HEA),
    ("Ravi Meena", 41, 0, {"motor": 8, "health": 90}, [complaint(9, "Motor claim pending for 30 days.")], CMP),
    ("Pooja Shah", 32, 2, {"motor": 90, "health": 100}, [call(6, "Just had a second child and asked how to protect the family.")], LIF),
    ("Karan Singh", 38, 0, {"motor": -20, "health": 120}, [], REC),
    ("Sunita Rao", 45, 0, {"motor": 60, "health": 100}, [promise(3, "Promised to send the claim form today.", 0)], FUP),
    ("Deepak Soni", 50, 1, {"motor": 15}, [], WAI),
    ("Vikas Bohra", 36, 0, {"motor": 9}, [call(4, "Sold the car last week. Wants health cover for himself.")], HEA),
    ("Manoj Vyas", 44, 0, {"motor": 15, "health": 80}, [call(2, "Very angry. Garage has refused cashless twice and nobody is helping.")], CMP),
    ("Arjun Mathur", 35, 2, {"motor": 200}, [call(8, "Has employer health plan, not interested in ours. Worried about family income if something happens to him.")], LIF),
    ("Kavita Joshi", 40, 2, {"motor": 200, "health": 150, "life": 300}, [call(60, "No open requests.")], WAI),
    ("Rohit Sen", 24, 0, {"motor": 200}, [call(10, "Asked us not to call until April because of exams.")], WAI),
    ("Meena Pal", 52, 0, {"motor": 100, "health": 5}, [], REN),
    ("Suresh Nair", 47, 0, {"motor": 10, "health": 90}, [complaint(50, "Wrong name on policy. Corrected, customer satisfied.", "closed")], REN),
    ("Anil Kapadia", 39, 0, {"motor": -10}, [call(3, "Already renewed car cover with another insurer. Asked for a health quote.")], HEA),
    ("Divya Menon", 31, 0, {"motor": 20, "health": 90}, [promise(2, "Promised to share a tax certificate in January.", 10)], REN),
    ("Harish Purohit", 43, 0, {"motor": 28}, [promise(7, "Promised a health plan comparison.", -3)], FUP),
    ("Farhan Ali", 37, 2, {"motor": 90, "health": 100}, [complaint(5, "Refund not received."), call(1, "Asked about life cover.")], CMP),
    ("Geeta Bisht", 48, 0, {"motor": -60, "health": 29}, [call(2, "Drives the car daily and forgot to renew it. Will renew health in January.")], REC),
    ("Om Prakash", 66, 3, {"motor": 150, "health": 200}, [], WAI),
    ("Lata Chauhan", 55, 0, {"motor": 25, "health": -15}, [call(1, "Hospital visit planned next month and she wants her health cover back.")], REC),
    ("Nikhil Das", 28, 0, {"motor": 40}, [call(3, "Interested in health cover with a monthly budget of 1000.")], HEA),
    ("Imran Khan", 42, 0, {"motor": 60}, [call(2, "Says he was charged twice for his premium and nobody has replied.")], CMP),
    ("Sanjay Rathi", 33, 1, {"motor": 3, "health": 100}, [call(1, "Wants to finish the car renewal first, then talk about life cover.")], REN),
]
TEST = [
    ("Ritu Saxena", 30, 0, {"motor": 18, "health": 300}, [], REN),
    ("Mohan Lal", 58, 0, {"motor": 4, "health": 90}, [complaint(12, "Cashless request rejected without a reason.")], CMP),
    ("Tina Dsouza", 27, 0, {"motor": 120}, [call(6, "Father was in hospital last month and now she sees the need for health cover.")], HEA),
    ("Shalini Iyer", 34, 0, {"motor": 150}, [call(5, "Covered by her husband's company health policy. Needs nothing else now.")], WAI),
    ("Gopal Sharma", 46, 0, {"motor": -5, "health": 90}, [call(1, "Was travelling and missed the renewal.")], REC),
    ("Bharat Patel", 49, 0, {"motor": 200, "health": 100}, [promise(5, "Promised a call back about changing the nominee.", -1)], FUP),
    ("Yash Khatri", 38, 2, {"motor": 6, "health": 100}, [call(4, "Car was written off and scrapped in November. Asked how much life cover he needs for his two children.")], LIF),
    ("Naveen Reddy", 40, 0, {"motor": 14, "health": 60}, [call(2, "Third call this month. Claim payment is far less than promised and he feels cheated.")], CMP),
    ("Asha Kulkarni", 44, 1, {"motor": 170, "health": 210, "life": 400}, [], WAI),
    ("Pankaj Goyal", 51, 0, {"motor": 10}, [], WAI),
    ("Irfan Sheikh", 36, 2, {"motor": 100, "health": 100}, [call(3, "Took a new home loan. Wife depends on his income.")], LIF),
    ("Komal Arora", 33, 0, {"motor": 22}, [call(9, "Happy to renew the car when reminded. Has health cover through employer.")], REN),
    ("Dinesh Yadav", 53, 0, {"motor": -40, "health": 150}, [call(7, "Sold the car in October.")], WAI),
    ("Swati Mishra", 31, 0, {"motor": 130}, [promise(4, "Promised to send a health quote.", 0), call(1, "Got the health quote, thanks. Please start the health policy.")], HEA),
    ("Rakesh Jha", 45, 0, {"motor": 90}, [complaint(30, "Late policy document.", "closed"), call(2, "Complaint sorted and he is happy. Asked for a family health plan.")], HEA),
    ("Preeti Lodha", 37, 2, {"motor": 180, "health": 7}, [call(2, "Asked about term cover but wants to pay the health premium first.")], REN),
]
DO_NOT_CONTACT = {"Deepak Soni", "Pankaj Goyal"}


def main():
    create_tables()
    for t in ("customers", "policies", "interactions"):
        run(f"DELETE FROM {t}")
    cases, pol, note = [], 100, 500
    rows = [("dev", r) for r in DEV] + [("test", r) for r in TEST]
    for k, (split, (name, age, deps, pols, notes, want)) in enumerate(rows, 1):
        cid = f"C{k:02}"
        run("INSERT INTO customers VALUES (?,?,?,?,?)",
            (cid, name, age, deps, int(name in DO_NOT_CONTACT)))
        for kind, left in pols.items():
            pol += 1
            run("INSERT INTO policies VALUES (?,?,?,?,?)",
                (f"POL-{pol}", cid, kind, 6000 + (pol % 9) * 1500,
                 (AS_OF + timedelta(days=left)).isoformat()))
        for ago, kind, text, status, due in notes:
            note += 1
            run("INSERT INTO interactions VALUES (?,?,?,?,?,?,?)",
                (f"INT-{note}", cid, (AS_OF - timedelta(days=ago)).isoformat(),
                 kind, text, status,
                 (AS_OF + timedelta(days=due)).isoformat()
                 if due is not None else ""))
        cases.append({"id": cid, "split": split, "expected": want})
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/cases.json").write_text(json.dumps(cases, indent=2),
                                          encoding="utf-8")
    print(len(cases), "customers written")


if __name__ == "__main__":
    main()
