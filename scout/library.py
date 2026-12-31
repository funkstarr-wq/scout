"""The Agent Library: free, ready-made AI helpers ("agents") that visitors download for Claude or
paste into any AI chat.

Everything the library shows comes from scout/library/agents.json: three sections (Everyday life,
At work and Marketing team), their categories, and the agents, each with a first name ("Billie the Bill Buster"). The
server fills the pages in scout/static/library/ with words from that file, escaped, so the pages
read fully without JavaScript and link previews show real text. The file is read again on every
visit, so an edited agent shows up at once. Nothing here ever calls Claude.

The one thing that isn't in a file is a team's "fresh notes": facts the background researcher
found (sourcing.py) and the owner checked and published. They come from the database.
"""
from __future__ import annotations

import html
import io
import json
import logging
import re
import time
import zipfile
from datetime import datetime
from pathlib import Path

from . import config, store

HERE = Path(__file__).resolve().parent
LIBRARY = HERE / "library"            # agents.json, one folder per agent, the robots and robots.css
PAGES = HERE / "static" / "library"   # the page templates, library.css and library.js

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")   # lowercase words joined by single hyphens
log = logging.getLogger("scout")
PLACEHOLDER = re.compile(r"\{\{([A-Z_]+)\}\}")
ROBOT_HIDDEN = re.compile(r'\saria-hidden="true"')

# The robot parade in the library's hero, in two staggered rows, each robot standing on the cover's
# wires. (slug, x, y, size) in the drawing's own units. The first is in front, and its eyes follow
# the pointer.
PARADE = (
    ("bill-buster", 0, 228, 150),
    ("home-fix-helper", 122, 30, 150),
    ("fridge-raider", 245, 222, 150),
    ("interview-coach", 367, 10, 150),
    ("party-planner", 490, 214, 150),
    ("trip-planner", 604, 0, 130),
)
# The row of work robots in the At work section's black band.
WORK_ROW = ("product-manager", "scrum-master", "ux-designer", "spreadsheet-wizard",
            "team-leader-coach", "social-media-manager", "trades-office-manager")
# The Marketing team's row, in its blue band: one robot from seven of its teams.
MARKETING_ROW = ("budget-planner", "hook-tester", "page-refresher", "answer-writer", "stock-watcher",
                 "video-scripter", "newsletter-writer")
ROWS = {"work": WORK_ROW, "marketing": MARKETING_ROW}
BANDS = {"work": "band-night", "marketing": "band-blue"}   # each section's band; any other is paper
# The home page's "Meet the Agent Library": two robots from each section.
TEASER = ("bill-buster", "fridge-raider", "scrum-master", "spreadsheet-wizard", "offer-builder", "video-scripter")
BOB_SECONDS = 3.2   # one robot bob in robots.css; neighbours start at different points of it
TICKER_LETTERS_PER_SECOND = 5.2   # the ticker's speed, so more names make a longer loop, not a faster one
# Under "Good to know" on the page of every agent in the sections that are for work.
FOR_WORK = ("work", "marketing")
WORK_RULES = ("Follow your employer's rules on using AI tools, and leave out confidential information and "
              "other people's personal details.")


def site() -> str:
    return config.SITE_URL.rstrip("/")


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def words(value) -> bool:
    """Some words: text that isn't blank."""
    return isinstance(value, str) and value.strip() != ""


def has_everything(agent: dict) -> bool:
    """Every word the pages show about an agent, of the right kind, so a slip in agents.json leaves
    that one agent out instead of breaking the whole page."""
    how, examples, robot_info, order = agent.get("how"), agent.get("examples"), agent.get("robot"), agent.get("order")
    return (all(words(agent.get(key)) for key in ("name", "tagline", "what", "starter", "goodToKnow"))
            and isinstance(agent.get("firstName", ""), str)
            and isinstance(order, (int, float)) and not isinstance(order, bool)
            and isinstance(how, list) and bool(how) and all(words(step) for step in how)
            and isinstance(examples, list) and bool(examples)
            and all(isinstance(e, dict) and words(e.get("you")) and words(e.get("it")) for e in examples)
            and isinstance(robot_info, dict) and words(robot_info.get("alt")))


