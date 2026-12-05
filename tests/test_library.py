"""Tests for the Agent Library: the pages at /agents, the agents themselves, and their robots.
None of these pages may ever call Claude, so the tests that load pages use a Claude that fails."""
import html
import json
import re
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from scout import library, llm
from scout.server import app
from tests.test_site import NoClaudeAllowed

ROOT = Path(__file__).resolve().parent.parent
LIBRARY = ROOT / "scout" / "library"
CATALOGUE = json.loads((LIBRARY / "agents.json").read_text(encoding="utf-8"))
AGENTS = CATALOGUE["agents"]
SLUGS = [a["slug"] for a in AGENTS]
client = TestClient(app)


@pytest.fixture(autouse=True)
def no_claude():
    """Every test here fails if anything tries to call Claude."""
    llm.set_client(NoClaudeAllowed())
    yield


def headings(page: str) -> list[tuple[int, str]]:
    return [(int(level), re.sub(r"<[^>]+>", "", text).strip())
            for level, text in re.findall(r"<h([1-6])\b[^>]*>(.*?)</h\1>", page, flags=re.S)]


def without_motion_blocks(css: str) -> str:
    """The CSS with every "prefers-reduced-motion" block taken out, braces matched properly."""
    out, i = [], 0
    for match in re.finditer(r"@media\s*\(prefers-reduced-motion:\s*(no-preference|reduce)\)[^{]*\{", css):
        if match.start() < i:
            continue
        out.append(css[i:match.start()])
        depth, j = 1, match.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(css[j], 0)
            j += 1
        i = j
    out.append(css[i:])
    return "".join(out)


def colour_tokens(css: str) -> tuple[dict, dict]:
    """The --tokens in a stylesheet's first :root block, and in its dark-mode :root block."""
    def tokens(block: str) -> dict:
        return dict(re.findall(r"(--[a-z-]+)\s*:\s*([^;]+);", block))
    light = re.search(r":root\s*\{(.*?)\}", css, flags=re.S).group(1)
    dark = re.search(r"prefers-color-scheme:\s*dark\)\s*\{\s*:root\s*\{(.*?)\}", css, flags=re.S).group(1)
    return tokens(light), tokens(dark)


# ------------------------------------------------------------- the library page
def test_library_page_shows_every_agent_and_category():
    page = client.get("/agents")
    assert page.status_code == 200
    assert page.headers["cache-control"] == "no-cache"
    for agent in AGENTS:
        assert html.escape(agent["name"]) in page.text, agent["slug"]
        assert f'href="/agents/{agent["slug"]}"' in page.text
        assert html.escape(agent["tagline"]) in page.text
    for category in CATALOGUE["categories"]:
        assert html.escape(category["name"]) in page.text
        assert html.escape(category["blurb"]) in page.text
    assert page.text.count('class="card agent-card"') == len(AGENTS)
    assert f"Free · {len(AGENTS)} agents · no sign-up" in page.text
    assert not re.search(r"\{\{[A-Z_]+\}\}", page.text)


def test_library_page_reads_in_order_without_javascript():
    page = client.get("/agents").text
    found = headings(page)
    assert [h for h in found if h[0] == 1] == [(1, "Agent Library")]
    levels = [level for level, _ in found]
    assert all(b <= a + 1 for a, b in zip(levels, levels[1:])), "headings skip a level"
    order = ['id="title"', 'class="ticker"', 'id="browse"', 'id="how-to"', "What is an agent?",
             "Download all", "Good to know", "<footer>"]
    places = [page.index(marker) for marker in order]
    assert places == sorted(places)
    # The filters and search only appear when the script runs; every card is there without it.
    assert re.search(r'<div class="tools" data-tools hidden>', page)
    assert 'aria-pressed="true">All</button>' in page
    assert 'placeholder="Find an agent, e.g. bills, CV, packing"' in page
    assert "No agents match that. Try 'money' or 'letter'." in page
    assert 'role="status" data-count>Showing 24 agents' in page
    # Skip link, top bar and footer, with the library marked as the current page.
    assert 'href="#main"' in page and 'id="main"' in page
    assert page.count('href="/agents" aria-current="page"') == 2
    assert 'href="/agents/download-all"' in page and f"Download all {len(AGENTS)} (zip)" in page
    assert "Claude calls them skills." in page and 'href="/#free"' in page


