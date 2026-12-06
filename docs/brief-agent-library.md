# Brief: the Agent Library

I'm adding a free **Agent Library** to the Building Scout website: 60 ready-made AI helpers in
two sections. **Everyday life** (20 agents) covers money, home, food, family admin, travel and
learning. **At work** (40 agents) gives people an expert colleague for their job: product
manager, scrum master, project manager, UX designer, office administrator, HR advisor,
recruiter, marketing manager, bookkeeper and many more. Visitors browse them, read in plain English what each one does, and download one to use in
Claude, or copy it into any other AI chat. Every agent is a *skill*, the format Chapter 11
("Teaching Claude your recipes") teaches, so the library also shows off what the book teaches.

Every agent has **its own robot from the book's cover, dressed for its job and animated**:
Home Fix Helper wears a hard hat and taps a hammer, Fridge Raider flips an egg under a chef's
hat, the Scrum Master's sticky note slides across a kanban board, and the Spreadsheet Wizard
lights up cells with a magic wand. I want the library to be **the most animated,
playful part of the site**, while staying fast, accessible and readable without JavaScript.

The agents, their wording and their robots are already written and in the project. Your job
is the pages, the downloads, the animation and the tests.

---

## 0. How to work

1. Read `CLAUDE.md`, `docs/website.md`, `scout/server.py`, `scout/static/site/index.html` and
   the existing tests first. Every rule in `CLAUDE.md` still applies.
2. **Stop and give me a plan in plain English. Don't change any file until I say OK.**
   The plan must include:
   - The files you'll add or change, and what each one is for.
   - **Every place where this brief doesn't match the code.** I wrote it without the code in
     front of me, so the code is right. Tell me what you'll do instead.
   - How the new pages will share the home page's design (colours, Outfit, buttons, top bar,
     footer) **without changing how the home page looks**.
   - How the pages get their words from `scout/library/agents.json` so that they read fully
     without JavaScript and link previews show real text. I expect the server to fill an HTML
     template with escaped values, the way `fill_page` already works. Tell me if you'd do
     it differently.
   - The animation plan from Stage 4: each moving part, what it looks like with reduced
     motion switched on, and the page-weight budget.
   - Any new package, and why. I'd rather have none: Python's own `json` and `zipfile` cover
     the downloads.
3. Build in the stages below, in order. Run the whole test suite at the end of each stage.
   Don't start the next stage while tests are failing.
4. **Never call the Claude API or deploy anything.** None of these pages ever call Claude.

**Out of scope:** accounts, sign-up for downloads, payments, ratings or reviews, uploads by
visitors, analytics or counting downloads, cookies, any framework or build step, any
third-party request (web fonts, CDNs, animation libraries), and changes to how Scout researches.
**Don't rewrite the agents' wording.** If you spot a mistake in one, tell me.

On the site, call them **agents**. Say once, in the "What is an agent?" section, that Claude
calls them *skills*.

---

## What's already in the project

| File | What it is |
|---|---|
| `scout/library/agents.json` | Everything the site shows, in order: 2 `sections` (`life` and `work`, each with id, name and blurb), 12 `categories` (id, section, name, blurb) and 60 `agents`. Each agent has `slug`, `name`, `section`, `category`, `order`, `tagline`, `what` (what it does), `how` (4 steps), `examples` (pairs of `you` and `it`), `starter` (a first message to try), `goodToKnow`, `skillDescription`, `robot` (`file` and `alt` text) and `files`. |
| `scout/library/<slug>/SKILL.md` | The agent itself, in the Agent Skills format: front matter with `name` (always the same as the folder name) and `description`, then the instructions. Agents in the *At work* section also remind people to follow their employer's rules on using AI. |
| `scout/library/<slug>/README.md` | The plain-English guide that goes in each download. |
| `scout/library/robots/<slug>.svg` | The agent's robot, 240 × 240. The colours are written into the file, so it looks right even with no CSS. Each one is marked `aria-hidden="true"`. |
| `scout/library/robots.css` | How the robots move. Every movement sits inside a `@media (prefers-reduced-motion: no-preference)` block, so without it the robots stand still, fully drawn. |
| `scout/library/READ-ME-FIRST.md` | The first file in the "download all" zip. |
| `docs/agent-library-preview.html` | A one-file sketch of the look I like: the hero with the robot parade on the cover's wires, the ticker, the two sections (a paper band for *Everyday life*, a black band with a row of robots for *At work*), and cards with each robot on a clay stage. Open it in a browser. It's a visual reference, not a page to ship: build the real pages from this brief. |