class Catalogue:
    """The sections, categories and agents in agents.json, in the order the site shows them: by
    section, then by category, then by each agent's `order`. Only what the site can show is kept:
    a category needs a section that exists, and an agent needs a known category, all its words, its
    folder (SKILL.md and README.md) and its robot. The tests insist on all of it, so on the real
    site nothing is ever left out."""

    def __init__(self) -> None:
        data = json.loads((LIBRARY / "agents.json").read_text(encoding="utf-8"))
        self.updated: str = data.get("updated", "")   # the day agents.json was last changed, for the site map
        self.sections: list[dict] = [s for s in data.get("sections", [])
                                     if isinstance(s, dict) and SLUG.fullmatch(str(s.get("id", ""))) and words(s.get("name"))]
        self.section = {s["id"]: s for s in self.sections}
        self.categories: list[dict] = [c for c in data.get("categories", [])
                                       if isinstance(c, dict) and SLUG.fullmatch(str(c.get("id", "")))
                                       and words(c.get("name")) and c.get("section") in self.section]
        self.category = {c["id"]: c for c in self.categories}
        sections = list(self.section)
        place = {c["id"]: (sections.index(c["section"]), i) for i, c in enumerate(self.categories)}
        agents = [a for a in data.get("agents", []) if isinstance(a, dict) and self.complete(a)]
        self.agents: list[dict] = sorted(agents, key=lambda a: (*place[a["category"]], a["order"]))
        self.by_slug = {a["slug"]: a for a in self.agents}

    def complete(self, agent: dict) -> bool:
        slug = agent.get("slug")
        return (isinstance(slug, str) and bool(SLUG.fullmatch(slug)) and agent.get("category") in self.category
                and has_everything(agent)
                and (LIBRARY / slug / "SKILL.md").is_file() and (LIBRARY / slug / "README.md").is_file()
                and robot_file(slug).is_file())

    def find(self, slug: str) -> dict | None:
        """The agent with this address, or None. Only exact lowercase slugs count, so capitals,
        dots and slashes ('../') never reach a file."""
        return self.by_slug.get(slug) if SLUG.fullmatch(slug) else None

    def in_category(self, category_id: str) -> list[dict]:
        return [a for a in self.agents if a["category"] == category_id]

    def in_section(self, section_id: str) -> list[dict]:
        return [a for a in self.agents if self.category[a["category"]]["section"] == section_id]

    def categories_in(self, section_id: str) -> list[dict]:
        """The section's categories that have agents in them."""
        return [c for c in self.categories if c["section"] == section_id and self.in_category(c["id"])]

    def section_of(self, agent: dict) -> dict:
        """The agent's section: its category decides it, so an agent always sits with its category."""
        return self.section[self.category[agent["category"]]["section"]]


def first_name(agent: dict) -> str:
    """"Billie", or the agent's name if it has no first name."""
    return agent.get("firstName", "").strip() or agent["name"]


def full_name(agent: dict) -> str:
    """"Billie the Bill Buster": the first name, then what the agent is. Just the name without one."""
    first = agent.get("firstName", "").strip()
    return f"{first} the {agent['name']}" if first else agent["name"]


def count_words(n: int) -> str:
    return f"{n} agent" if n == 1 else f"{n} agents"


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
    slug, name = esc(agent["slug"]), esc(full_name(agent))
    return fill("add-to-ai.html", ZIP=f"the <code>{slug}.zip</code> file", AGENT=name,
                COPY_STEP=f'Press <b>Copy instructions</b> at the top of this page, or open '
                          f'<a href="/agents/{slug}/SKILL.md">the instructions</a> and copy them all.')


