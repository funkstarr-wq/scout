"""The Agent Library: free, ready-made AI helpers ("agents") that visitors download for Claude or
paste into any AI chat.

Everything the library shows comes from scout/library/agents.json. The server fills the pages in
scout/static/library/ with words from that file, escaped, so the pages read fully without
JavaScript and link previews show real text. The file is read again on every visit, so an edited
agent shows up at once. Nothing here ever calls Claude.
"""
from __future__ import annotations

import html
import io
import json
import re
import time
import zipfile
from pathlib import Path

from . import config

HERE = Path(__file__).resolve().parent
LIBRARY = HERE / "library"            # agents.json, one folder per agent, the robots and robots.css
PAGES = HERE / "static" / "library"   # the page templates, library.css and library.js

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")   # lowercase words joined by single hyphens
PLACEHOLDER = re.compile(r"\{\{([A-Z_]+)\}\}")
ROBOT_HIDDEN = re.compile(r'\saria-hidden="true"')

# The robot parade in the library's hero: one robot from each category, in two staggered rows,
# each standing on the cover's wires. (slug, x, y, size) in the drawing's own units. The first is
# in front, and its eyes follow the pointer.
PARADE = (
    ("bill-buster", 0, 228, 150),
    ("home-fix-helper", 122, 30, 150),
    ("fridge-raider", 245, 222, 150),
    ("interview-coach", 367, 10, 150),
    ("party-planner", 490, 214, 150),
    ("trip-planner", 604, 0, 130),
)
BOB_SECONDS = 3.2   # one robot bob in robots.css; neighbours start at different points of it


def site() -> str:
    return config.SITE_URL.rstrip("/")


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


class Catalogue:
    """The agents and categories in agents.json, in order. Only agents the site can show are
    kept: each needs a known category, its folder (SKILL.md and README.md) and its robot. The
    tests insist on all three, so on the real site nothing is ever left out."""

    def __init__(self) -> None:
        data = json.loads((LIBRARY / "agents.json").read_text(encoding="utf-8"))
        self.updated: str = data.get("updated", "")   # the day agents.json was last changed, for the site map
        self.categories: list[dict] = list(data["categories"])
        self.category = {c["id"]: c for c in self.categories}
        self.agents: list[dict] = sorted((a for a in data["agents"] if self.complete(a)), key=lambda a: a["order"])
        self.by_slug = {a["slug"]: a for a in self.agents}

    def complete(self, agent: dict) -> bool:
        slug = agent.get("slug", "")
        return (bool(SLUG.fullmatch(slug)) and agent.get("category") in self.category
                and (LIBRARY / slug / "SKILL.md").is_file() and (LIBRARY / slug / "README.md").is_file()
                and robot_file(slug).is_file())

    def find(self, slug: str) -> dict | None:
        """The agent with this address, or None. Only exact lowercase slugs count, so capitals,
        dots and slashes ('../') never reach a file."""
        return self.by_slug.get(slug) if SLUG.fullmatch(slug) else None

    def in_category(self, category_id: str) -> list[dict]:
        return [a for a in self.agents if a["category"] == category_id]


def robot_file(slug: str) -> Path:
    return LIBRARY / "robots" / f"{slug}.svg"


def robot(slug: str, *, label: str = "", style: str = "", classes: str = "", attrs: str = "") -> str:
    """An agent's robot, written straight into the page so robots.css can move it. Robots are
    decoration, hidden from screen readers, unless given a label: then they're a picture with
    that description. `attrs` is trusted markup from this file, never words from agents.json."""
    svg = robot_file(slug).read_text(encoding="utf-8").strip()
    if label:
        svg = ROBOT_HIDDEN.sub(f' role="img" aria-label="{esc(label)}"', svg, count=1)
    if classes:
        svg = svg.replace('class="robot ', f'class="robot {esc(classes)} ', 1)
    extra = attrs + (f' style="{esc(style)}"' if style else "")
    return svg.replace("<svg ", f"<svg{extra} ", 1) if extra else svg