def test_library_page_wording_from_the_brief():
    page = client.get("/agents").text
    for words in [
        "Ready-made AI helpers for everyday life.",
        "Download one, add it to Claude or paste it into any AI chat, and it&#x27;s ready in two minutes.",
        "Code execution and file creation", "Create and edit files", "Upload a skill", "Don't unzip it first.",
        "Menus change from time to time. If a step looks different, search your app's help for 'skills' or 'custom instructions'.",
        "Claude needs one zip per agent, so use each agent's own download for Claude.",
        "AI can make mistakes, so check anything important.",
        "This is general help, not professional financial, legal or medical advice.",
        "Don't paste passwords, PINs or full bank details into any AI chat.",
        "The agents are plain text files. They don't collect or send anything.",
        "They're free to use, share and change.",
    ]:
        assert words in page or words.replace("&#x27;", "'") in page, words


def test_ticker_names_every_agent_for_screen_readers_too():
    page = client.get("/agents").text
    sentence = re.search(r'<p class="visually-hidden">(.*?)</p>', page).group(1)
    for agent in AGENTS:
        assert html.escape(agent["name"]) in sentence
    track = re.search(r'<div class="ticker-track" aria-hidden="true">(.*?)</div>', page, flags=re.S).group(1)
    assert track.count(html.escape(AGENTS[0]["name"])) == 2   # twice, so the loop is seamless


def test_robots_on_the_library_page_are_hidden_from_screen_readers():
    page = client.get("/agents").text
    robots = re.findall(r'<svg[^>]*class="robot [^"]*"[^>]*>', page)
    assert len(robots) == len(AGENTS) + len(library.PARADE)
    assert all('aria-hidden="true"' in tag for tag in robots)
    assert 'role="img"' not in page   # names sit next to every robot here


def test_library_page_makes_no_third_party_requests_and_sets_no_cookies():
    page = client.get("/agents")
    assert "set-cookie" not in page.headers
    assert "site-consent.js" not in page.text and "googletagmanager" not in page.text
    for tag in re.findall(r"<(?:script|img|link|iframe)\b[^>]*>", page.text):
        if 'rel="canonical"' in tag:
            continue
        for url in re.findall(r'(?:src|href)="([^"]+)"', tag):
            assert url.startswith(("/", "data:")), tag


def test_library_files_are_served():
    for path, kind in [("/agents/library.css", "text/css"), ("/agents/robots.css", "text/css"),
                       ("/agents/library.js", "text/javascript")]:
        reply = client.get(path)
        assert reply.status_code == 200 and reply.headers["content-type"].startswith(kind), path
        assert reply.headers["cache-control"] == "no-cache"
    assert client.get("/agents/robots.css").text == (LIBRARY / "robots.css").read_text(encoding="utf-8")


def test_library_colours_match_the_home_page():
    """library.css copies the home page's colours. If the home page's change, this says so."""
    home = (ROOT / "scout" / "static" / "site" / "index.html").read_text(encoding="utf-8")
    ours = (ROOT / "scout" / "static" / "library" / "library.css").read_text(encoding="utf-8")
    for theirs, mine in zip(colour_tokens(home), colour_tokens(ours)):
        for name, value in theirs.items():
            assert mine.get(name) == value, f"{name} is {value} on the home page but {mine.get(name)} in library.css"


@pytest.mark.parametrize("css_file", [LIBRARY / "robots.css", ROOT / "scout" / "static" / "library" / "library.css"])
def test_everything_that_moves_respects_reduced_motion(css_file):
    css = css_file.read_text(encoding="utf-8")
    rest = re.sub(r"@keyframes[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", without_motion_blocks(css))
    for name, value in re.findall(r"\b(animation(?:-[a-z-]+)?)\s*:\s*([^;}]+)", rest):
        stops = value.strip().startswith("none") or (name == "animation-play-state" and "paused" in value)
        assert stops, f"{css_file.name} has movement outside the motion blocks: {name}: {value}"