**How the robots are put together** (so you can animate them further):

- `.r-bot` is the whole robot. It bobs. Set `--r-delay` on each robot (for example
  `style="--r-delay:-1.2s"`) so neighbours don't bob in step.
- `.r-eyes` wraps the eyes. Move it a few pixels with a `transform` to make the eyes follow the
  pointer, like the big blue robot on the home page. `.r-blink` blinks.
- `.r-arms` are the two side lines (the robot's arms). `.r-ping` is the pulse on the antenna.
- Anything with an `a-…` class is a prop with its own movement (`a-tap`, `a-steam`,
  `a-drop` and so on).
- Adding the class `is-happy` to the `<svg>` makes the robot do a happy jump.
- Never type the number of agents into a page, a button or a test. Always count from
  `agents.json`, so adding an agent never leaves a wrong number behind.
- The colours are the cover's (clay `#da7757`, Scout blue `#1d3a9c`, robot blue `#2e5bd8`,
  black `#141414`) plus one warm yellow, `#f4b942`, for hats, coins and confetti.

---

## Stage 1: The library page, at `/agents`

Same family as the home page: Outfit, the clay, blue and black bands, the thick black
outlines with offset shadows, and the pill-shaped buttons. Put robots on a clay "stage" (a
circle or rounded panel) so they read well on paper backgrounds and in dark mode.

**Sections, in this order:**

1. **Top bar:** the same as the home page, with an **Agents** link added and marked
   `aria-current="page"`.
2. **Hero (clay band):**
   - Kicker: *"Free · {number} agents · no sign-up"*, counted from `agents.json`.
   - `<h1>`: **Agent Library**, set like the home page's title ("Agent" in white,
     "Library" in Scout blue).
   - Subtitle: *"Ready-made AI helpers for everyday life, and for work."*
   - Line: *"Download one, add it to Claude or paste it into any AI chat, and it's ready in
     two minutes."*
   - Buttons: **Browse the agents** (`#browse`) and **How to use them** (`#how-to`).
   - Artwork: the robot parade (see Stage 4).
3. **Ticker:** reuse the home page's ticker, scrolling the agent names, with the same hidden
   sentence for screen readers.
4. **Browse (`#browse`):**
   - Two sections, each opening with a full-width band: **Everyday life** on a paper band, and
     **At work** on a black band with a row of bobbing work robots. Each band has the section
     name as an `<h2>`, how many agents it holds, and its blurb.
   - Inside each section, the agents are grouped by category: an `<h3>` and the category's
     blurb, then a grid of cards.
   - Above them: two big section switches (*"Everyday life · 20"* and *"At work · 40"*, counted
     from the data), category chips for the chosen section (**All** plus its categories, using
     `aria-pressed`), a search box (*"Find an agent, e.g. bills, CV, scrum, packing"*) that
     searches both sections, and a count that's announced politely (*"Showing 40 agents"*).
     Search matches the name, tagline, category and the words in `what`. If nothing matches:
     *"No agents match that. Try 'money', 'meeting' or 'letter'."*
   - People should be able to link straight to a section (`/agents#work`) or a category
     (`/agents#people`).
   - **Each card:** the robot on its stage, the category as a small tag, the name as an `<h4>`
     link to `/agents/<slug>` that covers the whole card (like the existing `.card`), the
     tagline, and *"Meet {name} →"*.
   - Without JavaScript, both sections, every category and every card show, and the switches,
     chips and search are hidden. The section switches can still work as plain links to
     `#life` and `#work`.
5. **How to use them (`#how-to`, black band):** three numbered steps, each with a small
   animation: *Pick an agent*, *Download it (or copy the instructions)*, *Add it to your AI*.
   Then two panels side by side, with the same steps as the agents' `README.md` files:
   - **In Claude:** switch on *Code execution and file creation* (Settings → Capabilities;
     it may be called *Create and edit files*), then Customize → Skills → **+** → *Create
     skill* → *Upload a skill*, and choose the zip. Don't unzip it first.
   - **In ChatGPT, Gemini, Copilot or any other AI chat:** copy the instructions, paste them
     as the first message of a new chat, then say what you need. To keep it handy, paste it
     into a custom GPT, a Gem or a project's instructions.
   - A small note: *"Menus change from time to time. If a step looks different, search your
     app's help for 'skills' or 'custom instructions'."*
