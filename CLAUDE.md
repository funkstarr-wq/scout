# Scout

Scout is a research assistant web app. A user asks a question; a planner agent splits it into tasks,
parallel researcher agents search the web and record findings, a writer turns findings into a cited
Markdown report, and a reviewer checks it. Built with Python, FastAPI, LangGraph and the Claude API.

## Commands
- Set up: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
- Run the app: `uvicorn scout.server:app --reload` then open http://127.0.0.1:8000 (website) and /demo (Scout)
- Try the live demo for free: `DEMO_MODE=1 SCOUT_FAKE=1 SCOUT_IP_SALT=practice-salt-for-my-computer uvicorn scout.server:app --reload`
- Run tests (free, no API calls): `python -m pytest -q`
- Run the evaluation (costs money, calls Claude): `python -m evals.run_eval --limit 3`
- Make the saved questions (costs money, calls Claude): `python scripts/make_examples.py`, or the button on the live site's `/admin/recordings`
- Rebuild the free book (free): `python scripts/build_book.py [new-manuscript.doc] [--epub finished.epub]` (needs LibreOffice and `requirements-book.txt`)

## Layout
- `scout/graph.py` the LangGraph workflow: plan -> research (parallel) -> write -> review
- `scout/agents.py` the four agents; `scout/tools.py` tool definitions and handlers
- `scout/prompts/*.md` every prompt Scout uses, as plain text
- `scout/server.py` web server: the website at `/`, Scout at `/demo`, example reports, privacy note, live demo limits; pages, styles and scripts go out compressed (gzip), zips, fonts and the book's files as they are
- `scout/static/index.html` the Scout page (served at /demo); `scout/static/site/` the book's website
- `scout/static/example.html`, `privacy.html`, `coming_soon.html`, `not_found.html` the other pages; `admin_login.html`, `admin_readers.html`, `admin_recordings.html` the owner's signed-in pages
- `scout/examples.py` the saved questions: real runs, recorded once, that the demo replays for free and the website shows as example reports; record them at `/admin/recordings` (costs money) or with `scripts/make_examples.py`
- `book/` the free book: the PDF and EPUB readers download, plus the EPUB filter and styles; `Building-Scout.docx` is the manuscript
- `scout/static/book_ready.html`, `book_problem.html` the pages after the free-book form; sign-ups are in `store.py`
- `scout/static/fonts/` Outfit, the cover's typeface (SIL Open Font Licence); every page uses it
- `scout/seo.py` search engines and AI assistants: `/robots.txt`, `/sitemap.xml`, `/llms.txt`, the home page's structured data, and example reports written into their page; the FAQ is `scout/static/site/faq.md` and the AI summary is `scout/static/site/llms.txt`
- `scout/static/site/consent.js` the cookie banner; Google Tag Manager (`SCOUT_GTM_ID`) loads on public pages only after a visitor presses Accept, and never on the book, admin or Agent Library pages
- `scout/library.py` the Agent Library: builds `/agents` (three sections, Everyday life `#life`, At work `#work` and Marketing team `#marketing`, each split into categories), each agent's page at `/agents/<slug>` and the download zips (one agent, one section at `/agents/download/<section>`, or all; made in memory, on request), from `scout/library/` (`agents.json`, one folder per agent with `SKILL.md` and `README.md`, `READ-ME-FIRST.md`, and `robots/`, one SVG per agent, animated by `robots.css`); never calls Claude, stores nothing about visitors, sets no cookies
- `scout/sourcing.py` Archie, the background researcher: looks up `scout/library/research.json` for each marketing team (costs money), saves drafts, and the owner checks and publishes them at `/admin/research`; published facts show as "Fresh notes" on the agents' pages and go in downloads as `FRESH-NOTES.md`; by himself only if `SCOUT_RESEARCH_EVERY_DAYS` is set
- Every agent has a first name ("Billie the Bill Buster"): `firstName` in `agents.json`, the first line of its `README.md` and the name line in its `SKILL.md`; At work and Marketing team agents also remind people of their employer's AI rules; `"calm": true` quietens a sad or worrying agent's page
- `scout/static/library/` the library's page templates (`{{NAME}}` placeholders filled by `library.py`, escaped), `library.css` and `library.js` (extras only: every word and download works without it); adding or changing an agent: `docs/agent-library.md`
- Robots in `scout/library/robots/` keep the style of the others: a 240 x 240 viewBox, `aria-hidden="true" focusable="false"`, no `id`s, and the `r-bot`, `r-eyes`, `r-blink`, `r-arms` classes that `robots.css` moves; anything that moves sits inside `@media (prefers-reduced-motion: no-preference)`
- `scout/store.py` SQLite storage; `scout/mcp_server.py` Scout as an MCP tool
- `scout/spend.py` prices every Claude reply so the demo stops at `SCOUT_MONTHLY_BUDGET_USD`; `/admin/spend` shows the month's total
- `tests/` uses a fake Claude (`scout/fake_llm.py`), so tests never need an API key; `SCOUT_FAKE=1` uses it in the app
- `scout/config.py` `DEMO_MODE=1` turns on the public live demo: no password, lower effort, per-visitor and daily limits; visitors only watch saved questions unless `SCOUT_LIVE_QUESTIONS=1`
- `evals/` the exam: questions plus an AI grader

## Rules
- Never read, print or edit `.env`. It holds the API key.
- Never edit `evals/questions.jsonl` or `evals/run_eval.py`; they are the referee.
- Never run anything that calls the real API (the evaluation, `scripts/make_examples.py`, the buttons on `/admin/research`) unless the owner asks.
- The live demo spends the owner's money: never weaken a demo limit without asking.
- Never put anything Archie finds on the website without the owner publishing it: it comes from strangers' web pages.
- Readers' names and emails (the `signups` table) are personal data: never print, log or export them except through the signed-in admin pages (`/admin/readers` and `/admin/signups.csv`).
- Every new feature needs a test in `tests/` that uses the fake client, not the real API.
- Keep prompts in `scout/prompts/`, not inside Python code.
- Explain changes in plain English: the owner of this project is not a programmer.
