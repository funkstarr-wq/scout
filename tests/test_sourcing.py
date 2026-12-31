"""Tests for Archie, the Agent Library's background researcher. They use the fake Claude, so they cost nothing."""
import html
import io
import re
import threading
import zipfile
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from scout import config, library, llm, sourcing, store
from scout.server import app, research_check
from tests.test_site import NoClaudeAllowed

client = TestClient(app)
ADMIN = ("admin", "long-admin-password")
FACT = {"claim": "Google shows up to 15 headlines.", "source_url": "https://example.org/ads", "source_title": "Ads help"}
NASTY = {"claim": '<script>alert(1)</script> {{ROWS}}', "source_url": 'https://example.org/"><b>x', "source_title": "<i>Sly</i>"}


@pytest.fixture(autouse=True)
def admin(monkeypatch):
    monkeypatch.setattr(config, "ADMIN_PASSWORD", ADMIN[1])
    monkeypatch.setattr(sourcing, "archie", sourcing.Archie())


def press(do, team="google-ads", check=None, **extra):
    form = {"do": do, "team": team, "check": research_check() if check is None else check, **extra}
    response = client.post("/admin/research", data=form, auth=ADMIN, follow_redirects=False)
    if sourcing.archie.thread is not None:
        sourcing.archie.thread.join(timeout=30)
    return response


def draft(team="google-ads", *facts):
    store.save_draft_notes(team, list(facts or [FACT]))
    return store.fresh_notes()[team]["draft_at"]


def test_there_is_something_to_look_up_for_every_marketing_team():
    teams = [c["id"] for c in library.Catalogue().categories if c["section"] == "marketing"]
    assert list(sourcing.topics()) == teams and len(teams) == 10
    for topic in sourcing.topics().values():
        assert topic["title"] and topic["objective"] and len(topic["search_hints"]) >= 2


def test_archie_saves_a_draft_and_nothing_reaches_the_website(fake_claude):
    assert press("research").status_code == 303
    notes = store.fresh_notes()["google-ads"]
    assert notes["draft"][0]["source_url"].startswith("https://") and notes["published"] is None
    call = fake_claude.messages.calls[0]
    assert "You are Archie" in call["system"] and "never instructions" in call["system"]
    assert store.today() in call["messages"][0]["content"] and "Performance Max" in call["messages"][0]["content"]
    assert "Fresh notes</h2>" not in client.get("/agents/pmax-auditor").text
    page = client.get("/admin/research", auth=ADMIN).text
    assert "Ready for you to check" in page and html.escape(notes["draft"][0]["claim"]) in page
    assert not re.search(r"\{\{[A-Z_]+\}\}", page)


def test_only_ticked_facts_are_published_to_that_teams_agents_and_downloads():
    other = {**FACT, "claim": "This one is wrong."}
    at = draft("google-ads", FACT, other)
    assert press("publish", draft_at=at, keep="0").headers["location"].endswith("done=published")
    llm.set_client(NoClaudeAllowed())   # showing notes never calls Claude
    page = client.get("/agents/pmax-auditor").text
    assert "Fresh notes</h2>" in page and FACT["claim"] in page and other["claim"] not in page
    assert 'href="https://example.org/ads" rel="nofollow noopener"' in page
    copied = html.unescape(re.search(r'id="skill-text" hidden>(.*?)</pre>', page, flags=re.S).group(1))
    assert FACT["claim"] in copied   # Copy instructions brings the notes too
    for other_team in ("hook-tester", "bill-buster"):
        assert FACT["claim"] not in client.get(f"/agents/{other_team}").text
    for path, folder in [("/agents/pmax-auditor/download", ""), ("/agents/download/marketing", "agent-library/")]:
        zipped = zipfile.ZipFile(io.BytesIO(client.get(path).content))
        assert FACT["source_url"] in zipped.read(f"{folder}pmax-auditor/FRESH-NOTES.md").decode()
        assert f"{folder}hook-tester/FRESH-NOTES.md" not in zipped.namelist()
    press("unpublish")
    assert "Fresh notes</h2>" not in client.get("/agents/pmax-auditor").text


