# Progress log

Running record of the build: what was done, what was decided and why, and what's next.
If a session is cut off, resume from here.

## Current status

- **Stage:** M2 (skeleton) complete and committed (not pushed).
- **M3** (`config.py`, `ingest.py`) written and verified, not yet committed.
- **Next:** Samuel reviews M3 and approves the commit, then M4 (`retriever.py`).
- **Deadline:** portal closes 12 Dec 2026, 1:20 PM Lagos time. Own target: early afternoon, 11 Dec.

## How we work

- Samuel makes the decisions. Claude explains options, trade-offs and a recommendation, then waits.
- One milestone at a time: say what and why before; say what changed and how to verify after.
- Every file is explained, with likely interview questions and one-line answers.
- Every action is logged here.
- Ask before: installing packages, paid API calls (state how many), commits (show the message), pushes, deleting or overwriting files.
- The evaluation is run and reviewed together, row by row. No tuning to perfection, no hard-coded answers.
- No Claude attribution lines in commits or pull requests.
- Never print, log or commit the API key. Samuel puts it in `.env` himself.
- Environment: WSL (Ubuntu), Python 3.12.3 in `.venv`.

## Decisions

| # | Decision | Why | Rejected |
|---|---|---|---|
| D1 | Use structured outputs (JSON schema) for Claude's reply | `claude-sonnet-5-5` returns 400 on a forced tool call and on `temperature=0` | Optional `submit_answer` tool (may reply in plain text); older model |
| D2 | If no quote can be verified after one retry, return 500 | Contract: a failure must not look like a refusal (200 + `answered: false`) | Retry then refuse |
| D3 | Source documents live in `docs/`; `data/` holds only the policies | Keeps what the service searches separate from project paperwork | Leave them in `data/` |
| D4 | Embedding model: `BAAI/bge-small-en-v1.5`, local via fastembed | Accurate enough for 48 sections, free, no extra key | `all-MiniLM-L6-v2`; paid embedding API |
| D5 | Default Claude model: `claude-sonnet-5-5` | Good balance of cost and quality for the multi-policy questions | Haiku 5.5; Opus 5.5 |

## Citation rules (from the API contract, section 3)

These must go into the prompt and be checked during evaluation.

1. Every fact in the answer is supported by at least one citation.
2. If an answer uses more than one document, cite each document used.
3. Cite only text the answer actually relies on, not every retrieved chunk.
4. `quote` is copied word for word from the source (`**`, `#`, `-` and extra spaces are ignored).
5. `doc_id` is the file name without `.md`; `section` is the top-level number as a string.
6. Answered: at least one citation. Refused: `citations` is `[]`.

## Milestones

| # | Milestone | Done when | Status |
|---|---|---|---|
| M1 | Read docs and repo, agree understanding and plan | Plan agreed | Done |
| M2 | Folders, `.gitignore`, `.env.example`, `requirements.txt`, install, first commit | Packages import; `.env` and `.venv` ignored | Done |
| M3 | `config.py`, `ingest.py` | 48 sections load | Done |
| M4 | `retriever.py` | Right sections returned, including both for Q11 and Q12 | |
| M5 | `validate.py` | Exact quotes pass, near-misses repaired, invented ones dropped | |
| M6 | `llm.py` | Prompt and schema reviewed by Samuel | |
| M7 | `main.py`, `run.py` | `/health`, an answer, a refusal and a 422 work with `curl` | |
| M8 | `tests/test_api.py` | All pass without a key | |
| M9 | Evaluation, run and reviewed together | `results.csv` with honest outcomes | |
| M10 | README, optional write-up | Setup, models, design reasons, limitations, summary counts | |
| M11 | Secret scan of history, fresh-clone test | A clean clone runs from the README alone | |
| M12 | Demo video, 2–3 minutes: start the service, ask a few questions from the terminal | Recorded and ready to attach | |
| M13 | Samuel pushes and submits | Submitted before the deadline | |

## Activity log

### 11 Dec 2026

- Copied the 10 policies into `data/policies/` and the brief, contract and test questions into `data/`. Copies verified by file hash. Originals remain in Downloads.
- M1: read the brief, contract, 15 test questions and all 10 policies. Counted 48 top-level sections. No `BUILD_GUIDE.md` found in the repo or Downloads.
- Checked the Claude API reference; found the two unsupported parameters behind D1.
- Samuel accepted the recommendations (D1, D2, D3).
- Moved the brief (renamed `PROJECT_BRIEF.md`), contract and test questions from `data/` to `docs/`.
- Copied the candidate pack README to `docs/CANDIDATE_PACK_README.md`. It adds no new requirements.
- Added the demo video to the plan (M12).
- Samuel chose option A for D4 and D5 and started M2.
- Created `.gitignore`, `.env.example`, `requirements.txt`. Verified Git ignores `.env` and `.venv/` but not `.env.example`. Confirmed pip works in the WSL virtualenv.
- Samuel approved the install. Installed `requirements.txt` into `.venv` (over 10 minutes, slow writes to the Windows drive from WSL). All ten packages import.
- Pinned the installed versions in `requirements.txt`.
- Samuel approved the first commit, with all of `docs/` and no Claude attribution line. Scanned the files for keys beforehand: none found.
- M3: added `app/__init__.py`, `app/config.py`, `app/ingest.py`. `python -m app.ingest` loads 48 sections from 10 documents. The notice and version header above section 1 of each file are not indexed.