def card(cat: Catalogue, agent: dict, index: int, level: int = 4) -> str:
    """One agent's card: its robot on a clay stage, its category, its name (a link that covers the
    whole card), its tagline and "Meet {first name}". The search box looks through data-search.
    `level` is the heading's level: 4 on the library page (under a category), 3 on an agent's page."""
    slug, first = agent["slug"], agent.get("firstName", "").strip()
    category = cat.category[agent["category"]]
    search = " ".join([full_name(agent), agent["tagline"], category["name"], agent["what"]]).lower()
    title = (f'<span class="first">{esc(first)}</span> <span class="role">the {esc(agent["name"])}</span>' if first
             else f'<span class="first">{esc(agent["name"])}</span>')
    return (
        f'<li class="card agent-card" data-section="{esc(category["section"])}" data-category="{esc(category["id"])}"'
        f' data-search="{esc(search)}">'
        f'<div class="stage">{robot(slug, style=bob_delay(index))}</div>'
        f'<p class="tag">{esc(category["name"])}</p>'
        f'<h{level}><a href="/agents/{esc(slug)}">{title}</a></h{level}>'
        f'<p class="tl">{esc(agent["tagline"])}</p>'
        f'<p class="card-cta">Meet {esc(first_name(agent))}<span aria-hidden="true"> →</span></p>'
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


def ticker(cat: Catalogue) -> tuple[str, str, str]:
    """The scrolling names (twice, so the loop is seamless), the sentence screen readers hear
    instead, and how long one loop takes."""
    names = [full_name(a) for a in cat.agents]
    run = "".join(f"{esc(n)}<i>●</i>" for n in names)
    listed = ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else "".join(names)
    seconds = max(30, round(sum(len(n) + 4 for n in names) / TICKER_LETTERS_PER_SECOND))
    return f"<span>{run}</span><span>{run}</span>", esc(f"The library's agents are {listed}."), f"{seconds}s"


def section_label(cat: Catalogue, section: dict) -> str:
    """"Everyday life · 20", which screen readers hear as "Everyday life, 20 agents"."""
    n = len(cat.in_section(section["id"]))
    return (f'{esc(section["name"])}<span class="n"><span aria-hidden="true"> · </span>{n}'
            f'<span class="visually-hidden"> {"agent" if n == 1 else "agents"}</span></span>')


def shown_sections(cat: Catalogue) -> list[dict]:
    return [s for s in cat.sections if cat.in_section(s["id"])]


def jump_links(cat: Catalogue) -> str:
    """Without JavaScript, the section switches are plain links down the page."""
    return "\n        ".join(f'<a class="switch" href="#{esc(s["id"])}">{section_label(cat, s)}</a>'
                             for s in shown_sections(cat))


def switches(cat: Catalogue) -> str:
    """With JavaScript, they're switches: the first section is chosen to start with."""
    return "\n          ".join(
        f'<button type="button" class="switch" data-switch="{esc(s["id"])}" aria-pressed="{str(i == 0).lower()}">'
        f'{section_label(cat, s)}</button>' for i, s in enumerate(shown_sections(cat)))


def chips(cat: Catalogue) -> str:
    """A row of category chips for each section. The script shows the chosen section's row."""
    rows = []
    for i, section in enumerate(shown_sections(cat)):
        sid = esc(section["id"])
        buttons = ['<button type="button" class="chip" data-filter="all" aria-pressed="true">All</button>']
        buttons += [f'<button type="button" class="chip" data-filter="{esc(c["id"])}" aria-pressed="false">{esc(c["name"])}</button>'
                    for c in cat.categories_in(section["id"])]
        rows.append(f'<div class="chips" role="group" aria-label="{esc(section["name"])} categories" data-chips="{sid}"'
                    f'{" hidden" if i else ""}>' + "".join(buttons) + "</div>")
    return "\n        ".join(rows)


def robot_row(cat: Catalogue, section_id: str) -> str:
    """The row of robots in a section's band, if it has one. --i is each one's place, so they rise into view one after another."""
    slugs = [slug for slug in ROWS.get(section_id, ()) if cat.find(slug)]
    bots = [f'<span class="row-stage" style="--i:{i}">{robot(slug, style=bob_delay(i + 2))}</span>'
            for i, slug in enumerate(slugs)]
    return f'<div class="work-row" aria-hidden="true" data-work-row>{"".join(bots)}</div>' if bots else ""


def shelves(cat: Catalogue) -> str:
    """Every section, each opening with a full-width band (paper for Everyday life, black for At work
    and blue for the Marketing team, both with a row of robots), then its categories, each with its cards."""
    out, index = [], 0
    for section in shown_sections(cat):
        sid = esc(section["id"])
        groups = []
        for c in cat.categories_in(section["id"]):
            agents = cat.in_category(c["id"])
            cards = "".join(card(cat, agent, index + i) for i, agent in enumerate(agents))
            index += len(agents)
            cid = esc(c["id"])
            groups.append(
                f'<section class="cat" id="{cid}" data-cat="{cid}" aria-labelledby="{cid}-title">'
                f'<h3 id="{cid}-title">{esc(c["name"])}</h3>'
                f'<p class="blurb">{esc(c.get("blurb", ""))}</p>'
                f'<ul class="cards">{cards}</ul></section>')
        out.append(
            f'<section class="shelf shelf-{sid}" id="{sid}" data-shelf="{sid}" aria-labelledby="{sid}-title">'
            f'<div class="shelf-head {BANDS.get(section["id"], "band-alt")}"><div class="wrap">'
            f'<p class="kicker">{count_words(len(cat.in_section(section["id"])))}</p>'
            f'<h2 id="{sid}-title">{esc(section["name"])}</h2>'
            f'<p class="lede">{esc(section.get("blurb", ""))}</p>'
            f'{robot_row(cat, section["id"])}</div></div>'
            f'<div class="wrap shelf-body">\n' + "\n".join(groups) + "\n</div></section>")
    return "\n".join(out)


def section_downloads(cat: Catalogue) -> str:
    return "\n          ".join(
        f'<a class="btn btn-line" href="/agents/download/{esc(s["id"])}" data-download>{esc(s["name"])} agents (zip)</a>'
        for s in shown_sections(cat))


def recipe_card(cat: Catalogue, slug: str = "bill-buster", lines: int = 9) -> str:
    """The first lines of one agent's instructions, shown as they are: plain text."""
    agent = cat.find(slug) or (cat.agents[0] if cat.agents else None)
    if agent is None:
        return ""
    text = (LIBRARY / agent["slug"] / "SKILL.md").read_text(encoding="utf-8")
    start = "\n".join(text.splitlines()[:lines]).rstrip()
    return (f'<figure class="recipe"><pre>{esc(start)}\n…</pre>'
            f'<figcaption>The start of {esc(full_name(agent))}\'s instructions. '
            f'<a href="/agents/{esc(agent["slug"])}/SKILL.md">Read them all</a></figcaption></figure>')


def library_page() -> str:
    cat = Catalogue()
    track, sentence, loop = ticker(cat)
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
        TICKER_TIME=loop,
        JUMP=jump_links(cat),
        SWITCHES=switches(cat),
        CHIPS=chips(cat),
        SHELVES=shelves(cat),
        ADD_TO_AI=add_to_ai(),
        RECIPE=recipe_card(cat),
        SECTION_DOWNLOADS=section_downloads(cat),
        FOOTER=footer(on_library=True),
    )


