# Progress log

Running record of the build: what was done, what was decided and why, and what's next.
If a session is cut off, resume from here.

## Current status

- **Stage:** M1 to M9 done and committed (not pushed). Evaluation: 12 correct, 3 correct_refusal (one run).
- **Next:** M11: secret scan of files and Git history, fresh-clone test following the README. Optional `WRITEUP.md` after, if time allows.
- **Run locally:** `source ~/.venvs/policy-qa/bin/activate`, then `python3 run.py`. Tests: `python3 -m pytest -v`.
- **Deadline:** portal closes 12 Dec 2026, 1:20 PM Lagos time. Own target: early afternoon, 11 Dec.

## How we work

- Samuel makes the decisions. Claude explains options, trade-offs and a recommendation, then waits.
- One milestone at a time: say what and why before; say what changed and how to verify after.
- Every file is explained, with likely interview questions and one-line answers.
- Every action is logged here.
- Ask before: installing packages, paid API calls (state how many), commits (show the message), pushes, deleting or overwriting files.
- Build first, evaluate after. Milestone checks only confirm the code works; nothing is tuned on the 15 test questions before M9.
- The evaluation is run and reviewed together, row by row. No tuning to perfection, no hard-coded answers.
- No Claude attribution lines in commits or pull requests.
- Commands and README use `python3`, not `python`.
- Never print, log or commit the API key. Samuel puts it in `.env` himself.
- Environment: WSL (Ubuntu), Python 3.12.3. Development venv: `~/.venvs/policy-qa` (activate with `source ~/.venvs/policy-qa/bin/activate`). The old `.venv` in the repo folder is unused.

## Decisions

