"""Contract tests for docs/API_CONTRACT.md. Claude and the embedding model are replaced
by fakes, so these run without an API key, without network and cost nothing.

Run: python -m pytest -v
"""

import pytest
from fastapi.testclient import TestClient

import app.llm as llm
import app.main as main
from app.llm import REFUSAL_TEXT, Citation, LLMAnswer, LLMError

REAL_QUOTE = {"doc_id": "04_business_travel_policy", "section": "4", "quote": "Domestic hotels: maximum NGN 80,000 per night."}
INVENTED_QUOTE = {"doc_id": "04_business_travel_policy", "section": "4", "quote": "Employees may stay in any hotel they like."}


class FakeRetriever:
    """Stands in for the real search: no embedding model to load."""

    def __init__(self, sections):
        self.sections = sections

    def search(self, question, top_k=8):
        return self.sections[:top_k]


def answer(*citations, answered=True, text="Yes, up to NGN 80,000 per night."):
    return LLMAnswer(answered=answered, answer=text, citations=[Citation(**c) for c in citations])


class FakeClaude:
    """Returns the given replies in order and records each call."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []

    def __call__(self, question, sections, strict=False, timeout=None):
        self.calls.append({"question": question, "strict": strict})
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "Retriever", FakeRetriever)

    def no_real_calls(*args, **kwargs):
        raise AssertionError("a test tried to call the real Claude API")

    monkeypatch.setattr(main, "ask_claude", no_real_calls)
    with TestClient(main.app) as test_client:  # "with" runs the startup code
        yield test_client


def use_claude(monkeypatch, *replies) -> FakeClaude:
    fake = FakeClaude(*replies)
    monkeypatch.setattr(main, "ask_claude", fake)
    return fake


def ask(client, question):
    return client.post("/ask", json={"question": question})


# --- GET /health ---


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# --- POST /ask: answered ---


def test_answered_has_exact_shape(client, monkeypatch):
    use_claude(monkeypatch, answer(REAL_QUOTE))
    response = ask(client, "Is NGN 70,000 a night within the hotel limit?")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert set(body) == {"question", "answered", "answer", "citations"}
    assert body["answered"] is True
    assert body["citations"] == [REAL_QUOTE]
    assert isinstance(body["citations"][0]["section"], str)


def test_question_is_echoed_exactly(client, monkeypatch):
    use_claude(monkeypatch, answer(REAL_QUOTE))
    question = "  hotel   limit?? "
    assert ask(client, question).json()["question"] == question


def test_wrong_section_is_corrected(client, monkeypatch):
    use_claude(monkeypatch, answer({**REAL_QUOTE, "section": "5"}))
    body = ask(client, "Hotel limit?").json()
    assert body["citations"][0]["section"] == "4"


# --- POST /ask: refused ---


def test_refusal_has_exact_shape(client, monkeypatch):
    # Even if Claude adds text or citations to a refusal, the API returns the fixed form.
    use_claude(monkeypatch, answer(REAL_QUOTE, answered=False, text="Not covered, sorry."))
    body = ask(client, "Can I bring my dog to the office?").json()
    assert body == {"question": "Can I bring my dog to the office?", "answered": False, "answer": REFUSAL_TEXT, "citations": []}


# --- Quote checking and the retry ---


def test_invented_quote_triggers_one_strict_retry(client, monkeypatch):
    fake = use_claude(monkeypatch, answer(INVENTED_QUOTE), answer(REAL_QUOTE))
    response = ask(client, "Hotel limit?")
    assert response.status_code == 200
    assert response.json()["citations"] == [REAL_QUOTE]
    assert [c["strict"] for c in fake.calls] == [False, True]


@pytest.mark.parametrize("bad_reply", [answer(INVENTED_QUOTE), answer()], ids=["invented-quote", "no-citations"])
def test_unverifiable_answer_is_500_not_refusal(client, monkeypatch, bad_reply):
    fake = use_claude(monkeypatch, bad_reply, bad_reply)
    response = ask(client, "Hotel limit?")
    assert response.status_code == 500
    assert "error" in response.json()
    assert len(fake.calls) == 2


# --- Errors ---


@pytest.mark.parametrize(
    "body",
    [{}, {"question": ""}, {"question": "   "}, {"question": "a" * 1001}, {"question": 5}, {"query": "hi"}],
    ids=["missing", "empty", "blank", "too-long", "not-a-string", "wrong-field"],
)
def test_bad_input_is_422(client, body):
    response = client.post("/ask", json=body)
    assert response.status_code == 422
    assert set(response.json()) == {"error"}


def test_body_that_is_not_json_is_422(client):
    response = client.post("/ask", content="hello", headers={"Content-Type": "application/json"})
    assert response.status_code == 422
    assert "error" in response.json()


def test_1000_characters_is_accepted(client, monkeypatch):
    use_claude(monkeypatch, answer(REAL_QUOTE))
    assert ask(client, "a" * 1000).status_code == 200


def test_provider_failure_is_500_not_refusal(client, monkeypatch):
    use_claude(monkeypatch, LLMError("Model provider timed out"))
    response = ask(client, "Hotel limit?")
    assert response.status_code == 500
    assert response.json() == {"error": "Model provider timed out"}


def test_missing_api_key_is_500(client, monkeypatch):
    # Uses the real ask_claude: with no key it must fail before any network call.
    monkeypatch.setattr(main, "ask_claude", llm.ask_claude)
    monkeypatch.setattr(llm, "_client", None)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    response = ask(client, "Hotel limit?")
    assert response.status_code == 500
    assert "ANTHROPIC_API_KEY" in response.json()["error"]


def test_unexpected_error_is_500(client, monkeypatch):
    use_claude(monkeypatch, RuntimeError("boom"))
    # By default the test client re-raises crashes to show the traceback; the real
    # server sends the 500 response instead, which is what we check here.
    client = TestClient(main.app, raise_server_exceptions=False)
    response = ask(client, "Hotel limit?")
    assert response.status_code == 500
    assert response.json() == {"error": "Internal server error"}