def test_words_from_agents_json_are_escaped(tmp_path, monkeypatch):
    """An agent whose name is a script shows as text. Placeholders in its words stay as words."""
    (tmp_path / "robots").mkdir()
    shutil.copy(LIBRARY / "robots" / "bill-buster.svg", tmp_path / "robots" / "sneaky.svg")
    (tmp_path / "sneaky").mkdir()
    (tmp_path / "sneaky" / "SKILL.md").write_text("---\nname: sneaky\ndescription: Test.\n---\n\n<b>Hi</b>\n")
    (tmp_path / "sneaky" / "README.md").write_text("# Sneaky\n")
    agent = {
        "slug": "sneaky", "name": "<script>alert(1)</script>", "category": "money", "order": 1,
        "tagline": 'Says "{{FOOTER}}" & <b>bold</b> things', "what": "<img src=x onerror=alert(2)>",
        "how": ["<i>1</i>", "2", "3", "4"], "examples": [{"you": "<u>hi</u>", "it": "<u>yo</u>"}] * 2,
        "starter": "<em>go</em>", "goodToKnow": "<s>no</s>", "skillDescription": "Test.",
        "robot": {"file": "robots/sneaky.svg", "alt": '"><script>alert(3)</script>'},
        "files": {"skill": "sneaky/SKILL.md", "guide": "sneaky/README.md"},
    }
    (tmp_path / "agents.json").write_text(json.dumps({
        "categories": [{"id": "money", "name": "Money <b>&</b> bills", "blurb": "<marquee>x</marquee>"}],
        "agents": [agent]}))
    monkeypatch.setattr(library, "LIBRARY", tmp_path)

    page = client.get("/agents").text
    assert "<script>alert(1)</script>" not in page and "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    for unsafe in ["<b>bold</b>", "<img src=x", "<marquee>", "<b>&</b>", "<b>Hi</b>"]:
        assert unsafe not in page
    assert "Money &lt;b&gt;&amp;&lt;/b&gt; bills" in page
    assert "{{FOOTER}}" in page and page.count("<footer>") == 1   # shown as words, never filled in


def test_a_broken_agent_is_left_out_rather_than_breaking_the_page(tmp_path, monkeypatch):
    shutil.copytree(LIBRARY, tmp_path / "library")
    shutil.rmtree(tmp_path / "library" / "bill-buster")
    monkeypatch.setattr(library, "LIBRARY", tmp_path / "library")
    page = client.get("/agents")
    assert page.status_code == 200
    assert 'href="/agents/bill-buster"' not in page.text and 'href="/agents/budget-buddy"' in page.text
    assert f"Free · {len(AGENTS) - 1} agents" in page.text


# ------------------------------------------------------------------ the agents
def front_matter(text: str) -> dict:
    assert text.startswith("---\n"), "SKILL.md must start with front matter"
    block = text[4:text.index("\n---", 4)]
    fields = {}
    for line in block.splitlines():
        key, _, value = line.partition(":")
        value = value.strip()
        if value.startswith('"'):
            value = json.loads(value)
        elif value.startswith("'"):
            value = value[1:-1].replace("''", "'")
        fields[key.strip()] = value
    return fields


@pytest.mark.parametrize("slug", SLUGS)
def test_every_agent_follows_the_agent_skills_rules(slug):
    text = (LIBRARY / slug / "SKILL.md").read_text(encoding="utf-8")
    fields = front_matter(text)
    name, description = fields.get("name", ""), fields.get("description", "")
    assert name == slug, "the name must match the folder's name"
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) and len(name) <= 64
    assert "claude" not in name and "anthropic" not in name
    assert 1 <= len(description) <= 1024 and "<" not in description and ">" not in description
    assert len(text.splitlines()) < 500


