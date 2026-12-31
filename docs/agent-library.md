# The Agent Library

The Agent Library is the website's collection of free, ready-made AI helpers, at `/agents`. Each
agent is a set of instructions (an Agent Skill) that turns a general AI assistant into a specialist
with a first name, like Billie the Bill Buster or Saskia the Scrum Master. Visitors can read about
each one, watch an illustration of it working, and download it to add to Claude, or copy its
instructions into any other AI chat.

The library has three **sections**, each split into **categories**:

- **Everyday life** (`/agents#life`): money, home, food, family admin, travel and learning.
- **At work** (`/agents#work`): expert colleagues for your job, from product managers and scrum
  masters to bookkeepers and recruiters.
- **Marketing team** (`/agents#marketing`): ten small teams of five specialists, such as Google Ads,
  SEO and Email & Lifecycle. Each agent can hand its work to the next one in its team.

None of the library's pages ever call Claude, so they cost nothing to run. They store nothing about
visitors, set no cookies and never load Google Tag Manager. The download zips are made on the spot
when someone presses a download button, so an edit to an agent shows up in its download straight
away.

## Where everything lives

| File | What it is |
|---|---|
| `scout/library/<agent>/SKILL.md` | The agent itself: the instructions the AI follows. It's what goes into Claude, and what the **Copy instructions** button copies. |
| `scout/library/<agent>/README.md` | The plain-English guide that goes in the agent's download. |
| `scout/library/agents.json` | Every word the website shows: the sections, their categories, and each agent's name, first name, tagline, examples and so on. |
| `scout/library/robots/<agent>.svg` | The agent's robot. |
| `scout/library/robots.css` | How the robots move: bobbing, blinking, waving. Visitors who ask for less motion see them still. |
| `scout/library/READ-ME-FIRST.md` | The note at the top of the **Download all** zip and the section zips, listing every agent. |
| `scout/library/research.json` | What Archie, the background researcher, looks up for each marketing team. |
| `scout/sourcing.py` | Archie himself (see [Archie](#archie-the-background-researcher) below). |
| `scout/library.py` | The code that builds the pages and the zips from the files above. |
| `scout/static/library/` | The pages' templates (`library.html`, `agent.html` and the shared parts), their styles (`library.css`) and their script (`library.js`). |

`<agent>` is the agent's short name, such as `bill-buster`. It's the name of the agent's folder and
the end of its web address: Billie the Bill Buster's page is `/agents/bill-buster`.

## Change an agent's words

- **The words on the website** are in `scout/library/agents.json`.
- **What the agent does when someone uses it** is in its `SKILL.md`.
- **The guide in its download** is its `README.md`.

Save the file and the website shows the change straight away, without restarting anything. If you
change the `description` at the top of `SKILL.md`, copy the new wording into the agent's
`skillDescription` in `agents.json` as well; the tests check that they match. Then change `updated`
near the top of `agents.json` to today's date, so search engines know to look again.

**To change an agent's first name,** change it in three places together: `firstName` in
`agents.json`, the first line of its `README.md` (`# Billie the Bill Buster`), and the line near
the top of its `SKILL.md` that tells the AI its name. The tests check that all three match.

## Add a new agent

1. **Choose its short name:** lowercase words joined by hyphens, such as `garden-helper`. Use only
   the letters a to z, numbers and single hyphens. No capitals or spaces, at most 64 characters,
   and not the words "claude" or "anthropic".
2. **Choose its first name:** one word starting with a capital letter, with no spaces, hyphens or
   apostrophes, such as `Rowan`, and not used by another agent. Its full name is its first name,
   then "the", then what it is: *Rowan the Garden Helper*.
3. **Copy the folder of the agent most like it** in `scout/library/`, from the same section, and
   rename the copy to the new short name.
4. **Edit the copy's `SKILL.md`.** In the lines between the `---` marks at the top:
   - change `name:` to the new short name, spelled exactly the same as the folder;
   - change `description:` to a sentence or two saying what the agent does and when to use it
     (at most 1,024 characters, without the `<` or `>` signs). Claude reads it to decide when to
     use the agent.

   Then rewrite the instructions below the `---` marks. Keep the line near the top that gives the
   agent its name, changed to the new one:

   > Your name is Rowan. When you first reply, introduce yourself as Rowan the Garden Helper.

   **For an At work or Marketing team agent,** also keep the line that reminds people to follow their employer's
   rules on using AI tools (the tests check that every one of them has it). Keep the file under
   500 lines.
5. **Edit the copy's `README.md`** to describe the new agent. Its first line is the full name, such
   as `# Rowan the Garden Helper`; then what it does, the examples and the first message to try.
   The "How to add it to your AI" steps stay the same, apart from the agent's name and its zip's
   name.
6. **Add it to `scout/library/agents.json`.** Copy another agent's entry, everything from its `{`
   to its matching `}`, paste it after the last agent's entry (with a comma between the two), and
   change every part:

   | Part | What it is |
   |---|---|
   | `slug` | The short name from step 1. |
   | `name` | What it is, such as `Garden Helper`. The website puts the first name in front. |
   | `firstName` | The first name from step 2, such as `Rowan`. |
   | `section` | `life` for Everyday life, `work` for At work, or `marketing` for Marketing team. It must be the section its category is in. |
   | `category` | One of the categories in that section (listed below). |
   | `order` | Its place in the list: one more than the highest number already used. |
   | `tagline` | One line under its name. Search engines and link previews show it too. |
   | `what` | The paragraph under **What it does**. |
   | `how` | Exactly four short steps, for **How it works**. |
   | `examples` | At least two, for **Watch it work**. Each has `you` (what a person types) and `it` (what the agent does). |
   | `starter` | The message under **Try this first**. |
   | `goodToKnow` | Its limits, and anything to be careful about. |
   | `skillDescription` | The same wording as the `description` in its `SKILL.md`. |
   | `robot` | `file` is `robots/` plus the short name plus `.svg`. `alt` is a sentence describing the robot, for people who can't see it. |
   | `files` | The short name plus `/SKILL.md`, and the short name plus `/README.md`. |
   | `calm` | Leave it out for most agents. Add `"calm": true` for one that helps with something sad or worrying (see below). |

   The categories, by section (the full list, with their names, is near the top of `agents.json`):
   - **Everyday life:** `money`, `home`, `food-health`, `life-admin`, `paperwork`, `travel-learning`
   - **At work:** `product-projects`, `design-content`, `admin-ops`, `people`, `marketing-sales`,
     `business`, `career`
   - **Marketing team:** `paid-ads`, `google-ads`, `meta-ads`, `seo`, `aeo`, `geo`, `shopify`,
     `content-social`, `email-lifecycle`, `analytics-reporting`

   Then change `updated` near the top of the file to today's date.
7. **Give it a robot.** Copy the robot in `scout/library/robots/` that's closest to the costume you
   have in mind, and rename the copy to the short name plus `.svg` (such as `garden-helper.svg`).
   Then ask Claude Code something like: *"Change the costume on
   `scout/library/robots/garden-helper.svg` to a gardener's sun hat, holding a trowel, in the same
   style as the other robots."* Claude Code knows to keep the parts that make robots move, and to
   keep each robot hidden from screen readers (the agent's name beside it says who it is).
8. **List it in `scout/library/READ-ME-FIRST.md`,** under its section and category, in the same
   style as the others (its full name in bold, its folder, then its tagline), and change the number
   in "The full library has … agents" to the new total.
9. **Run the tests:**
   ```bash
   python -m pytest -q
   ```
   If one fails, its message says what's wrong, such as "the name must match the folder's name".
   A slip in `agents.json`, such as a missing comma, stops the library's pages working until it's
   fixed (the rest of the website carries on), so always run the tests before you deploy.
10. **Look at it.** Run Scout (see the README) and open
    `http://127.0.0.1:8000/agents/garden-helper`. Press **Download for Claude**, then upload the
    zip in your own Claude to try it.

An agent that's missing something (its folder, its `SKILL.md` or `README.md`, its robot, or a real
category) is left off the website rather than breaking it. So if a new agent doesn't appear, check
those first; the tests say which one is missing.

Every number on the website (in the library, its buttons, the home page and `/llms.txt`) is counted
from `agents.json`, so a new agent changes them all by itself. Only `READ-ME-FIRST.md`'s total is
typed by hand (step 8), and the tests check it.

## Add a new category

Add an entry to `categories` in `agents.json`, such as:

```json
{ "id": "garden", "section": "life", "name": "Garden & outdoors", "blurb": "Plants, lawns, sheds and the great outdoors." }
```

- `id` is lowercase words joined by hyphens. It's also the category's address, such as
  `/agents#garden`, so it mustn't be the same as anything else on the library page, such as a
  section (`life`, `work`, `marketing`) or another category. The tests check.
- `section` is `life`, `work` or `marketing`.
- `name` is the heading visitors see, and the label on its filter button.
- `blurb` is the line under the heading.

Categories appear in the order they're listed, so put the new one where you'd like it to show in
its section. A category only appears once it has an agent in it. Add its `id` to the list in step 6
above, too.

## A calm page for a sad or worrying job

Most agents' pages celebrate: confetti when you download, robots that jump and wave. For an agent
that helps with something sad or stressful, such as the paperwork after someone dies, add
`"calm": true` to its entry in `agents.json`. Its page keeps its robot gently bobbing, but skips
the confetti, the jumping and the waving.

## The robots on show

Some robots appear in more than one place. Their lists are near the top of `scout/library.py`:

- `PARADE`: the six robots on the wires at the top of the library page.
- `WORK_ROW`: the row of robots that rises into the At work section's black band.
- `MARKETING_ROW`: the same, in the Marketing team section's blue band.
- `TEASER`: the six robots in *Meet the Agent Library* on the home page, two from each section.

An agent that's missing from the library is simply skipped in these lists, so nothing breaks. To
swap one, ask Claude Code something like *"Put the Party Planner's robot in the home page's
teaser instead of the Fridge Raider's."*

## Remove an agent

Delete its folder in `scout/library/`, its robot in `scout/library/robots/` and its entry in
`agents.json`. Take it out of `READ-ME-FIRST.md` and change the total there. If its robot is in one
of the lists above, ask Claude Code to choose another from the same section. Then run the tests.

## Archie, the background researcher

Marketing platforms change their rules all the time, so the Marketing team has a researcher behind
the scenes. Archie searches the web for recent facts for each of the ten teams and saves every one
with a link to where he found it. He works on the server, so you can close the page while he's busy.

1. Sign in and open `/admin/research`.
2. Press **Research** beside one team, or the button at the top for all of them. A team takes a
   minute or two and costs very roughly 5 US cents, counted in the month's demo budget. He stops
   before the budget runs out.
3. When a team says **Ready for you to check**, open each link and untick anything the page doesn't
   back up. Then press **Publish the ticked facts**.
4. The facts appear under **Fresh notes** on the pages of that team's five agents, and go in their
   downloads as `FRESH-NOTES.md`. The **Copy instructions** button copies them too.

Nothing Archie finds goes on the website by itself. The facts come from pages other people wrote,
and they end up in instructions people download, so a person always checks them first.

**To have him work by himself,** set `SCOUT_RESEARCH_EVERY_DAYS` in Railway to a number of days, such
as `30`. He then researches every team that often, and skips any team with facts still waiting for
you. Leave it out, or set it to `0`, and he only works when you press a button.

**To change what he looks up,** edit `scout/library/research.json`. How he works is in
`scout/prompts/source_finder.md`. A new category needs an entry in `research.json` only if you'd like
Archie to cover it.

## If Claude's menus change

The steps for adding an agent to Claude ("Customize, then Skills...") are written in three places:
every agent's `README.md`, `READ-ME-FIRST.md`, and the **Add it to your AI** panels
(`scout/static/library/add-to-ai.html`), which the library page and every agent's page share. If
Claude changes its menus, ask Claude Code to update them all together.

## The library's addresses

| Address | What it is |
|---|---|
| `/agents` | The library: every section, with section switches, category filters and a search box |
| `/agents#life`, `/agents#work`, `/agents#marketing` | The library, opened at one section |
| `/agents#<category>` | The library, opened at one category, such as `/agents#money` |
| `/agents/<agent>` | One agent's page |
| `/agents/<agent>/download` | The agent's zip, ready to upload into Claude |
| `/agents/<agent>/SKILL.md` | The agent's instructions, as plain text |
| `/agents/download-all` | Every agent in one zip, with `READ-ME-FIRST.md` |
| `/agents/download/life`, `/agents/download/work`, `/agents/download/marketing` | One section's agents in one zip, with `READ-ME-FIRST.md` |
| `/sitemap-agents.xml` | The library's pages, for search engines. `/llms.txt` lists the agents, by section, for AI assistants. Both update themselves. |

The home page's *Meet the Agent Library* section has a button for each section, named from
`agents.json`, and the number of agents, counted from it.
