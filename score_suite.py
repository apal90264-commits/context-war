"""Local scorer: builds 30-document cases with distractors and scores your server
with the contest formula (40 pts decision + up to 60 pts evidence).

  python score_suite.py http://localhost:8000          # score your running server
  python score_suite.py --selftest                      # check the scorer itself (perfect answers = 100)
"""
import json
import random
import sys
import time
import urllib.request

NAMES = ["Rohan", "Meera", "Vikram", "Sana", "Dev", "Isha", "Kabir", "Tara", "Arjun", "Nisha", "Yash", "Pooja"]
CLUBS = ["coding club", "robotics club", "dance society", "literary club", "photography club", "NSS unit"]


def distractors(rng, n, student, company):
    pool = set()
    while len(pool) < n:
        o = rng.choice(NAMES)
        k = rng.randint(0, 9)
        pool.add([
            f"Official transcript, {o}: CGPA {rng.randint(60, 95) / 10}.",
            f"Exam cell record, {o}: {rng.randint(0, 3)} active backlogs.",
            f"{student} is a member of the {rng.choice(CLUBS)}.",
            f"Hostel office: {o} has been allotted room {rng.randint(100, 499)}.",
            f"Library: {o} returned all books on time.",
            f"{student} attended the {company} pre-placement talk.",
            f"Notice: the {company} drive venue is Seminar Hall {rng.randint(1, 5)}.",
            f"Placement cell: {o} registered for a different drive, {rng.choice(['Apex', 'Quanta', 'Lumen'])}.",
            f"Message from a junior: I heard {company} changes its rules every year (unverified).",
            f"Canteen notice {k}: lunch timings changed for placement week.",
        ][k] + (f" [{rng.randint(1, 999)}]" if k in (7, 9) else ""))
    return list(pool)


def case(seed, name, decision, relevant, expected_sets, student="Asha", company="Nexa"):
    """relevant: list of (key, text). expected_sets: list of lists of keys."""
    rng = random.Random(seed)
    texts = list(relevant)
    extra = distractors(rng, 30 - len(texts), student, company)
    items = [(k, t) for k, t in texts] + [(None, t) for t in extra]
    rng.shuffle(items)
    docs, keymap = [], {}
    for n, (k, t) in enumerate(items, 1):
        docs.append({"id": f"D{n}", "text": t})
        if k:
            keymap[k] = f"D{n}"
    return {"name": name, "decision": decision,
            "body": {"case_id": f"T-{seed}", "question": f"Does {student} qualify for the {company} drive?", "documents": docs},
            "expected": [sorted(keymap[k] for k in s) for s in expected_sets]}


def suite():
    P = ("P", "Nexa drive policy (final): CGPA of at least 7.0 and zero active backlogs.")
    DRAFT = ("draft", "Nexa drive policy (draft): CGPA of at least 7.5.")
    MSG = ("msg", "Message from a senior: Nexa now needs a CGPA of 8.0.")
    CG = lambda v: ("cg", f"Official transcript, Asha: CGPA {v}.")
    BK0 = ("bk", "Exam cell record, Asha: no active backlogs.")
    return [
        case(1, "eligible, draft+rumour traps", "eligible", [P, DRAFT, MSG, CG(7.2), BK0], [["P", "cg", "bk"]]),
        case(2, "one fact flips -> ineligible (cgpa)", "ineligible", [P, DRAFT, MSG, CG(6.9), BK0], [["P", "cg"]]),
        case(3, "official correction -> ineligible", "ineligible",
             [P, CG(7.8), ("corr", "OFFICIAL CORRECTION to the transcript: Asha's CGPA is 6.9, not 7.8."), BK0], [["P", "corr"]]),
        case(4, "backlog proven -> ineligible", "ineligible",
             [P, CG(7.5), ("bk", "Exam cell record, Asha: 2 active backlogs.")], [["P", "bk"]]),
        case(5, "backlog record missing -> insufficient (policy alone)", "insufficient_info", [P, DRAFT, CG(7.5)], [["P"]]),
        case(6, "result pending -> insufficient (policy + notice)", "insufficient_info",
             [P, CG(7.5), ("pend", "Exam cell notice: Asha's re-exam result is pending; backlog status not final.")], [["P", "pend"]]),
        case(7, "two official records conflict", "insufficient_info",
             [P, ("a", "Official transcript, Asha: CGPA 7.4."), ("b", "Registrar record, Asha: CGPA 6.8."), BK0], [["P", "a", "b"]]),
        case(8, "rumour says ineligible, official says eligible", "eligible",
             [P, CG(7.1), BK0, ("msg", "Chat message: Asha was disqualified from Nexa last week.")], [["P", "cg", "bk"]]),
        case(9, "multi-requirement eligible (4 proofs)", "eligible",
             [("P", "Nexa drive policy (final): CGPA of at least 7.0, zero active backlogs, branch CSE or IT, registration on or before 10 Dec 2026."),
              CG(7.3), BK0, ("br", "Official record, Asha: branch is IT."), ("reg", "Placement cell: Asha registered for Nexa on 8 Dec 2026.")],
             [["P", "cg", "bk", "br", "reg"]]),
        case(10, "deadline missed -> ineligible", "ineligible",
             [("P", "Nexa drive policy (final): CGPA of at least 7.0 and registration on or before 10 Dec 2026."),
              CG(7.4), ("reg", "Placement cell: Asha registered for Nexa on 12 Dec 2026.")], [["P", "reg"]]),
    ]


def score(resp, c):
    ids = {d["id"] for d in c["body"]["documents"]}
    ev = resp.get("evidence") if isinstance(resp, dict) else None
    if (not isinstance(ev, list) or not 1 <= len(ev) <= 5 or len(set(ev)) != len(ev)
            or any(i not in ids for i in ev) or resp.get("decision") not in ("eligible", "ineligible", "insufficient_info")):
        return 0.0, "INVALID"
    pts = 40 if resp["decision"] == c["decision"] else 0
    best = max(min(60.0, 120 * len(set(ev) & set(e)) / (len(ev) + len(e))) for e in c["expected"])
    return pts + best, ""


def call(url, body):
    req = urllib.request.Request(url.rstrip("/") + "/api/context-war", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=300))


if __name__ == "__main__":
    cases = suite()
    selftest = "--selftest" in sys.argv
    url = next((a for a in sys.argv[1:] if a.startswith("http")), "http://localhost:8000")
    total = 0
    for c in cases:
        if selftest:
            resp = {"decision": c["decision"], "evidence": c["expected"][0]}
        else:
            try:
                resp = call(url, c["body"])
            except Exception as e:
                resp = {"error": str(e)}
            time.sleep(4)  # stay under the free-tier rate limit
        sc, flag = score(resp, c)
        total += sc
        print(f"{c['name']:<55} {sc:5.1f}/100 {flag}")
        if sc < 100 and not selftest:
            print(f"    got {resp.get('decision')} {resp.get('evidence')}   expected {c['decision']} {c['expected'][0]}")
            if resp.get("error") or resp.get("reason"):
                print("    why:", resp.get("error") or resp.get("reason"))
    print(f"\nAVERAGE: {total / len(cases):.1f} / 100")