def test_agents_json_and_the_folders_agree():
    categories = {c["id"] for c in CATALOGUE["categories"]}
    assert len(SLUGS) == len(set(SLUGS)), "two agents share a slug"
    folders = {p.name for p in LIBRARY.iterdir() if p.is_dir() and p.name != "robots"}
    assert folders == set(SLUGS), "every folder needs an entry in agents.json, and every entry a folder"
    for agent in AGENTS:
        slug = agent["slug"]
        assert agent["category"] in categories, slug
        assert (LIBRARY / slug / "SKILL.md").is_file() and (LIBRARY / slug / "README.md").is_file(), slug
        assert agent["robot"]["file"] == f"robots/{slug}.svg" and (LIBRARY / agent["robot"]["file"]).is_file(), slug
        assert agent["files"] == {"skill": f"{slug}/SKILL.md", "guide": f"{slug}/README.md"}, slug
        assert len(agent["examples"]) >= 2 and all(e["you"] and e["it"] for e in agent["examples"]), slug
        assert agent["starter"] and len(agent["how"]) == 4 and agent["robot"]["alt"], slug
    robots = {p.stem for p in (LIBRARY / "robots").glob("*.svg")}
    assert robots == set(SLUGS), "every robot needs an agent, and every agent a robot"
    assert library.Catalogue().agents == sorted(AGENTS, key=lambda a: a["order"])   # nothing left out


def test_the_read_me_first_note_and_agents_json_keep_up_with_the_agents():
    """Adding an agent (docs/agent-library.md) also means listing it in READ-ME-FIRST.md, the note
    in "Download all", with the new total, and copying its SKILL.md description into agents.json."""
    note = (LIBRARY / "READ-ME-FIRST.md").read_text(encoding="utf-8")
    assert f"all {len(SLUGS)} agents" in note, "READ-ME-FIRST.md gives the wrong number of agents"
    assert sorted(re.findall(r"\(`([a-z0-9-]+)/`\)", note)) == sorted(SLUGS), "READ-ME-FIRST.md's list is out of date"
    for agent in AGENTS:
        description = front_matter((LIBRARY / agent["slug"] / "SKILL.md").read_text(encoding="utf-8"))["description"]
        assert agent["skillDescription"] == description, f"{agent['slug']}: skillDescription differs from SKILL.md"


def test_every_robot_is_hidden_from_screen_readers():
    for slug in SLUGS:
        svg = (LIBRARY / "robots" / f"{slug}.svg").read_text(encoding="utf-8")
        opening = svg[:svg.index(">")]
        assert 'aria-hidden="true"' in opening and 'focusable="false"' in opening, slug
        assert " id=" not in svg, f"{slug}: an id would clash when the robot appears twice on a page"


# ------------------------------------------------------------- an agent's page
def meta(page: str, attribute: str, name: str) -> str:
    match = re.search(rf'<meta {attribute}="{re.escape(name)}" content="([^"]*)">', page)
    return match.group(1) if match else ""


@pytest.mark.parametrize("agent", AGENTS, ids=SLUGS)
def test_every_agent_has_a_page(agent):
    slug, name, tagline = agent["slug"], html.escape(agent["name"]), html.escape(agent["tagline"])
    reply = client.get(f"/agents/{slug}")
    assert reply.status_code == 200 and reply.headers["cache-control"] == "no-cache"
    page = reply.text
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", page, flags=re.S).group(1)
    assert re.sub(r"<[^>]+>", "", h1).strip() == name
    assert f"<title>{name}: {tagline} | Agent Library</title>" in page
    assert meta(page, "name", "description") == tagline
    assert meta(page, "property", "og:description") == tagline
    assert meta(page, "property", "og:title") == f"{name} | Agent Library"
    assert meta(page, "property", "og:url") == f"https://buildingscout.info/agents/{slug}"
    assert meta(page, "property", "og:image").startswith("https://buildingscout.info/og-image.jpg")
    assert f'<link rel="canonical" href="https://buildingscout.info/agents/{slug}">' in page
    assert not re.search(r"\{\{[A-Z_]+\}\}", page)
    # Everything reads without JavaScript: what it does, every example, every step, the starter...
    for words in [agent["what"], agent["starter"], agent["goodToKnow"], *agent["how"],
                  *(e["you"] for e in agent["examples"]), *(e["it"] for e in agent["examples"])]:
        assert html.escape(words) in page, words
    # ...and the download and the instructions are plain links.
    assert f'href="/agents/{slug}/download"' in page and f'href="/agents/{slug}/SKILL.md"' in page
    assert f"<code>{slug}.zip</code>" in page