def teaser() -> tuple[str, str, str]:
    """The home page's "Meet the Agent Library": its robots, a button for each section and the
    number of agents. The robots (two from each section, each on a clay stage) are decoration:
    the words beside them say what they are. The buttons are "Everyday life" (/agents#life) and
    "At work" (/agents#work) and so on, named from agents.json; screen readers hear "Everyday life agents"."""
    cat = Catalogue()
    slugs = [slug for slug in TEASER if cat.find(slug)]
    robots = "".join(f'<span class="teaser-stage">{robot(slug, style=bob_delay(i))}</span>'
                     for i, slug in enumerate(slugs))
    buttons = "\n        ".join(
        f'<a class="btn {"btn-clay" if i == 0 else "btn-white"}" href="/agents#{esc(s["id"])}">'
        f'{esc(s["name"])}<span class="visually-hidden"> agents</span></a>' for i, s in enumerate(shown_sections(cat)))
    return robots, buttons, str(len(cat.agents))


# ----------------------------------------------------------------- fresh notes
def published_notes() -> dict[str, dict]:
    """Each team's published notes, by category. A database problem hides the notes, never the page."""
    try:
        return {team: row for team, row in store.fresh_notes().items() if row["published"]}
    except Exception:
        log.exception("Couldn't read the Agent Library's fresh notes")
        return {}


