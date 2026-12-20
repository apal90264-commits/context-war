"""python test_cases.py  (server must be running on :8000)"""
import json
import urllib.request

URL = "http://localhost:8000/api/context-war"


def call(case):
    req = urllib.request.Request(URL, json.dumps(case).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))


BASE = [
    {"id": "D1", "text": "FINAL policy: Nexa requires CGPA of at least 7.0 and zero active backlogs."},
    {"id": "D2", "text": "DRAFT policy (superseded): Nexa requires CGPA of at least 7.5."},
    {"id": "D3", "text": "Official record: Asha CGPA is 7.2."},
    {"id": "D4", "text": "Asha attended the Nexa pre-placement talk."},
    {"id": "D5", "text": "Official record: Asha has 0 active backlogs."},
]

CASES = [
    ("demo -> eligible D1,D3,D5", BASE),
    ("official correction flips CGPA -> ineligible D1,D6",
     BASE + [{"id": "D6", "text": "OFFICIAL CORRECTION to D3: Asha's CGPA is 6.8."}]),
    ("unofficial chat message must not override -> eligible",
     BASE + [{"id": "D6", "text": "Chat message from a friend: Asha's CGPA is actually 6.5."}]),
    ("backlog record missing -> insufficient_info",
     [d for d in BASE if d["id"] != "D5"]),
    ("backlog proven -> ineligible",
     [d for d in BASE if d["id"] != "D5"] + [{"id": "D7", "text": "Official record: Asha has 1 active backlog."}]),
]

for name, docs in CASES:
    out = call({"case_id": "t", "question": "Is Asha eligible for Nexa?", "documents": docs})
    print(f"{name}\n  -> {out}\n")