def test_agent_page_reads_in_order():
    agent = AGENTS[0]
    page = client.get(f"/agents/{agent['slug']}").text
    found = headings(page)
    assert [level for level, _ in found].count(1) == 1
    levels = [level for level, _ in found]
    assert all(b <= a + 1 for a, b in zip(levels, levels[1:])), "headings skip a level"
    titles = [text for level, text in found if level == 2]
    category = next(c["name"] for c in CATALOGUE["categories"] if c["id"] == agent["category"])
    assert titles == ["What it does", "Watch it work", "How it works", "Try this first", "Add it to your AI",
                      "Good to know", html.escape(f"More in {category}")]
    assert '<nav class="crumbs" aria-label="Breadcrumb">' in page
    assert '<a href="/agents">Agent Library</a>' in page and f'#cat-{agent["category"]}">' in page
    assert "An illustration of the kind of help you&#x27;ll get." in page or "An illustration of the kind of help you'll get." in page
    assert "AI can make mistakes, so check anything important. This is general help, not professional advice." in page
    assert page.index("<footer>") > page.index("All agents</a>")


def test_agent_page_extras_only_appear_with_javascript():
    agent = AGENTS[0]
    page = client.get(f"/agents/{agent['slug']}").text
    assert re.search(r'<button type="button" class="btn btn-white" data-copy="skill-text" hidden>Copy instructions</button>', page)
    assert re.search(r'data-copy="starter-text" hidden>Copy</button>', page)
    assert '<div class="picker" data-picker hidden>' in page
    assert page.count('class="pair"') == len(agent["examples"])   # every example, as You / name pairs
    # The text the copy button copies is the agent's own instructions.
    copied = re.search(r'<pre class="skill-text" id="skill-text" hidden>(.*?)</pre>', page, flags=re.S).group(1)
    assert html.unescape(copied) == (LIBRARY / agent["slug"] / "SKILL.md").read_text(encoding="utf-8")


def test_the_big_robot_is_a_picture_and_the_rest_are_hidden():
    agent = AGENTS[0]
    page = client.get(f"/agents/{agent['slug']}").text
    robots = re.findall(r'<svg[^>]*class="robot [^"]*"[^>]*>', page)
    described = [tag for tag in robots if 'role="img"' in tag]
    assert len(described) == 1
    assert f'aria-label="{html.escape(agent["robot"]["alt"])}"' in described[0]
    assert "aria-hidden" not in described[0]
    assert all('aria-hidden="true"' in tag for tag in robots if tag is not described[0])
    others = [a for a in AGENTS if a["category"] == agent["category"] and a is not agent]
    for other in others:
        assert f'href="/agents/{other["slug"]}"' in page
    assert f'href="/agents/{agent["slug"]}"' not in page   # it doesn't list itself under "More in"


@pytest.mark.parametrize("path", [
    "/agents/no-such-agent", "/agents/Bill-Buster", "/agents/BILL-BUSTER", "/agents/bill-buster.",
    "/agents/bill_buster", "/agents/%2e%2e", "/agents/%2E%2E/%2E%2E/scout/config.py", "/agents/..%2fserver.py",
    "/agents/bill-buster%2f..%2f..%2fagents.json", "/agents/robots", "/agents/a/b/c", "/agents/%20bill-buster",
])
def test_unknown_agents_get_the_friendly_404_page(path):
    reply = client.get(path)
    assert reply.status_code == 404
    assert "<h1>Page not found</h1>" in reply.text


def test_an_agent_without_its_folder_has_no_page(tmp_path, monkeypatch):
    shutil.copytree(LIBRARY, tmp_path / "library")
    (tmp_path / "library" / "bill-buster" / "README.md").unlink()
    monkeypatch.setattr(library, "LIBRARY", tmp_path / "library")
    assert client.get("/agents/bill-buster").status_code == 404
    assert client.get("/agents/budget-buddy").status_code == 200