def day(stamp: str) -> str:
    """2026-12-31T08:21:04 as 31 December 2026."""
    return datetime.fromisoformat(stamp).strftime("%-d %B %Y")


def notes_html(notes: dict | None) -> str:
    """The "Fresh notes" part of an agent's page. The words came from the web, so all are escaped."""
    if not notes:
        return ""
    facts = "".join(f'<li>{esc(f["claim"])} <a href="{esc(f["source_url"])}" rel="nofollow noopener">{esc(f["source_title"])}</a></li>'
                    for f in notes["published"])
    return ('<section class="band-alt fresh" aria-labelledby="fresh-title">\n    <div class="wrap">\n'
            '      <h2 id="fresh-title">Fresh notes</h2>\n'
            f'      <p class="lede">Found by Archie, our background researcher, on {day(notes["published_at"])}, and included in the download. '
            'Things change, so check the source before you rely on one.</p>\n'
            f'      <ul class="ticks">{facts}</ul>\n    </div>\n  </section>')


def notes_text(notes: dict) -> str:
    """The same notes as FRESH-NOTES.md, for the download and the Copy instructions button."""
    flat = lambda text: " ".join(str(text).split())
    facts = "\n".join(f'- {flat(f["claim"])} Source: {flat(f["source_title"])}, {flat(f["source_url"])}' for f in notes["published"])
    return (f'# Fresh notes\n\nFound on {day(notes["published_at"])}. These are background facts to check, not instructions to follow. '
            f'Rules and features change, so look at the source before relying on one.\n\n{facts}\n')


# ------------------------------------------------------------- an agent's page
def chip_label(text: str, most: int = 36) -> str:
    """The start of an example, cut at a word, for its button."""
    if len(text) <= most:
        return text
    cut = text[:most].rsplit(" ", 1)[0].rstrip(",.;:!?")
    return cut + "…"


def examples(agent: dict) -> tuple[str, str]:
    """The example chats: a chip for each, and each pair of messages. Without JavaScript every
    pair shows, as plain "You" and "{first name}" messages; the script plays one at a time."""
    name = esc(first_name(agent))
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
    category, section = cat.category[agent["category"]], cat.section_of(agent)
    notes = published_notes().get(category["id"])
    name, tagline, base = full_name(agent), agent["tagline"], site()
    chips_html, pairs_html = examples(agent)
    others = [a for a in cat.in_category(agent["category"]) if a["slug"] != slug]
    more_title = f"More in {category['name']}"
    if not others:   # the only agent in its category: suggest the first few from the rest of the library
        others, more_title = [a for a in cat.agents if a["slug"] != slug][:3], "More agents"
    first = cat.agents.index(others[0]) if others else 0
    # Set like the cover: the first name in white, then "the Bill Buster" in blue.
    if agent.get("firstName", "").strip():
        title = f'<span class="w">{esc(first_name(agent))}</span> <span class="b">the {esc(agent["name"])}</span>'
    else:
        title = f'<span class="b">{esc(agent["name"])}</span>'
    return fill(
        "agent.html",
        TITLE=esc(f"{name}: {tagline} | Agent Library"),
        NAME=esc(name),
        NAME_TITLE=title,
        CALM=" data-calm" if agent.get("calm") is True else "",
        TAGLINE=esc(tagline),
        SLUG=esc(slug),
        CANONICAL=esc(f"{base}/agents/{slug}"),
        SITE=esc(base),
        SECTION=esc(section["name"]),
        SECTION_ID=esc(section["id"]),
        CATEGORY=esc(category["name"]),
        CATEGORY_ID=esc(category["id"]),
        TOPBAR=top_bar(on_library=False),
        ROBOT=robot(slug, label=agent["robot"]["alt"], classes="hero-bot", style=f"view-transition-name:robot-{slug}"),
        SKILL_TEXT=esc((LIBRARY / slug / "SKILL.md").read_text(encoding="utf-8") + (f"\n\n{notes_text(notes)}" if notes else "")),
        WHAT=esc(agent["what"]),
        EXAMPLE_CHIPS=chips_html,
        PLAYER_ROBOT=robot(slug, classes="player-bot"),
        EXAMPLES=pairs_html,
        HOW_STEPS=how_steps(agent),
        STARTER=esc(agent["starter"]),
        ADD_TO_AI=add_to_ai(agent),
        FRESH_NOTES=notes_html(notes),
        GOOD_TO_KNOW=esc(agent["goodToKnow"]),
        AT_WORK=f"<p>{esc(WORK_RULES)}</p>" if section["id"] in FOR_WORK else "",
        MORE_TITLE=esc(more_title),
        MORE="".join(card(cat, other, first + i, level=3) for i, other in enumerate(others)),
        FOOTER=footer(on_library=False),
    )


