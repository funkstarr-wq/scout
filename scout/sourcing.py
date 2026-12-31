"""Archie, the Agent Library's background researcher.

Archie looks up recent facts for the Marketing team's agents: one round of web research for each
team (Google Ads, SEO, Email and so on), following scout/library/research.json and the prompt in
scout/prompts/source_finder.md. He works in a background thread, so the website carries on as normal.

What he finds is saved as a draft. Nothing reaches the website until the owner has read it on
/admin/research and pressed Publish: the facts come from web pages strangers wrote, and they go
into the instructions people download. Published facts show on each of the team's agents' pages,
and go in their downloads as FRESH-NOTES.md.

Researching costs money (see CENTS_PER_TEAM), so by default Archie only works when the owner
presses a button. SCOUT_RESEARCH_EVERY_DAYS=30 makes him do a round by himself every 30 days. He
always stops short of the month's budget, and never replaces a draft that's waiting to be read.
"""
import json
import logging
import threading
import time
from datetime import timedelta

from . import config, library, store

log = logging.getLogger("scout")
CENTS_PER_TEAM = 5       # a rough estimate with the demo's settings; /admin/spend shows the real figures
CHECK_EVERY_SECONDS = 3600


def topics() -> dict[str, dict]:
    """What to look up for each team, in the library's order. Only teams the library really has."""
    teams = json.loads((library.LIBRARY / "research.json").read_text(encoding="utf-8"))["teams"]
    return {c["id"]: {**teams[c["id"]], "name": c["name"]} for c in library.Catalogue().categories if c["id"] in teams}


def research(topic: dict) -> list[dict]:
    """One team's round of research (this costs money). Returns the facts, each with its source."""
    from .agents import research_subtask  # loaded here so showing the pages never needs the AI code

    question = f"What does someone working on {topic['title']} need to know now? Today is {store.today()}."
    found = research_subtask(question, topic, deadline=time.monotonic() + config.RUN_TIME_LIMIT_SECONDS,
                             prompt="source_finder")
    return [{key: fact[key] for key in ("claim", "source_url", "source_title")} for fact in found]


class Archie:
    """Researches the teams he's given, one at a time, in the background."""

    def __init__(self):
        self.lock = threading.Lock()
        self.thread: threading.Thread | None = None
        self.waiting: list[str] = []
        self.now: str | None = None
        self.problems: dict[str, str] = {}   # what went wrong with a team in the latest round

    def busy(self) -> bool:
        return self.thread is not None and self.thread.is_alive()

    def start(self, teams: list[str]) -> bool:
        with self.lock:
            if self.busy() or not teams:
                return False
            self.waiting, self.problems = list(teams), {}
            self.thread = threading.Thread(target=self._work, name="scout-archie", daemon=True)
            self.thread.start()
            return True

    def _work(self) -> None:
        while True:
            with self.lock:
                if not self.waiting:
                    self.now = None
                    return
                team = self.now = self.waiting.pop(0)
            try:
                if store.spend_this_month() + config.QUESTION_RESERVE_USD > config.MONTHLY_BUDGET_USD:
                    self.problems[team] = "Not researched: this month's budget is used up."
                    continue
                store.note_research_try(team)   # first, so a round that fails isn't paid for again an hour later
                facts = research(topics()[team])
                if facts:
                    store.save_draft_notes(team, facts)
                else:
                    self.problems[team] = "Archie found nothing solid enough to keep. Try again another day."
            except Exception as exc:
                log.exception("Researching %s failed", team)
                self.problems[team] = f"Not researched: something went wrong ({type(exc).__name__}). Try again later."


archie = Archie()


def due() -> list[str]:
    """The teams whose turn it is: none unless SCOUT_RESEARCH_EVERY_DAYS is set. A team with a draft
    waiting to be read is left alone, so nothing is spent on notes nobody is reading."""
    if not config.RESEARCH_EVERY_DAYS:
        return []
    cutoff = (store.utcnow() - timedelta(days=config.RESEARCH_EVERY_DAYS)).isoformat(timespec="seconds")
    notes = store.fresh_notes()
    return [team for team in topics()
            if not notes.get(team, {}).get("draft") and (notes.get(team, {}).get("tried_at") or "") <= cutoff]


def keep_watch(stop: threading.Event) -> None:
    """Runs for as long as the website does, checking every hour whether any team is due."""
    while not stop.wait(CHECK_EVERY_SECONDS):
        try:
            archie.start(due())
        except Exception:   # try again in an hour
            log.exception("Couldn't check which teams need fresh research")