def test_agent_page_words_are_escaped(tmp_path, monkeypatch):
    (tmp_path / "robots").mkdir()
    shutil.copy(LIBRARY / "robots" / "bill-buster.svg", tmp_path / "robots" / "sneaky.svg")
    (tmp_path / "sneaky").mkdir()
    (tmp_path / "sneaky" / "SKILL.md").write_text("---\nname: sneaky\ndescription: Test.\n---\n\n</pre><script>alert(4)</script>\n")
    (tmp_path / "sneaky" / "README.md").write_text("# Sneaky\n")
    agent = {
        "slug": "sneaky", "name": "<script>alert(1)</script>", "category": "money", "order": 1,
        "tagline": '"><script>alert(5)</script>', "what": "<img src=x onerror=alert(2)>",
        "how": ["<i>1</i>", "{{FOOTER}}", "3", "4"], "examples": [{"you": "<u>hi</u>", "it": "<u>yo</u>"}] * 2,
        "starter": "<em>go</em>", "goodToKnow": "<s>no</s>", "skillDescription": "Test.",
        "robot": {"file": "robots/sneaky.svg", "alt": '"><script>alert(3)</script>'},
        "files": {"skill": "sneaky/SKILL.md", "guide": "sneaky/README.md"},
    }
    (tmp_path / "agents.json").write_text(json.dumps({
        "categories": [{"id": "money", "name": "<b>Money</b>", "blurb": "x"}], "agents": [agent]}))
    monkeypatch.setattr(library, "LIBRARY", tmp_path)

    page = client.get("/agents/sneaky").text
    assert "<script>alert" not in page
    for unsafe in ["<img src=x", "<u>", "<em>", "<s>", "<i>1</i>", "<b>Money</b>", "</pre><script>"]:
        assert unsafe not in page, unsafe
    assert 'aria-label="&quot;&gt;&lt;script&gt;alert(3)&lt;/script&gt;"' in page
    assert "{{FOOTER}}" in page and page.count("<footer>") == 1


# ------------------------------------------------------------------- downloads
def unzip(content: bytes) -> dict[str, bytes]:
    import io
    import zipfile
    with zipfile.ZipFile(io.BytesIO(content)) as zipped:
        assert zipped.testzip() is None
        return {name: zipped.read(name) for name in zipped.namelist()}


@pytest.mark.parametrize("slug", SLUGS)
def test_each_download_is_a_zip_with_the_folder_inside(slug):
    reply = client.get(f"/agents/{slug}/download")
    assert reply.status_code == 200
    assert reply.headers["content-type"] == "application/zip"
    assert reply.headers["content-disposition"] == f'attachment; filename="{slug}.zip"'
    assert reply.headers["cache-control"] == "no-cache"
    files = unzip(reply.content)
    assert set(files) == {f"{slug}/SKILL.md", f"{slug}/README.md"}
    for name in ("SKILL.md", "README.md"):
        assert files[f"{slug}/{name}"] == (LIBRARY / slug / name).read_bytes()


def test_download_all_holds_every_agent_and_nothing_else():
    reply = client.get("/agents/download-all")
    assert reply.status_code == 200
    assert reply.headers["content-type"] == "application/zip"
    assert reply.headers["content-disposition"] == 'attachment; filename="agent-library.zip"'
    files = unzip(reply.content)
    expected = {"agent-library/READ-ME-FIRST.md"} | {f"agent-library/{s}/{n}" for s in SLUGS for n in ("SKILL.md", "README.md")}
    assert set(files) == expected
    assert files["agent-library/READ-ME-FIRST.md"] == (LIBRARY / "READ-ME-FIRST.md").read_bytes()
    assert files["agent-library/bill-buster/SKILL.md"] == (LIBRARY / "bill-buster" / "SKILL.md").read_bytes()


def test_downloads_never_include_hidden_or_extra_files(tmp_path, monkeypatch):
    shutil.copytree(LIBRARY, tmp_path / "library")
    (tmp_path / "library" / "bill-buster" / ".DS_Store").write_bytes(b"\0\0\0\1Bud1")
    (tmp_path / "library" / "bill-buster" / "notes.txt").write_text("my notes")
    monkeypatch.setattr(library, "LIBRARY", tmp_path / "library")
    assert set(unzip(client.get("/agents/bill-buster/download").content)) == {"bill-buster/SKILL.md", "bill-buster/README.md"}
    every = set(unzip(client.get("/agents/download-all").content))
    assert not any(".DS_Store" in name or "notes.txt" in name or "robots" in name for name in every)


