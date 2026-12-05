# The Agent Library

The Agent Library is the website's collection of free, ready-made AI helpers, at `/agents`. Each
agent is a set of instructions (an Agent Skill) that turns a general AI assistant into a specialist,
like Bill Buster or Fridge Raider. Visitors can read about each one, watch an illustration of it
working, and download it to add to Claude, or copy its instructions into any other AI chat.

None of the library's pages ever call Claude, so they cost nothing to run. They store nothing about
visitors, set no cookies and never load Google Tag Manager. The download zips are made on the spot
when someone presses a download button, so an edit to an agent shows up in its download straight
away.

## Where everything lives

| File | What it is |
|---|---|
| `scout/library/<agent>/SKILL.md` | The agent itself: the instructions the AI follows. It's what goes into Claude, and what the **Copy instructions** button copies. |
| `scout/library/<agent>/README.md` | The plain-English guide that goes in the agent's download. |
| `scout/library/agents.json` | Every word the website shows about each agent (its name, tagline, examples and so on), plus the six categories. |
| `scout/library/robots/<agent>.svg` | The agent's robot. |
| `scout/library/robots.css` | How the robots move: bobbing, blinking, waving. Visitors who ask for less motion see them still. |
| `scout/library/READ-ME-FIRST.md` | The note at the top of the **Download all** zip, listing every agent. |
| `scout/library.py` | The code that builds the pages and the zips from the files above. |
| `scout/static/library/` | The pages' templates (`library.html`, `agent.html` and the shared parts), their styles (`library.css`) and their script (`library.js`). |

`<agent>` is the agent's short name, such as `bill-buster`. It's the name of the agent's folder and
the end of its web address: Bill Buster's page is `/agents/bill-buster`.

## Change an agent's words

- **The words on the website** are in `scout/library/agents.json`.
- **What the agent does when someone uses it** is in its `SKILL.md`.
- **The guide in its download** is its `README.md`.

Save the file and the website shows the change straight away, without restarting anything. If you
change the `description` at the top of `SKILL.md`, copy the new wording into the agent's
`skillDescription` in `agents.json` as well; the tests check that they match. Then change `updated`
near the top of `agents.json` to today's date, so search engines know to look again.

## Add a new agent

1. **Choose its short name:** lowercase words joined by hyphens, such as `garden-helper`. Use only
   the letters a to z, numbers and single hyphens. No capitals or spaces, at most 64 characters,
   and not the words "claude" or "anthropic".
2. **Copy the folder of the agent most like it** in `scout/library/`, and rename the copy to the
   new short name.
3. **Edit the copy's `SKILL.md`.** In the lines between the `---` marks at the top:
   - change `name:` to the new short name, spelled exactly the same as the folder;
   - change `description:` to a sentence or two saying what the agent does and when to use it
     (at most 1,024 characters, without the `<` or `>` signs). Claude reads it to decide when to
     use the agent.

   Then rewrite the instructions below the `---` marks. Keep the file under 500 lines.
4. **Edit the copy's `README.md`** to describe the new agent: its name, what it does, the examples
   and the first message to try. The "How to add it to your AI" steps stay the same, apart from the
   agent's name and its zip's name.
5. **Add it to `scout/library/agents.json`.** Copy another agent's entry, everything from its `{`
   to its matching `}`, paste it after the last agent's entry (with a comma between the two), and
   change every part:

   | Part | What it is |
   |---|---|
   | `slug` | The short name from step 1. |
   | `name` | The name visitors see, such as `Garden Helper`. |
   | `category` | One of `money`, `home`, `food-health`, `work`, `life-admin` or `travel-learning`. |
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

   Then change `updated` near the top of the file to today's date.
6. **Give it a robot.** Copy the robot in `scout/library/robots/` that's closest to the costume you
   have in mind, and rename the copy to the short name plus `.svg` (such as `garden-helper.svg`).
   Then ask Claude Code something like: *"Change the costume on
   `scout/library/robots/garden-helper.svg` to a gardener's sun hat, holding a trowel, in the same
   style as the other robots."* Claude Code knows to keep the parts that make robots move, and to
   keep each robot hidden from screen readers (the agent's name beside it says who it is).
7. **List it in `scout/library/READ-ME-FIRST.md`,** under its category, in the same style as the
   others, and change "all 24 agents" to the new total.
8. **Run the tests:**
   ```bash
   python -m pytest -q
   ```
   If one fails, its message says what's wrong, such as "the name must match the folder's name".
   A slip in `agents.json`, such as a missing comma, stops the library's pages working until it's
   fixed (the rest of the website carries on), so always run the tests before you deploy.
9. **Look at it.** Run Scout (see the README) and open
   `http://127.0.0.1:8000/agents/garden-helper`. Press **Download for Claude**, then upload the zip
   in your own Claude to try it.

An agent that's missing something (its folder, its `SKILL.md` or `README.md`, its robot, or a real
category) is left off the website rather than breaking it. So if a new agent doesn't appear, check
those first; the tests say which one is missing.

## Remove an agent

Delete its folder in `scout/library/`, its robot in `scout/library/robots/` and its entry in
`agents.json`. Take it out of `READ-ME-FIRST.md` and change the total there. Six of the robots
march across the top of the library page and the home page, one from each category; if you remove
one of those six, ask Claude Code to choose another from the same category for the parade (the
list is near the top of `scout/library.py`). Then run the tests.

## If Claude's menus change

The steps for adding an agent to Claude ("Customize, then Skills...") are written in three places:
every agent's `README.md`, `READ-ME-FIRST.md`, and the **Add it to your AI** panels
(`scout/static/library/add-to-ai.html`), which the library page and every agent's page share. If
Claude changes its menus, ask Claude Code to update them all together.

## The library's addresses

| Address | What it is |
|---|---|
| `/agents` | The library: every agent, by category, with filters and a search box |
| `/agents/<agent>` | One agent's page |
| `/agents/<agent>/download` | The agent's zip, ready to upload into Claude |
| `/agents/<agent>/SKILL.md` | The agent's instructions, as plain text |
| `/agents/download-all` | Every agent in one zip, with `READ-ME-FIRST.md` |
| `/sitemap-agents.xml` | The library's pages, for search engines. `/llms.txt` lists the agents for AI assistants. Both update themselves. |