def bob_delay(index: int) -> str:
    """A different starting point in the bob for each robot, so neighbours don't bob in step."""
    return f"--r-delay:-{(index * 0.53) % BOB_SECONDS:.2f}s"


def fill(template: str, **values: str) -> str:
    """A page from scout/static/library with its {{PLACEHOLDERS}} filled in, in one pass. Every
    value must already be safe HTML (the builders below escape agents.json's words), and one pass
    means words that happen to contain {{SOMETHING}} are shown as they are, never filled in."""
    text = (PAGES / template).read_text(encoding="utf-8")
    return PLACEHOLDER.sub(lambda m: values[m.group(1)], text)


# ------------------------------------------------------------- shared parts
def top_bar(on_library: bool) -> str:
    return fill("topbar.html", AGENTS_CURRENT=' aria-current="page"' if on_library else "")


def footer(on_library: bool) -> str:
    return fill("footer.html", AGENTS_CURRENT=' aria-current="page"' if on_library else "")


def add_to_ai(agent: dict | None = None) -> str:
    """The two "add it to your AI" panels: the same steps as every agent's README.md."""
    if agent is None:
        return fill("add-to-ai.html", ZIP="the agent's zip file", AGENT="the agent",
                    COPY_STEP="Press <b>Copy instructions</b> on the agent's page, or open <code>SKILL.md</code> "
                              "from its download in any text editor.")
    slug, name = esc(agent["slug"]), esc(agent["name"])
    return fill("add-to-ai.html", ZIP=f"the <code>{slug}.zip</code> file", AGENT=name,
                COPY_STEP=f'Press <b>Copy instructions</b> at the top of this page, or open '
                          f'<a href="/agents/{slug}/SKILL.md">the instructions</a> and copy them all.')


def card(cat: Catalogue, agent: dict, index: int) -> str:
    """One agent's card: its robot on a clay stage, its category, its name (a link that covers the
    whole card), its tagline and "Meet {name}". The search box looks through data-search."""
    slug, name = agent["slug"], agent["name"]
    category = cat.category[agent["category"]]["name"]
    search = " ".join([name, agent["tagline"], category, agent["what"]]).lower()
    return (
        f'<li class="card agent-card" data-category="{esc(agent["category"])}" data-search="{esc(search)}">'
        f'<div class="stage">{robot(slug, style=bob_delay(index))}</div>'
        f'<p class="tag">{esc(category)}</p>'
        f'<h3><a href="/agents/{esc(slug)}">{esc(name)}</a></h3>'
        f'<p class="tl">{esc(agent["tagline"])}</p>'
        f'<p class="card-cta">Meet {esc(name)}<span aria-hidden="true"> →</span></p>'
        "</li>"
    )


# ------------------------------------------------------------ the library page
def parade(cat: Catalogue) -> str:
    bots = []
    for i, (slug, x, y, size) in enumerate(PARADE):
        if cat.find(slug) is None:
            continue
        attrs = f' x="{x}" y="{y}" width="{size}" height="{size}"' + (" data-front" if i == 0 else "")
        # The size is also set as a style, because robots.css makes a robot as wide as its box.
        style = f"{bob_delay(i)};width:{size}px;height:{size}px"
        bots.append(robot(slug, style=style, classes=f"parade-bot parade-bot-{i + 1}", attrs=attrs))
    return "\n".join(bots)


def ticker(cat: Catalogue) -> tuple[str, str]:
    """The scrolling names (twice, so the loop is seamless) and the sentence screen readers hear."""
    names = [a["name"] for a in cat.agents]
    run = "".join(f"{esc(n)}<i>●</i>" for n in names)
    listed = ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else "".join(names)
    return f"<span>{run}</span><span>{run}</span>", esc(f"The library's agents are {listed}.")


def chips(cat: Catalogue) -> str:
    out = ['<button type="button" class="chip" data-filter="all" aria-pressed="true">All</button>']
    out += [f'<button type="button" class="chip" data-filter="{esc(c["id"])}" aria-pressed="false">{esc(c["name"])}</button>'
            for c in cat.categories if cat.in_category(c["id"])]
    return "\n          ".join(out)


