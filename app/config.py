"""All settings in one place. Values can be overridden in .env or the environment."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
POLICIES_DIR = ROOT / "data" / "policies"

# Reads .env into environment variables. Variables that are already set win.
load_dotenv(ROOT / ".env")

# The API key is deliberately not stored here: the anthropic SDK reads
# ANTHROPIC_API_KEY from the environment by itself.
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
PORT = int(os.getenv("PORT", "8000"))

# Retrieval
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
TOP_K = 8  # sections sent to Claude
RRF_K = 60  # reciprocal rank fusion constant

# Generation
LLM_EFFORT = os.getenv("LLM_EFFORT", "medium")  # how hard Claude thinks: low | medium | high
LLM_MAX_TOKENS = 16000  # room for thinking plus the JSON answer

# Time limits. The contract allows 60 s per request; we stop at 55 s to leave a margin.
# One /ask can make two Claude calls (the second only if no quote checks out),
# so each call gets at most 40 s, and never more than the time left.
REQUEST_BUDGET_SECONDS = 55
LLM_TIMEOUT_SECONDS = 40