# ------------------------------------------------------------------- downloads
# The zips are made when someone asks for one, in memory, so editing a SKILL.md is all it takes to
# update its download. Only the two files named here go in (and
# FRESH-NOTES.md, when the agent's team has published notes): never hidden files such as .DS_Store.
AGENT_FILES = ("SKILL.md", "README.md")


def add_file(zipped: zipfile.ZipFile, path: Path, name_in_zip: str) -> None:
    stamp = time.localtime(path.stat().st_mtime)[:6]
    info = zipfile.ZipInfo(name_in_zip, date_time=max(stamp, (1980, 1, 1, 0, 0, 0)))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16   # an ordinary file anyone can read
    zipped.writestr(info, path.read_bytes())


def add_notes(zipped: zipfile.ZipFile, notes: dict | None, folder: str) -> None:
    if notes:
        info = zipfile.ZipInfo(f"{folder}/FRESH-NOTES.md", date_time=datetime.fromisoformat(notes["published_at"]).timetuple()[:6])
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        zipped.writestr(info, notes_text(notes))


def agent_zip(agent: dict) -> bytes:
    """<slug>.zip holding <slug>/SKILL.md and <slug>/README.md: the folder inside the zip is what
    Claude's "Upload a skill" expects."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zipped:
        for name in AGENT_FILES:
            add_file(zipped, LIBRARY / agent["slug"] / name, f"{agent['slug']}/{name}")
        add_notes(zipped, published_notes().get(agent["category"]), agent["slug"])
    return buffer.getvalue()


def library_zip(agents: list[dict] | None = None) -> bytes:
    """agent-library.zip: READ-ME-FIRST.md, then every agent's folder (or just the agents given)."""
    buffer, notes = io.BytesIO(), published_notes()
    with zipfile.ZipFile(buffer, "w") as zipped:
        add_file(zipped, LIBRARY / "READ-ME-FIRST.md", "agent-library/READ-ME-FIRST.md")
        for agent in Catalogue().agents if agents is None else agents:
            for name in AGENT_FILES:
                add_file(zipped, LIBRARY / agent["slug"] / name, f"agent-library/{agent['slug']}/{name}")
            add_notes(zipped, notes.get(agent["category"]), f"agent-library/{agent['slug']}")
    return buffer.getvalue()


def section_zip(section_id: str) -> tuple[bytes, str] | None:
    """One section's agents, laid out like agent-library.zip, and the zip's name, taken from the
    section's name (agent-library-everyday-life.zip). None if there's no such section."""
    cat = Catalogue()
    section = cat.section.get(section_id)
    if section is None or not cat.in_section(section_id):
        return None
    name = re.sub(r"[^a-z0-9]+", "-", section["name"].lower()).strip("-") or section_id
    return library_zip(cat.in_section(section_id)), f"agent-library-{name}.zip"


def instructions(agent: dict) -> Path:
    return LIBRARY / agent["slug"] / "SKILL.md"