def categories(cat: Catalogue) -> str:
    sections, index = [], 0
    for c in cat.categories:
        agents = cat.in_category(c["id"])
        if not agents:
            continue
        cards = []
        for agent in agents:
            cards.append(card(cat, agent, index))
            index += 1
        cid = esc(c["id"])
        sections.append(
            f'<section class="cat" data-cat="{cid}" aria-labelledby="cat-{cid}">'
            f'<h2 id="cat-{cid}">{esc(c["name"])}</h2>'
            f'<p class="blurb">{esc(c["blurb"])}</p>'
            f'<ul class="cards">{"".join(cards)}</ul></section>'
        )
    return "\n".join(sections)


def recipe_card(cat: Catalogue, slug: str = "bill-buster", lines: int = 9) -> str:
    """The first lines of one agent's instructions, shown as they are: plain text."""
    agent = cat.find(slug) or (cat.agents[0] if cat.agents else None)
    if agent is None:
        return ""
    text = (LIBRARY / agent["slug"] / "SKILL.md").read_text(encoding="utf-8")
    start = "\n".join(text.splitlines()[:lines]).rstrip()
    return (f'<figure class="recipe"><pre>{esc(start)}\n…</pre>'
            f'<figcaption>The start of {esc(agent["name"])}\'s instructions. '
            f'<a href="/agents/{esc(agent["slug"])}/SKILL.md">Read them all</a></figcaption></figure>')


def library_page() -> str:
    cat = Catalogue()
    track, sentence = ticker(cat)
    base = site()
    return fill(
        "library.html",
        CANONICAL=esc(f"{base}/agents"),
        SITE=esc(base),
        COUNT=str(len(cat.agents)),
        TOPBAR=top_bar(on_library=True),
        PARADE=parade(cat),
        TICKER=track,
        TICKER_SENTENCE=sentence,
        CHIPS=chips(cat),
        CATEGORIES=categories(cat),
        ADD_TO_AI=add_to_ai(),
        RECIPE=recipe_card(cat),
        FOOTER=footer(on_library=True),
    )


def teaser_robots() -> str:
    """The home page's "Meet the Agent Library": the parade's robots, one from each category, each on a
    clay stage. They're decoration (the words beside them say what they are)."""
    cat = Catalogue()
    return "".join(f'<span class="teaser-stage">{robot(slug, style=bob_delay(i))}</span>'
                   for i, (slug, *_place) in enumerate(PARADE) if cat.find(slug))


# ------------------------------------------------------------- an agent's page
def chip_label(text: str, most: int = 36) -> str:
    """The start of an example, cut at a word, for its button."""
    if len(text) <= most:
        return text
    cut = text[:most].rsplit(" ", 1)[0].rstrip(",.;:!?")
    return cut + "…"


def examples(agent: dict) -> tuple[str, str]:
    """The example chats: a chip for each, and each pair of messages. Without JavaScript every
    pair shows, as plain "You" and "{name}" messages; the script plays one at a time."""
    name = esc(agent["name"])
    chips, pairs = [], []
    for i, example in enumerate(agent["examples"]):
        chips.append(f'<button type="button" class="chip-btn" data-example="{i}" aria-pressed="{str(i == 0).lower()}">'
                     f'{esc(chip_label(example["you"]))}</button>')
        pairs.append(
            f'<div class="pair" data-pair="{i}">'
            f'<p class="msg msg-you"><b class="who">You</b> <span class="said">{esc(example["you"])}</span></p>'
            f'<p class="msg msg-it"><b class="who">{name}</b> <span class="said">{esc(example["it"])}</span></p>'
            "</div>"
        )
    return "\n            ".join(chips), "\n".join(pairs)


def how_steps(agent: dict) -> str:
    return "\n".join(f'<li class="step"><span class="num" aria-hidden="true">{i}</span><p>{esc(step)}</p></li>'
                     for i, step in enumerate(agent["how"], start=1))