def test_an_edited_agent_downloads_at_once(tmp_path, monkeypatch):
    shutil.copytree(LIBRARY, tmp_path / "library")
    monkeypatch.setattr(library, "LIBRARY", tmp_path / "library")
    skill = tmp_path / "library" / "bill-buster" / "SKILL.md"
    skill.write_text(skill.read_text(encoding="utf-8") + "\nOne more thing.\n", encoding="utf-8")
    files = unzip(client.get("/agents/bill-buster/download").content)
    assert files["bill-buster/SKILL.md"].endswith(b"One more thing.\n")
    assert client.get("/agents/bill-buster/SKILL.md").text.endswith("One more thing.\n")


@pytest.mark.parametrize("slug", SLUGS)
def test_the_instructions_read_as_plain_text(slug):
    reply = client.get(f"/agents/{slug}/SKILL.md")
    assert reply.status_code == 200
    assert reply.headers["content-type"] == "text/plain; charset=utf-8"
    assert reply.headers["cache-control"] == "no-cache"
    assert reply.content == (LIBRARY / slug / "SKILL.md").read_bytes()


@pytest.mark.parametrize("path", [
    "/agents/no-such-agent/download", "/agents/Bill-Buster/download", "/agents/%2e%2e/download",
    "/agents/no-such-agent/SKILL.md", "/agents/bill-buster/README.md", "/agents/bill-buster/skill.md",
    "/agents/%2e%2e/SKILL.md", "/agents/bill-buster/download/extra",
])
def test_unknown_downloads_get_the_friendly_404_page(path):
    reply = client.get(path)
    assert reply.status_code == 404 and "<h1>Page not found</h1>" in reply.text


def test_fixed_addresses_are_never_taken_for_agents():
    assert client.get("/agents/download-all").headers["content-type"] == "application/zip"
    assert client.get("/agents/robots.css").headers["content-type"].startswith("text/css")
    assert client.get("/agents/library.css").headers["content-type"].startswith("text/css")
    assert client.get("/agents/library.js").headers["content-type"].startswith("text/javascript")


def test_no_zip_files_are_kept_in_the_project():
    """The zips are made on request, so none are saved in the project."""
    assert not [p for folder in ("scout", "docs", "tests", "book") for p in (ROOT / folder).rglob("*.zip")]
    assert not list(ROOT.glob("*.zip"))


# ------------------------------------------------------------------- motion
def test_pages_stay_light():
    """The brief's budget, not counting the fonts the site already loads."""
    shared = sum(len(client.get(p).content) for p in ("/agents/library.css", "/agents/robots.css", "/agents/library.js"))
    assert len(client.get("/agents").content) + shared < 250_000
    for slug in SLUGS:
        assert len(client.get(f"/agents/{slug}").content) + shared < 120_000, slug
    assert len(client.get("/agents/library.js").content) < 15_500


def test_the_parade_has_one_robot_from_each_category():
    page = client.get("/agents").text
    art = page[page.index('<svg class="parade-art"'):page.index("</svg>\n      </div>")]
    paraded = re.findall(r'class="robot parade-bot parade-bot-\d robot--([a-z0-9-]+)"', art)
    assert len(paraded) == len(CATALOGUE["categories"])
    assert {next(a["category"] for a in AGENTS if a["slug"] == s) for s in paraded} == {c["id"] for c in CATALOGUE["categories"]}
    assert art.count("data-front") == 1 and 'class="wire' in art and 'class="pulse' in art


def test_the_robot_can_travel_from_card_to_page():
    css = (ROOT / "scout" / "static" / "library" / "library.css").read_text(encoding="utf-8")
    assert "@view-transition { navigation: auto; }" in css
    assert "@view-transition" not in without_motion_blocks(css)   # never with reduced motion
    page = client.get("/agents/party-planner").text
    assert re.search(r'<svg style="view-transition-name:robot-party-planner" class="robot hero-bot ', page)


