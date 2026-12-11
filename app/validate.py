"""Check every citation against the policy text, the way the grader does."""

import re
from difflib import SequenceMatcher

from app.ingest import Section

# Minimum similarity to accept a repaired quote. Kept high on purpose: at 0.6 a quote
# could be "repaired" into a different sentence that proves a different fact (D7).
REPAIR_THRESHOLD = 0.85


def normalise(text: str) -> str:
    """Mirror the grader: ignore the markdown symbols *, # and -, and extra spaces."""
    text = re.sub(r"[*#-]", "", text)
    return " ".join(text.split())


def best_span(quote: str, source: str) -> tuple[str, float]:
    """Find the run of words in source most similar to quote, and its similarity (0 to 1)."""
    quote_words, source_words = quote.split(), source.split()
    best, best_score = "", 0.0
    n = len(quote_words)
    # Try every window of roughly the quote's length (a couple of words shorter or longer).
    for size in range(max(1, n - 2), n + 3):
        for start in range(0, max(1, len(source_words) - size + 1)):
            candidate = " ".join(source_words[start : start + size])
            score = SequenceMatcher(None, quote, candidate).ratio()
            if score > best_score:
                best, best_score = candidate, score
    return best, best_score


def check_citation(citation: dict, sections: dict[tuple[str, str], Section]) -> tuple[dict | None, str]:
    """Return (the citation to keep, or None to drop it) and what happened."""
    key = (citation.get("doc_id", ""), str(citation.get("section", "")))
    section = sections.get(key)
    if section is None:
        return None, f"dropped: no section {key[0]}#{key[1]}"

    quote = normalise(citation.get("quote", ""))
    source = normalise(section.body)
    if not quote:
        return None, "dropped: empty quote"
    # 1. Exact match in the cited section.
    if quote in source:
        return {"doc_id": key[0], "section": key[1], "quote": citation["quote"].strip()}, "exact"

    # 2. Exact match in another section of the same document: fix the section number.
    for (doc_id, number), other in sections.items():
        if doc_id == key[0] and quote in normalise(other.body):
            return {"doc_id": doc_id, "section": number, "quote": citation["quote"].strip()}, f"section corrected to {number}"

    # 3. A small wording slip in the cited section: use the real wording.
    span, score = best_span(quote, source)
    if score > REPAIR_THRESHOLD:
        return {"doc_id": key[0], "section": key[1], "quote": span}, f"repaired (similarity {score:.2f})"

    # 4. Otherwise drop it: no citation is better than a misleading one.
    return None, f"dropped: best match only {score:.2f}"


def validate_citations(citations: list[dict], sections: list[Section]) -> tuple[list[dict], list[str]]:
    """Keep only citations whose quote is found in the cited section. Duplicates are removed."""
    by_key = {(s.doc_id, s.number): s for s in sections}
    kept, log, seen = [], [], set()
    for citation in citations:
        result, outcome = check_citation(citation, by_key)
        log.append(f"{citation.get('doc_id')}#{citation.get('section')}: {outcome}")
        if result is not None:
            fingerprint = (result["doc_id"], result["section"], normalise(result["quote"]))
            if fingerprint not in seen:
                seen.add(fingerprint)
                kept.append(result)
    return kept, log


if __name__ == "__main__":
    # Quick check: python -m app.validate  (made-up quotes, not the test questions)
    from app.ingest import load_sections

    cases = [
        ("exact, with markdown", "04_business_travel_policy", "4", "Domestic hotels: maximum **NGN 80,000 per night**."),
        ("exact, no markdown, extra spaces", "04_business_travel_policy", "4", "Domestic hotels:   maximum NGN 80,000 per night."),
        ("small wording slip", "06_it_equipment_and_security_policy", "3", "Passwords must be at least 12 characters in length."),
        ("invented sentence", "05_expense_reimbursement_policy", "5", "Employees get a free lunch every Friday."),
        ("real quote, wrong section", "04_business_travel_policy", "5", "Domestic hotels: maximum NGN 80,000 per night."),
        ("document does not exist", "11_pension_policy", "1", "The company contributes 10% to your pension."),
    ]
    sections = load_sections()
    for label, doc_id, number, quote in cases:
        kept, log = validate_citations([{"doc_id": doc_id, "section": number, "quote": quote}], sections)
        print(f"{label:34} -> {log[0]}")
        if kept and (kept[0]["quote"] != quote or kept[0]["section"] != number):
            print(f"{'':34}    now cites:  {kept[0]['doc_id']}#{kept[0]['section']} {kept[0]['quote']!r}")