def agent_page(slug: str) -> str | None:
    """The agent's own page, or None if there's no such agent (the server then shows its 404 page)."""
    cat = Catalogue()
    agent = cat.find(slug)
    if agent is None:
        return None
    category = cat.category[agent["category"]]
    name, tagline, base = agent["name"], agent["tagline"], site()
    chips_html, pairs_html = examples(agent)
    others = [a for a in cat.in_category(agent["category"]) if a["slug"] != slug]
    more_title = f"More in {category['name']}"
    if not others:   # the only agent in its category: suggest the first few from the rest of the library
        others, more_title = [a for a in cat.agents if a["slug"] != slug][:3], "More agents"
    first = cat.agents.index(others[0]) if others else 0
    first_words, _, last_word = name.rpartition(" ")   # set like the cover: white, then the last word in blue
    return fill(
        "agent.html",
        TITLE=esc(f"{name}: {tagline} | Agent Library"),
        NAME=esc(name),
        NAME_TITLE=(f'<span class="w">{esc(first_words)}</span> ' if first_words else "") + f'<span class="b">{esc(last_word)}</span>',
        TAGLINE=esc(tagline),
        SLUG=esc(slug),
        CANONICAL=esc(f"{base}/agents/{slug}"),
        SITE=esc(base),
        CATEGORY=esc(category["name"]),
        CATEGORY_ID=esc(category["id"]),
        TOPBAR=top_bar(on_library=False),
        ROBOT=robot(slug, label=agent["robot"]["alt"], classes="hero-bot", style=f"view-transition-name:robot-{slug}"),
        SKILL_TEXT=esc((LIBRARY / slug / "SKILL.md").read_text(encoding="utf-8")),
        WHAT=esc(agent["what"]),
        EXAMPLE_CHIPS=chips_html,
        PLAYER_ROBOT=robot(slug, classes="player-bot"),
        EXAMPLES=pairs_html,
        HOW_STEPS=how_steps(agent),
        STARTER=esc(agent["starter"]),
        ADD_TO_AI=add_to_ai(agent),
        GOOD_TO_KNOW=esc(agent["goodToKnow"]),
        MORE_TITLE=esc(more_title),
        MORE="".join(card(cat, other, first + i) for i, other in enumerate(others)),
        FOOTER=footer(on_library=False),
    )


# ------------------------------------------------------------------- downloads
# The zips are made when someone asks for one, in memory, so editing a SKILL.md is all it takes to
# update its download. Only the two files named here go in: never hidden files such as .DS_Store.
AGENT_FILES = ("SKILL.md", "README.md")


def add_file(zipped: zipfile.ZipFile, path: Path, name_in_zip: str) -> None:
    stamp = time.localtime(path.stat().st_mtime)[:6]
    info = zipfile.ZipInfo(name_in_zip, date_time=max(stamp, (1980, 1, 1, 0, 0, 0)))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16   # an ordinary file anyone can read
    zipped.writestr(info, path.read_bytes())


def agent_zip(agent: dict) -> bytes:
    """<slug>.zip holding <slug>/SKILL.md and <slug>/README.md: the folder inside the zip is what
    Claude's "Upload a skill" expects."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zipped:
        for name in AGENT_FILES:
            add_file(zipped, LIBRARY / agent["slug"] / name, f"{agent['slug']}/{name}")
    return buffer.getvalue()


def library_zip() -> bytes:
    """agent-library.zip: READ-ME-FIRST.md, then every agent's folder."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zipped:
        add_file(zipped, LIBRARY / "READ-ME-FIRST.md", "agent-library/READ-ME-FIRST.md")
        for agent in Catalogue().agents:
            for name in AGENT_FILES:
                add_file(zipped, LIBRARY / agent["slug"] / name, f"agent-library/{agent['slug']}/{name}")
    return buffer.getvalue()


def instructions(agent: dict) -> Path:
    return LIBRARY / agent["slug"] / "SKILL.md"
