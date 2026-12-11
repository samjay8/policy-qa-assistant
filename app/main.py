"""The web service: GET /health and POST /ask, following docs/API_CONTRACT.md."""

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from app.config import LLM_TIMEOUT_SECONDS, REQUEST_BUDGET_SECONDS
from app.ingest import load_sections
from app.llm import REFUSAL_TEXT, LLMError, ask_claude
from app.retriever import Retriever
from app.validate import validate_citations

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("policy_qa")

MIN_SECONDS_FOR_RETRY = 10  # don't start a second Claude call with less time than this left


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load everything once, before the server accepts requests, so no question
    # pays for model loading.
    sections = load_sections()
    app.state.sections = sections
    app.state.retriever = Retriever(sections)
    log.info("Loaded %d sections; ready", len(sections))
    yield


app = FastAPI(title="Company Policy Q&A Assistant", lifespan=lifespan)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

    @field_validator("question")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("question must not be blank")
        return value  # returned unchanged: the response must echo it exactly


class CitationOut(BaseModel):
    doc_id: str
    section: str
    quote: str


class AskResponse(BaseModel):
    question: str
    answered: bool
    answer: str
    citations: list[CitationOut]


@app.exception_handler(RequestValidationError)
async def bad_request(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Missing, empty, blank, too long, not a string, or not JSON at all.
    return JSONResponse(status_code=422, content={"error": "Send JSON like {\"question\": \"...\"} with 1 to 1000 characters."})


@app.exception_handler(LLMError)
async def provider_failure(request: Request, exc: LLMError) -> JSONResponse:
    log.error("LLM failure: %s", exc)
    return JSONResponse(status_code=500, content={"error": str(exc)})


@app.exception_handler(Exception)
async def internal_failure(request: Request, exc: Exception) -> JSONResponse:
    log.exception("Unexpected error")
    return JSONResponse(status_code=500, content={"error": "Internal server error"})


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(body: AskRequest) -> AskResponse:
    # A plain "def" (not "async def"): FastAPI runs it in a worker thread, so
    # the slow search and Claude call don't block other requests.
    started = time.monotonic()
    question = body.question
    sections = app.state.retriever.search(question)

    for attempt in (1, 2):
        remaining = REQUEST_BUDGET_SECONDS - (time.monotonic() - started)
        result = ask_claude(question, sections, strict=attempt == 2, timeout=min(LLM_TIMEOUT_SECONDS, remaining))

        if not result.answered:
            log.info("Refused (attempt %d): %r", attempt, question)
            return AskResponse(question=question, answered=False, answer=REFUSAL_TEXT, citations=[])

        citations, report = validate_citations([c.model_dump() for c in result.citations], app.state.sections)
        log.info("Attempt %d quote check: %s", attempt, "; ".join(report) or "no citations")
        if citations:
            return AskResponse(question=question, answered=True, answer=result.answer, citations=citations)

        remaining = REQUEST_BUDGET_SECONDS - (time.monotonic() - started)
        if remaining < MIN_SECONDS_FOR_RETRY:
            break

    # Claude said it could answer, but no quote could be verified: that is our
    # failure, not a gap in the policies, so it must not look like a refusal (D2).
    raise LLMError("Could not verify any citation for the answer")