6. **What is an agent? (paper band):** *"Each agent is a set of instructions, like a recipe
   card, that turns a general AI assistant into a specialist. They're plain text, so you can
   open one and read exactly what it tells the AI to do. Claude calls them skills. Chapter 11
   of Building Scout shows you how to write your own."* Link *"Get the book free"* to `/#free`.
7. **Download all:** three buttons: **Download all {number} (zip)** to `/agents/download-all`,
   **Everyday life agents (zip)** to `/agents/download/life`, and **At work agents (zip)** to
   `/agents/download/work`. Add a note: *"Claude needs one zip per agent, so use each agent's
   own download for Claude."*
8. **Good to know:** a short list.
   - AI can make mistakes, so check anything important.
   - This is general help, not professional financial, legal or medical advice.
   - Don't paste passwords, PINs or full bank details into any AI chat.
   - The agents are plain text files. They don't collect or send anything.
   - They're free to use, share and change.
   - At work, follow your employer's rules on using AI tools, and leave out confidential
     information and other people's personal details.
9. **Footer:** the same as the home page, plus an **Agent Library** link.

---

## Stage 2: An agent's page, at `/agents/<slug>`

**Sections, in this order:**

1. **Top bar.**
2. **Hero (clay band):** a breadcrumb (*Agent Library › At work › People & leadership*), the `<h1>` (the
   agent's name), the tagline, and:
   - **Download for Claude (zip)**: a black button to `/agents/<slug>/download`.
   - **Copy instructions**: a white button that copies the text of `SKILL.md`, changes to
     *"Copied!"* for 2 seconds and announces it to screen readers. It only appears when
     JavaScript is on.
   - A text link: **Read the instructions**, to `/agents/<slug>/SKILL.md`.
   - The robot, large, with its eyes following the pointer. Here the robot means something,
     so give it `role="img"` and the `alt` text from `agents.json`.
3. **What it does:** `what`, as a large opening paragraph.
4. **Watch it work (black band):** like *Watch Scout think* on the home page. Chips pick one
   of the agent's `examples`. Press **Play** (or scroll it into view the first time) and the
   *You* message types itself in, the robot "thinks" (three dots, and its prop moves faster),
   then the agent's reply slides in. Label it *"An illustration of the kind of help you'll
   get."* It never calls an AI. Without JavaScript, the examples are listed as plain
   You / {Name} pairs. With reduced motion, show the finished conversation straight away.
5. **How it works:** the 4 `how` steps as numbered cards, joined by a dotted wire like the
   cover's.
6. **Try this first:** the `starter` in a speech bubble, with a **Copy** button.
7. **Add it to your AI:** the same two panels as the library page, with this agent's name and
   zip filled in.
8. **Good to know:** `goodToKnow`, then *"AI can make mistakes, so check anything important.
   This is general help, not professional advice."* For agents in the *At work* section, add:
   *"Follow your employer's rules on using AI tools, and leave out confidential information and
   other people's personal details."*
9. **More in {category}:** the category's other agents as cards, then **← All agents**.
10. **Footer.**

**Link previews:** `<title>` is *"{name}: {tagline} | Agent Library"*. The meta description
and `og:description` are the tagline. `og:title`, `og:url` and `og:image` (the existing
`og-image.jpg` for now) are filled in on the server, in the raw HTML.

**Unknown agents:** any slug not in `agents.json`, or without its folder, gets the friendly 404
page. That includes capital letters, `../` and encoded tricks like `%2e%2e`.

---

## Stage 3: Downloads

- `GET /agents/<slug>/download` makes a zip **on request, in memory**, holding exactly
  `<slug>/SKILL.md` and `<slug>/README.md`. The folder must be inside the zip, because that's
  what Claude's upload expects. Name it `<slug>.zip`, send it as `application/zip` with
  `Content-Disposition: attachment`, and never include hidden files (`.DS_Store`) or robots.
- `GET /agents/<slug>/SKILL.md` sends the instructions as `text/plain; charset=utf-8`, to
  read in the browser.
- `GET /agents/download-all` sends `agent-library.zip`: `agent-library/READ-ME-FIRST.md`
  plus every agent's folder (`SKILL.md` and `README.md` only).
- `GET /agents/download/life` and `GET /agents/download/work` send
  `agent-library-everyday-life.zip` and `agent-library-at-work.zip`, laid out the same way
  but holding only that section's agents. Any other section name gets the 404 page.
- Serve `robots.css` (and the robot files, if you don't inline them) from `/agents/…`. Say in
  the plan whether you'll inline the robots or link to them.
- Send `Cache-Control: no-cache`, as the site images do, so an edited agent shows up at once.
- Don't commit any zip files. Because the zips are made on request, editing a `SKILL.md` is
  all it takes to update a download.
- Mind the route order: `/agents/download-all`, `/agents/download/<section>` and
  `/agents/robots.css` must not be mistaken for agents.
- Turn on compression with Starlette's built-in `GZipMiddleware` (it comes with FastAPI, so
  no new package). The robots are text and shrink to about a quarter of their size.

---

## Stage 4: Make it come alive

This is where I want you to be creative. Here are the ideas I'd like; if you have better
ones, put them in the plan.

**Rules first:**
- Everything that moves is decoration. Nothing moves in a way that blocks reading or clicking.
- With `prefers-reduced-motion: reduce`, everything is still and finished: robots standing,
  wires drawn, text fully shown.
- CSS first; JavaScript only where it's needed. No animation libraries. Keep the library's
  own JavaScript under about 15 KB.
- Pause animations that are off screen (an `IntersectionObserver` that adds a class setting
  `animation-play-state: paused`), so phones don't waste battery.
- Nothing flashes more than three times a second.

**The ideas:**
1. **Robot parade (library hero).** One robot from each category (Bill Buster, Home Fix
   Helper, Fridge Raider, Interview Coach, Party Planner and Trip Planner) stands on the
   cover's branching wires. The wires draw themselves in when the page loads, as on the home
   page, pulses run along them, and each robot bobs at its own time. The front robot's eyes
   follow the pointer. On phones, show three. The preview file shows the layout: two
   staggered rows, with each wire rising through a gap so it never crosses a robot.
   **The At work band** gets its own row of bobbing work robots (Product Manager, Scrum
   Master, UX Designer, Spreadsheet Wizard, Team Leader Coach, Social Media Manager and Trades
   Office Manager), each rising into place one after another as the band scrolls into view.
2. **Cards come in to say hello.** As the grid scrolls into view, cards fade and rise in, a
   little apart. On hover or keyboard focus, the card's robot hops (`is-happy`) and its arms
   give a little wave.
3. **Filtering feels physical.** When a chip is chosen, the cards that stay slide into their
   new places (View Transitions where the browser has them, otherwise a simple fade), and
   their robots wave.
4. **The robot travels with you.** When a card is clicked, its robot grows into the agent
   page's big robot, using cross-document View Transitions
   (`@view-transition { navigation: auto; }` plus a matching `view-transition-name` such as
   `robot-bill-buster`). Browsers without it simply open the page as normal.
5. **Download celebration.** On **Download**, the robot jumps (`is-happy`), a quick burst of
   confetti in the cover's colours comes out of the button (under a second), and the button
   reads *"Downloading…"* then *"Downloaded ✓"*. Never delay or block the download itself.
6. **Copy buttons:** *"Copied!"* plus a happy jump.
7. **Watch it work:** the typing, thinking dots and sliding reply from Stage 2.
8. **How it works:** the dotted wire between the step cards marches, and each step lights
   up in turn as it scrolls into view.
9. **Home page teaser:** see Stage 5.

**Page weight:** the 60 robot files add up to about 165 KB (under 20 KB compressed). Keep
the library page under 450 KB, and under 130 KB once compressed, and each agent page under
120 KB, not counting the fonts the site already loads. If the library page goes over, inline
the robots for the cards that are on screen first and fill in the rest as the visitor scrolls,
but every card must still show its agent's name and link without JavaScript.

---

## Stage 5: Link it into the site

- **Home page top bar:** add **Agents** (`/agents`). Like the other text links it hides on
  small screens, so make sure phones can reach the library from the home page section below
  and from the footer.
- **Home page section:** after *See what Scout writes*, add a black band, *"Meet the Agent
  Library"*: one line (*"{number} free AI helpers for everyday life and for work, each with its
  own robot."*), a row of bobbing robots (three from each section), and two buttons,
  **Everyday life** (`/agents#life`) and **At work** (`/agents#work`).
  Leave the rest of the home page exactly as it is, and keep its existing tests passing.
- **Footer on every page:** add **Agent Library**.
- **Privacy note:** add one line saying the Agent Library doesn't store anything about
  visitors or downloads.
- **`docs/agent-library.md`:** a plain-English guide to adding or changing an agent:
  copy an existing folder in `scout/library/`, rename it (lowercase words joined by hyphens),
  change the `name` in `SKILL.md` to match, edit the words, add an entry to `agents.json`,
  give it a robot (copy the closest robot file and ask Claude Code to change the costume,
  in the same style), then run the tests.
- **README:** add the new addresses to the table at the top.

---

## Must work (every page in the library)

- On phones (375px wide, with no sideways scrolling) and in dark mode
  (`prefers-color-scheme`).
- With assistive technology: one `<h1>`, headings in order, a "skip to content" link, robots
  hidden from screen readers wherever the agent's name sits next to them, WCAG AA contrast in
  light and dark, a visible keyboard focus, every control reachable with Tab, and nothing
  that only works with a mouse.
- **Without JavaScript**, every agent, every word and every download works. Filters, search,
  copy buttons and the *Watch it work* player are extras.
- No third-party requests of any kind.

---

## Stage 6: Tests

Write these alongside each stage, not afterwards. Use the fake client. There must be no real
API calls in any test. Cover at least:

- `/agents` returns 200 and contains, in the raw HTML, every agent's name, every category
  name and both section names.
- No number of agents is typed into a page: the numbers shown match a count of
  `agents.json` (test by adding a fake agent and checking the numbers change).
- Every agent in `agents.json` has a page that returns 200, with its name in the `<h1>` and
  its tagline in the meta description and `og:description`.
- Unknown slugs, capitals, `../` and `%2e%2e` give the 404 page.
- Each download is a real zip named `<slug>.zip` holding exactly `<slug>/SKILL.md` and
  `<slug>/README.md`, matching the files on disk.
- The "download all" zip holds `READ-ME-FIRST.md` and every agent's two files, and nothing
  else. Each section zip holds `READ-ME-FIRST.md` and only that section's agents. An unknown
  section gives the 404 page.
- `/agents/<slug>/SKILL.md` is served as plain text and matches the file.
- **Every agent follows the Agent Skills rules:** `SKILL.md` starts with front matter; `name`
  equals the folder name, uses only lowercase letters, numbers and single hyphens, is at most
  64 characters, and doesn't contain "claude" or "anthropic"; `description` is 1 to 1,024
  characters with no `<` or `>`; and the file is under 500 lines.
- `agents.json` and the folders agree both ways: no folder without an entry, and no entry
  without a folder or a robot. Slugs are unique, every category exists and belongs to a
  section that exists, each agent's `section` matches its category's, and every agent has at
  least two examples and a starter.
- Every agent in the *At work* section has the employer AI-rules line in its `SKILL.md`, and
  its page shows the extra "Good to know" line.
- Every robot file is marked `aria-hidden="true"`, and every `animation` in `robots.css`
  sits inside a `prefers-reduced-motion: no-preference` block.
- Words from `agents.json` are escaped: a test agent named `<script>alert(1)</script>` shows
  as text, not as a script.
- No library page touches the Claude client (use the `NoClaudeAllowed` pattern from
  `tests/test_site.py`).
- The home page links to `/agents`, and every existing test still passes unchanged.

---

## When you're finished

1. Run the full test suite and show me the summary.
2. If a headless browser is available, check `/agents` (both sections) and four agent pages
   (two from each section) at phone width and desktop width, in light and dark mode, with
   reduced motion on and off, and tab through each page with the keyboard. Download one zip and check what's inside. Fix anything broken.
3. Use the **code-reviewer** subagent on all the changes. Fix what it finds, or tell me why
   you didn't.
4. Explain to me in plain English:
   - **How to try it locally:** the exact commands, the addresses to open, and what to click.
   - **How to add a new agent:** the steps from `docs/agent-library.md`.
   - **What I still need to do:** upload one downloaded zip into my own Claude to check the
     steps still match Claude's menus, and deploy.