# ------------------------------------------------------- linked into the site
def test_the_home_page_leads_to_the_library():
    page = client.get("/").text
    assert '<a class="navlink" href="/agents">Agents</a>' in page            # top bar (hidden on phones...)
    assert '<a class="btn btn-clay" href="/agents">Browse all 24 agents</a>' in page   # ...so also this section
    assert '<li><a href="/agents">Agent Library</a></li>' in page            # and the footer
    assert "Meet the Agent Library" in page
    assert "24 free AI helpers for everyday life, each with its own robot." in page
    assert '<link rel="stylesheet" href="/agents/robots.css">' in page
    assert not re.search(r"\{\{[A-Z_]+\}\}", page)
    teaser = page[page.index('class="teaser-robots"'):page.index("Browse all 24 agents")]
    robots = re.findall(r'class="robot robot--([a-z0-9-]+)"', teaser)
    assert len(robots) == 6 and 'aria-hidden="true" data-teaser' in page
    assert {next(a["category"] for a in AGENTS if a["slug"] == s) for s in robots} == {c["id"] for c in CATALOGUE["categories"]}
    # The new section comes straight after "See what Scout writes".
    assert page.index("See what Scout writes") < page.index("Meet the Agent Library") < page.index("About the author")


def test_a_mistake_in_agents_json_never_breaks_the_home_page(tmp_path, monkeypatch):
    shutil.copytree(LIBRARY, tmp_path / "library")
    broken = (tmp_path / "library" / "agents.json")
    broken.write_text(broken.read_text(encoding="utf-8").replace("},\n    {", "}\n    {", 1), encoding="utf-8")  # a lost comma
    monkeypatch.setattr(library, "LIBRARY", tmp_path / "library")
    page = client.get("/")
    assert page.status_code == 200
    assert f"Browse all {len(AGENTS)} agents" in page.text and "{{" not in page.text


def test_a_slash_at_the_end_still_finds_the_page():
    for path, target in [("/agents/", "/agents"), ("/agents/bill-buster/", "/agents/bill-buster")]:
        reply = client.get(path, follow_redirects=False)
        assert reply.status_code == 301 and reply.headers["location"] == target
    for path in ["/agents/no-such-agent/", "/agents/Bill-Buster/", "/agents/bill-buster/download/"]:
        assert client.get(path, follow_redirects=False).status_code == 404, path


def test_an_agent_alone_in_its_category_suggests_others(tmp_path, monkeypatch):
    shutil.copytree(LIBRARY, tmp_path / "library")
    data = json.loads((tmp_path / "library" / "agents.json").read_text(encoding="utf-8"))
    data["categories"].append({"id": "solo", "name": "Solo", "blurb": "Just one."})
    next(a for a in data["agents"] if a["slug"] == "trip-planner")["category"] = "solo"
    (tmp_path / "library" / "agents.json").write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(library, "LIBRARY", tmp_path / "library")
    page = client.get("/agents/trip-planner").text
    assert "More in Solo" not in page and ">More agents</h2>" in page
    assert page.count('class="card agent-card"') == 3 and 'href="/agents/bill-buster"' in page


def test_the_demo_footer_and_the_privacy_note_mention_the_library():
    assert '<a href="/agents">Agent Library</a>' in client.get("/demo").text
    assert "The Agent Library doesn't store anything about visitors or downloads" in client.get("/privacy").text


def test_search_engines_and_ai_assistants_can_find_the_library():
    from xml.etree import ElementTree
    reply = client.get("/sitemap-agents.xml")
    assert reply.status_code == 200 and reply.headers["content-type"].startswith("application/xml")
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text for e in ElementTree.fromstring(reply.text).findall("s:url/s:loc", ns)]
    assert locs == ["https://buildingscout.info/agents"] + [f"https://buildingscout.info/agents/{s}" for s in SLUGS]
    assert f"<lastmod>{CATALOGUE['updated']}</lastmod>" in reply.text
    assert "Sitemap: https://buildingscout.info/sitemap-agents.xml" in client.get("/robots.txt").text
    text = client.get("/llms.txt").text
    assert "## The Agent Library" in text and "](https://buildingscout.info/agents):" in text
    for agent in AGENTS:
        assert f"- [{agent['name']}](https://buildingscout.info/agents/{agent['slug']}): {agent['tagline']}" in text
