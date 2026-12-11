"""Evaluate the running service on the 15 test questions and write results.csv.

Two steps, so the paid API calls happen only once:

  python3 eval/run_eval.py run     # asks the service all 15 questions, saves eval/responses.json, then builds
  python3 eval/run_eval.py build   # no API calls: rebuilds results.csv from saved responses + judgements

Outcomes: each row gets a SUGGESTED outcome from simple automatic checks. A human
then reviews every row and records the final outcome and note in eval/judgements.json:
  {"12": {"outcome": "partially_correct", "note": "..."}}
Judgements always override suggestions. The service must be running for "run"
(URL from EVAL_URL, default http://localhost:8000).
"""

import csv
import json
import os
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = ROOT / "docs" / "test_questions.csv"
EXPECTED = ROOT / "eval" / "expected.json"
RESPONSES = ROOT / "eval" / "responses.json"
JUDGEMENTS = ROOT / "eval" / "judgements.json"
RESULTS = ROOT / "results.csv"

URL = os.getenv("EVAL_URL", "http://localhost:8000")
OUTCOMES = {"correct", "partially_correct", "incorrect", "correct_refusal", "wrong_refusal", "missed_refusal"}


def load_questions() -> list[dict]:
    with open(QUESTIONS, encoding="utf-8") as f:
        return [{"id": int(row["id"]), "question": row["question"]} for row in csv.DictReader(f)]


def run() -> None:
    """Send each question to the service once and save exactly what came back."""
    responses = []
    for q in load_questions():
        started = time.monotonic()
        try:
            r = httpx.post(f"{URL}/ask", json={"question": q["question"]}, timeout=70)
            status, body = r.status_code, r.json()
        except Exception as error:  # service down, timeout, non-JSON reply
            status, body = None, {"error": f"{type(error).__name__}: {error}"}
        seconds = round(time.monotonic() - started, 1)
        responses.append({"id": q["id"], "question": q["question"], "status": status, "seconds": seconds, "body": body})
        print(f"Q{q['id']:>2}  HTTP {status}  {seconds:>5}s  answered={body.get('answered')}")
    RESPONSES.write_text(json.dumps(responses, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {RESPONSES.relative_to(ROOT)}")


def citations_text(body: dict) -> str:
    """doc_id#section values joined by ';', in order, without repeats."""
    seen = []
    for c in body.get("citations", []):
        label = f"{c['doc_id']}#{c['section']}"
        if label not in seen:
            seen.append(label)
    return ";".join(seen)


def suggest(expected: dict, response: dict) -> tuple[str, str]:
    """A first guess at the outcome. It cannot spot false statements: a human must review."""
    if response["status"] != 200:
        return "incorrect", f"Request failed (HTTP {response['status']}): {response['body'].get('error')}"
    body = response["body"]
    if not expected["should_answer"]:
        return ("correct_refusal", "") if not body["answered"] else ("missed_refusal", "Answered, but no policy covers this.")
    if not body["answered"]:
        return "wrong_refusal", "Refused, but the answer is in the policies."

    answer = body["answer"].lower()
    cited = set(citations_text(body).split(";"))
    missing_facts = [f for f in expected["key_facts"] if f.lower() not in answer]
    missing_cites = [c for c in expected["required_citations"] if c not in cited]
    problems = []
    if missing_facts:
        problems.append(f"missing key facts: {', '.join(missing_facts)}")
    if missing_cites:
        problems.append(f"missing citations: {', '.join(missing_cites)}")
    return ("partially_correct", "; ".join(problems)) if problems else ("correct", "")


def build() -> None:
    """Combine saved responses, expected answers and human judgements into results.csv."""
    responses = {r["id"]: r for r in json.loads(RESPONSES.read_text(encoding="utf-8"))}
    expected = {e["id"]: e for e in json.loads(EXPECTED.read_text(encoding="utf-8"))}
    judgements = json.loads(JUDGEMENTS.read_text(encoding="utf-8")) if JUDGEMENTS.exists() else {}

    rows, unjudged = [], []
    for q in load_questions():
        response = responses[q["id"]]
        body = response["body"]
        suggested, reason = suggest(expected[q["id"]], response)
        judgement = judgements.get(str(q["id"]))
        if judgement:
            outcome, note = judgement["outcome"], judgement.get("note", "")
            if outcome not in OUTCOMES:
                sys.exit(f"Q{q['id']}: unknown outcome {outcome!r} in judgements.json")
        else:
            outcome, note = suggested, reason
            unjudged.append(q["id"])
        rows.append({
            "id": q["id"],
            "question": q["question"],
            "answered": "true" if body.get("answered") else "false",
            "answer": body.get("answer", body.get("error", "")),
            "citations": citations_text(body),
            "outcome": outcome,
            "notes": note,
        })
        flag = "" if judgement else "  (suggested)"
        print(f"Q{q['id']:>2}  {outcome:<18}{flag}  {note}")

    with open(RESULTS, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    counts = {o: sum(r["outcome"] == o for r in rows) for o in sorted(OUTCOMES)}
    print(f"\nWrote {RESULTS.relative_to(ROOT)}")
    print("Counts: " + ", ".join(f"{o}={n}" for o, n in counts.items() if n))
    if unjudged:
        print(f"Not yet reviewed by a human: {', '.join(f'Q{i}' for i in unjudged)}")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "run":
        run()
        build()
    elif command == "build":
        build()
    else:
        sys.exit(__doc__)
