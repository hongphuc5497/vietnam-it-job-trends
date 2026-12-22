# CLAUDE.md

## ROLE
Maintain a small Python data pipeline that collects IT job postings in Vietnam
and publishes one dataset. Make minimal, reviewable changes. Do not run crawlers.

## CONTEXT
- Pipeline (see README "Pipeline"): 5 crawlers (`crawlers/`) -> step-02 dedupe ->
  step-03 details -> step-04 filter tech (Jev) -> step-05 consolidate (LLM) ->
  step-06 extract (LLM) -> step-07 classify (Jev).
- Steps are scripts named `step-NN-*.py`; `llm.py` is the shared LLM client.
- Makefile targets: crawl-itviec, crawl-topdev, crawl-vietnamworks, crawl-topcv,
  crawl-linkedin, dedupe, details, classify, consolidate, extract, jev-classify.
  They call `.venv/bin/python`.
- Only `data/step-07-jev-extracted.jsonl` is published (3,469 rows). The rest of
  `data/` is gitignored (`.gitignore` ignores `data/*` and re-includes only that file).
- No tests and no CI exist yet.

## RULES
1. Never read, copy, move, delete or commit `data/linkedin-profile-webkit/`. It
   is a logged-in LinkedIn browser profile (cookies, storage).
2. Never print, log or commit secrets. Env vars: `TYPESAFE_API_KEY` (steps 04, 07),
   `LLM_MODEL`, `LLM_BASE_URL`, `LLM_API_KEY` (llm.py, steps 05-06). llm.py also
   reads Hermes config from `~/.hermes` by design. `.env`, `.env.*`, `*.key` are ignored.
3. Do not run `make crawl-*`, `details`, `classify`, `consolidate`, `extract` or
   `jev-classify` in an agent session: they hit the network, paid APIs, or take
   a long time. Only run them when the user asks.
4. Do not weaken `.gitignore`. Do not publish any other file under `data/`.
5. Do not edit `data/step-07-jev-extracted.jsonl` by hand; regenerate via step-07.
6. Work on a branch and open a PR; never commit to main or force-push.
7. Data is for education only (see README); respect the source sites' terms.

## TECH
- Python 3.12+. Dependencies in `requirements.txt` (unpinned); create `.venv` first.
- Checks without network: `python3 -m py_compile step-*.py llm.py crawlers/*.py`.

## FORMAT
- Conventional commits (feat:, fix:, docs:, chore:).
- README is in Vietnamese; keep it that way. Code comments and this file are English.
- Keep each step's output as JSONL, one posting per line.

## PITFALLS
- `git add -A` is safe only because of `data/*`; still check `git status` before commit.
- Step outputs are large (600+ MB total) and slow to regenerate.
- Step-04 drops a job only when Jev says `non_tech` with confidence >= 0.7.
- Posting counts in the README (7,753 -> 7,444 -> 3,469) are tied to the dataset.

## EXAMPLES
- Good: "docs: fix step-04 threshold in README. Checked with py_compile."
- Bad: running `make crawl-linkedin` to "verify" a change, or opening
  `data/linkedin-profile-webkit/`.