| # | Decision | Why | Rejected |
|---|---|---|---|
| D1 | Use structured outputs (JSON schema) for Claude's reply | `claude-sonnet-5-5` returns 400 on a forced tool call and on `temperature=0` | Optional `submit_answer` tool (may reply in plain text); older model |
| D2 | If no quote can be verified after one retry, return 500 | Contract: a failure must not look like a refusal (200 + `answered: false`) | Retry then refuse |
| D3 | Source documents live in `docs/`; `data/` holds only the policies | Keeps what the service searches separate from project paperwork | Leave them in `data/` |
| D4 | Embedding model: `BAAI/bge-small-en-v1.5`, local via fastembed | Accurate enough for 48 sections, free, no extra key | `all-MiniLM-L6-v2`; paid embedding API |
| D6 | Keep top-k at 8 | Build first, evaluate after: no tuning on the test questions before M9, so the report stays honest | Raise to 10 or 12 |
| D7 | Quote check order: exact in cited section → exact elsewhere in same document (fix section number) → repair only if similarity above 0.85 → drop | At 0.6 a quote was "repaired" into a sentence proving a different fact | Threshold only; section fix only |
| D8 | Effort `medium` (env `LLM_EFFORT`) | Enough reasoning for two-policy questions, faster and cheaper than high | low; high |
| D9 | No refusal fallback; a safety decline returns 500 | HR text is unlikely to trigger one; avoids beta API code | Server-side fallback |
| D10 | Keep the partial-answer rule in the prompt | Answer the covered part and say what isn't covered, instead of all-or-nothing | Remove it |
| D11 | Development venv at `~/.venvs/policy-qa` (Linux disk) | Imports from `/mnt/c` made startup take minutes | Move the whole project; change nothing |
| D12 | Outcome rules: correct = all key facts, nothing false, every required section cited; partially_correct = true but missing a fact, part or required citation, or citing unsupportive text; incorrect = anything false or a wrong calculation | Fixed before seeing results, so judging isn't shaped by hindsight | Define after the run |
| D13 | Run once and save raw responses; Samuel's final outcome and note per row go in `eval/judgements.json`; `build` regenerates `results.csv` with no API calls | Keeps what the system said separate from human judgement; reproducible | Edit the CSV by hand |
| D5 | Default Claude model: `claude-sonnet-5-5` | Good balance of cost and quality for the multi-policy questions | Haiku 5.5; Opus 5.5 |
| D14 | Keep `claude-sonnet-5-5` after the evaluation; keep all 15 outcomes as judged (may revisit) | A smaller model can't set `temperature` either, so it wouldn't remove variability; switching would need a new paid run and would no longer match the system we tested | Switch to Haiku 5.5 and re-run |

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
| M4 | `retriever.py` | Right sections returned, including both for Q11 and Q12 | Done |
| M5 | `validate.py` | Exact quotes pass, near-misses repaired, invented ones dropped | Done |
| M6 | `llm.py` | Prompt and schema reviewed by Samuel | Done |
| M7 | `main.py`, `run.py` | `/health`, an answer, a refusal and a 422 work with `curl` | Done |
| M8 | `tests/test_api.py` | All pass without a key | Done |
| M9 | Evaluation, run and reviewed together | `results.csv` with honest outcomes | Done |
| M10 | README, optional write-up | Setup, models, design reasons, limitations, summary counts | Done (README; write-up optional) |
| M11 | Secret scan of history, fresh-clone test | A clean clone runs from the README alone | Done |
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
- Committed M3 (`Add settings and section-level policy loader`), no attribution line.
- Noticed `docs/API_CONTRACT.md` shows as modified: formatting only (trailing spaces, table alignment), probably the editor's auto-format. Not reverted; asked Samuel.
- M4: added `app/retriever.py` (BM25 + bge-small embeddings, RRF k=60, top 8). First run downloaded the embedding model.
- Retrieval check on all 15 questions: the expected section is ranked 1st for every answerable question except Q7 (06#2 ranked 2nd). Q12: 07#4 1st, 01#6 2nd. Q11: 04#4 1st, but 05#3 (approvals) only 8th, the last slot that reaches Claude. Q13 to Q15 return unrelated sections, as expected; refusing is Claude's job.
- Samuel chose D6 = keep top-k at 8, and set the rule: no tuning on test results before M9. Restored `docs/API_CONTRACT.md` to the original. Committed M4.
- M5: added `app/validate.py` (normalise like the grader, exact check, difflib repair above 0.6, otherwise drop). Checked with 6 made-up quotes.
- Found a flaw: a real quote cited under the wrong section was "repaired" (similarity 0.71) into a different fact from that section (hotel limit became per diem). A repair can change what the citation proves. Raised as D7.
- Samuel chose D7 = option C. Re-ran the 6 examples: the wrong-section quote now becomes 04#4 with its original text; the other five unchanged.
- Committed M5 (`Add quote validation with section correction and strict repair`).
- M6: added `app/llm.py` (system prompt with the contract's citation rules, JSON schema via structured outputs, error mapping to `LLMError`). Updated `config.py`: effort setting, 55 s request budget, 40 s per Claude call, SDK retries off (so retries can't exceed 60 s).
- Checked offline that the installed SDK accepts `output_config` and has the error classes used.
- Prompt preview with a made-up question ("Can I claim a taxi fare from a client visit?"): retrieval did not return 04#6, the section that mentions taxis. Logged as a known retrieval weakness for the README; not tuned (D6).
- Startup was very slow (about 5 minutes) even though the model was already cached. Likely an online check to Hugging Face at load time. Must be fixed or explained before M7, because the grader starts the service.
- Samuel approved the prompt, D8 = medium, D9 = no fallback, D10 = keep partial answers. Committed M6.
- Startup investigation: online Hugging Face check costs about 3 s; the real cost is importing libraries from `/mnt/c` (23 s warm, about 4 to 5 min cold after WSL restarts). Specific to running from the Windows drive; a normal Linux clone is fast. Earlier guess (online check) was wrong.
- M7: added `app/main.py` (loads everything at startup; `/health`; `/ask` with search → Claude → quote check → one strict retry → 500 if still unverified; 422 and 500 handlers returning `{"error": ...}`) and `run.py`.
- Live checks (no key, no paid calls): `/health` 200; empty, blank, missing, 1001 characters, not JSON and a number all give 422; a valid question gives 500. Startup took about 4 min 20 s.
- Bug found: with no key the SDK raises `TypeError` at request time, so the 500 said "Internal server error". Fixed: `get_client` checks `ANTHROPIC_API_KEY` first and gives a clear message. Server stopped.
- Samuel chose D11 = A and created `.env` (checked filled in and ignored by Git, without printing it). Created `~/.venvs/policy-qa` and installed requirements.
- Startup with the new venv: about 27 s (was about 4 min 20 s).
- 2 approved paid calls, made-up questions: "How many paid study days do I get each year?" answered correctly with 2 exact quotes from 07#3 (5.4 s). "How many days of bereavement leave do I get?" refused correctly (1.5 s).
- Samuel approved; committed M7 (`Add FastAPI service with /health and /ask endpoints`).
- M8: added `tests/test_api.py`, 19 tests (health, answered and refused shapes, exact echo, section correction, strict retry, 500 for unverifiable answers, 6 kinds of 422, non-JSON body, 1000-character limit, provider failure, missing key, unexpected crash). Claude and search are faked; a guard fails any test that tries a real call. First run: 18/19, the failure was the test client re-raising crashes (test fix only). Second run: 19/19 in 12 s with the key removed from the environment.
- `.vscode/` appeared (editor settings); left uncommitted, asked Samuel.
- Samuel: use `python3` in commands. Added `.vscode/` to `.gitignore`. Committed M8.
- M9: Samuel approved the expected answers, D12 = A, D13 = A. Wrote `eval/run_eval.py` (`run` = one pass over the 15 questions saved to `eval/responses.json`; `build` = results.csv from saved responses + judgements, no API calls). Checked the outcome suggestions offline with 6 made-up responses: all as intended.
- Samuel approved the run. Ran `eval/run_eval.py run` once at 11:06: 15 requests, all HTTP 200, 1.2 to 9.3 s each. Every quote was exact on the first attempt: no repairs, no section corrections, no retries (from the server log). Q13 to Q15 refused.
- Suggested outcomes: 12 correct, 3 correct_refusal. Points for Samuel's review: Q1, Q2 and Q5 add facts not asked for (true and cited); Q10 adds a caveat about active tenders and cites 09#3; Q11 adds a long caveat about per-night vs total amounts. No false statements found by Claude's reading.
- Samuel asked about switching to a smaller model to get rid of variability. Checked the API reference: Haiku 5.5 also rejects a non-default `temperature` (400), and API version 2026-10-21 removes sampling settings on all models, so a smaller model would not make answers repeatable. Recommendation: keep Sonnet 5.5 (D5); mention Haiku as a cheaper option in the README. Awaiting Samuel's decision.
- Samuel: "go with your view for all, and add the other view too". Wrote `eval/judgements.json`: Claude's outcome and note per row, plus `script_suggested` and, for Q1, Q10 and Q11, an `alternative` outcome (partially_correct) with its reason. `build` uses only `outcome` and `note`. Ran `build`: correct=12, correct_refusal=3. Awaiting Samuel's review of the rows he wants to change.
- Samuel: keep Sonnet (D14) and keep all outcomes for now. Committed M9.
- Opened the running service's `/docs` page for Samuel.
- M10: drafted `README.md` (replaced the one-line placeholder): setup, try-it commands, settings, tests, models, design choices (splitting, retrieval, generation, citation check, refusal, time budget), evaluation method, limitations, layout, results last. Awaiting Samuel's review. The setup steps get tested from a fresh clone in M11.
- Samuel edited the intro sentence himself. Chose: A = add a one-line evaluation summary near the top (done); B = keep the first-person voice; C = write the optional `WRITEUP.md` only if time allows after M11. Committed M10.
- Samuel fixed the README intro grammar ("policies don't") and a trailing space himself.
- M11 secret scan (files + all 10 commits): no key-like patterns; `.env` never committed and ignored; the real key (searched by exact value, count only) found 0 times in files, history and commit messages; no untracked files outside `.gitignore`. Scanner checked with a planted fake key: caught and masked. To repeat right before the push.
- Stopped the service started for the evaluation.
- M11 fresh-clone test in `~/m11-clone` (cloned from the local repo; GitHub not pushed yet), following the README: venv on Python 3.12.3, `pip install` OK (~1 min 15 s), tests 19/19 without a key, startup 24 s including the model download, `/health` 200, one paid `/ask` 200 in 4.2 s (20 working days, 4 exact quotes from 01#3), empty question 422, no errors in the server log. Not tested: the Windows PowerShell activation line, and cloning from GitHub (after Samuel pushes).
- Samuel approved; committed M11 log and README fix. Deleted `~/m11-clone` (it held a copy of `.env`).
- M12 demo setup: checked the demo commands (start, `ask` helper with `python3 -m json.tool`, health, empty question → 422) using free requests only; startup 24 s. Gave Samuel a two-terminal script: Q3 (simple answer), Q12 (two policies), Q13 (refusal), empty question (422). Samuel records.
- Samuel changed the plan: Claude records a silent video, Samuel records the voice-over, Claude syncs them. Option A approved: installed asciinema 2.4.0 (pip, in `~/.venvs/demo-tools`) and agg 1.9.0 (`cargo install` from GitHub; crates.io failed). Nothing added to the project.
- Recording = real service in tmux (server pane on top, client below), commands typed by a script, recorded with asciinema, rendered with agg + ffmpeg to 1920x1080 MP4. Two free trials first: the first found tmux dropping `;` from typed text (fixed by escaping it). Take 1 (3 paid calls) was good: Q3, Q12 (two policies, 4 exact quotes) and Q13 (refusal) all as expected, empty question 422. Length 2:10.
- Saved `demo_silent.mp4`, the recording (`demo.cast`), timings and `CUE_SHEET.md` (segment times and suggested lines) in `C:\Users\samue\Videos\policy-qa-demo\` (outside the repo). Waiting for Samuel's voice recording.
- 12 Dec, 15:40 Lagos: noticed the portal deadline (13:20) had passed; told Samuel. Final secret scan (11 commits) clean. Samuel asked Claude to commit the log and push: pushed `0b0cca4` to GitHub (`main` matches).
- Voice-over (`qa-assistant-demo-voiceover..m4a`, 2:16): very quiet (−40 LUFS, peak −19 dB) but low noise. Cleaned (80 Hz high-pass, light noise reduction) and normalised to −16 LUFS. Installed faster-whisper 1.2.1 in `~/.venvs/demo-tools` (Samuel approved) to get word timings; worked around a PyAV version clash by decoding with ffmpeg. `base.en` transcript confidence 0.72 → 0.69 after cleaning, so the low score is mostly the small model with the accent, not volume; it is not a reliable clarity judge.
- Synced video: each voice part starts with its video part, shifted ≤1.7 s so key phrases land on their results; idle pauses stretched/shrunk (−3.1 to +4.4 s) instead of changing speech or command speed. Checked with frames at key spoken moments: all results on screen as described. Final `policy-qa-demo.mp4` (2:19, 1080p, AAC stereo) in `C:\Users\samue\Videos\policy-qa-demo\`. Two narration spots flagged for Samuel to listen to (the NGN amount in Q12 and the closing counts).