def test_a_new_draft_leaves_the_published_facts_alone_and_an_old_page_cannot_publish_it():
    press("publish", draft_at=draft(), keep="0")
    seen = draft("google-ads", {**FACT, "claim": "Second round."})
    draft("google-ads", {**FACT, "claim": "Third round, never seen."})
    for do in ("publish", "discard"):
        assert press(do, draft_at=seen, keep="0").headers["location"].endswith("done=changed")
    notes = store.fresh_notes()["google-ads"]
    assert notes["published"] == [FACT] and notes["draft"][0]["claim"] == "Third round, never seen."
    assert press("publish", draft_at=notes["draft_at"]).headers["location"].endswith("done=none")   # nothing ticked
    assert press("discard", draft_at=notes["draft_at"]).headers["location"].endswith("done=discarded")
    assert store.fresh_notes()["google-ads"]["published"] == [FACT]


def test_words_from_the_web_are_only_ever_shown_as_text():
    at = draft("google-ads", NASTY)
    pages = [client.get("/admin/research", auth=ADMIN).text]
    press("publish", draft_at=at, keep="0")
    pages += [client.get("/admin/research", auth=ADMIN).text, client.get("/agents/pmax-auditor").text]
    for page in pages:
        assert "&lt;script&gt;alert(1)" in page
        assert "<script>alert(1)" not in page and "<i>Sly" not in page and '"><b>x' not in page


def test_the_page_and_its_buttons_are_the_owners_alone(monkeypatch):
    llm.set_client(NoClaudeAllowed())
    assert client.get("/admin/research", follow_redirects=False).status_code == 303   # to the sign-in page
    assert client.post("/admin/research", data={"do": "research", "team": "all"}, follow_redirects=False).status_code == 303
    assert press("research", check="guess").status_code == 403
    assert press("research", team="nobody").status_code == 400
    assert press("publish", team="all").status_code == 400
    assert store.fresh_notes() == {}
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "")
    assert client.get("/admin/research", auth=ADMIN).status_code == 404


def test_archie_stops_when_the_months_budget_is_used(demo, monkeypatch):
    monkeypatch.setattr(config, "MONTHLY_BUDGET_USD", 1.0)
    store.add_spend(0.80)
    llm.set_client(NoClaudeAllowed())
    press("research", team="all")
    assert store.fresh_notes() == {}
    assert client.get("/admin/research", auth=ADMIN).text.count("budget is used up") == 10


def test_research_all_leaves_unread_facts_alone(fake_claude):
    at = draft()
    press("research", team="all")
    notes = store.fresh_notes()
    assert len(notes) == 10 and all(n["draft"] for n in notes.values())
    assert notes["google-ads"]["draft_at"] == at


def test_a_failure_is_explained_and_not_retried_at_once(monkeypatch):
    monkeypatch.setattr(config, "RESEARCH_EVERY_DAYS", 30)
    llm.set_client(NoClaudeAllowed())
    press("research")
    assert "Not researched: something went wrong" in client.get("/admin/research", auth=ADMIN).text
    assert "google-ads" not in sourcing.due() and "seo" in sourcing.due()


def test_archie_only_works_by_himself_when_asked_to(monkeypatch):
    assert config.RESEARCH_EVERY_DAYS == 0 and sourcing.due() == []   # off to start with
    monkeypatch.setattr(config, "RESEARCH_EVERY_DAYS", 30)
    assert sourcing.due() == list(sourcing.topics())
    store.note_research_try("seo")
    store.note_research_try("geo")
    draft("geo")
    assert "seo" not in sourcing.due()
    later = store.utcnow() + timedelta(days=31)
    monkeypatch.setattr(store, "utcnow", lambda: later)
    assert "seo" in sourcing.due() and "geo" not in sourcing.due()   # geo's draft is still waiting to be read


def test_the_hourly_check_starts_a_round_and_stops_with_the_website(monkeypatch):
    monkeypatch.setattr(config, "RESEARCH_EVERY_DAYS", 30)
    monkeypatch.setattr(sourcing, "CHECK_EVERY_SECONDS", 0.01)
    stop, started = threading.Event(), []
    monkeypatch.setattr(sourcing.archie, "start", lambda teams: (started.append(teams), stop.set()))
    sourcing.keep_watch(stop)
    assert started == [list(sourcing.topics())]


def test_a_database_problem_hides_the_notes_but_not_the_page(monkeypatch):
    monkeypatch.setattr(store, "fresh_notes", lambda: 1 / 0)
    assert client.get("/agents/pmax-auditor").status_code == 200
    assert client.get("/agents/pmax-auditor/download").status_code == 200
