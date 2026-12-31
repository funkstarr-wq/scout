# Scout, your intro to AI
By the last page of this book you will have built Scout, a small web application that answers hard questions the way a good research assistant would. You type a question. Scout breaks it into parts, sends a team of AI researchers out onto the web in parallel, gathers what they find, writes a report with numbered sources, checks its own work, and hands it back to you. You will be able to put it on the internet with a password and use it every day.

This project also holds the book's website and a public **live demo** of Scout. The code exactly as the book describes it is on the `book-v1` branch.

| Address | What it is |
|---|---|
| `/` | The book's website |
| `/demo` | Scout itself |
| `/examples/<name>` | The saved questions' finished reports, which never call Claude |
| `/privacy` | What the website and the live demo store |
| `/agents` | The Agent Library: free, ready-made AI helpers for everyday life, work and marketing, each with its own robot. Never calls Claude |
| `/agents#life`, `/agents#work`, `/agents#marketing` | The library, opened at one section |
| `/agents/<agent>` | One agent's page, such as `/agents/bill-buster` |
| `/agents/<agent>/download` | That agent's zip, ready to upload into Claude |
| `/agents/<agent>/SKILL.md` | That agent's instructions, as plain text |
| `/agents/download-all` | Every agent in one zip |
| `/agents/download/life`, `/agents/download/work`, `/agents/download/marketing` | One section's agents in one zip |
| `/sitemap-agents.xml` | The Agent Library's pages, for search engines |
| `/book` | The free-book form sends readers here, and they get their PDF and EPUB download links |
| `/admin/readers` | Everyone who asked for the free book: totals, search, delete, spreadsheet downloads |
| `/admin/research` | Where you send Archie, the background researcher, to find fresh facts for the marketing agents, then check and publish them |
| `/admin/recordings` | Where you record the saved questions. Any `/admin` page first asks you to sign in with `SCOUT_ADMIN_PASSWORD` |

## Run it on your computer

```bash
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
```
```bash
uvicorn scout.server:app --reload
```

Then open http://127.0.0.1:8000 for the website and http://127.0.0.1:8000/demo for Scout. Your API key goes in a `.env` file, as in Chapter 2.

To run the tests (free, no API calls):
```bash
python -m pytest -q
```

## Try the live demo for free

This runs Scout exactly as the public demo will, but with a pretend Claude, so nothing is spent. A red "FAKE ANSWERS" banner shows it isn't real.

```bash
DEMO_MODE=1 SCOUT_FAKE=1 SCOUT_IP_SALT=practice-salt-for-my-computer uvicorn scout.server:app --reload
```

Open http://127.0.0.1:8000/demo. Like the real demo, it only offers the saved questions, and says they're being prepared until some are recorded. To try visitors asking their own questions, put `SCOUT_LIVE_QUESTIONS=1` at the start of the command. Then ask a question twice: the third time, you're told you've used your questions for today, and offered the saved questions.

## How the live demo protects your money

**The demo only shows the saved questions, so visitors spend nothing.** It doesn't take visitors' own questions unless you set `SCOUT_LIVE_QUESTIONS` to `1` in Railway. While that's off, the question box is hidden, the server refuses any question sent to it anyway, and the daily limits below never come into play. The only spending is when you record the saved questions or send Archie to research yourself (see below).

If you switch visitors' own questions on, every demo question costs you roughly 7 to 12 US cents (about 6 to 10p), which is an estimate; `/admin/spend` shows the real figure. When `DEMO_MODE=1`:

- **Each visitor** can ask 2 questions a day (`SCOUT_PER_VISITOR_LIMIT`). Visitors are told apart by internet address. Every address in a home's IPv6 block counts as one visitor.
- **A monthly budget:** Scout adds up what every Claude reply actually costs (tokens and web searches, at Anthropic's published prices) and stops taking questions before the month's total reaches `SCOUT_MONTHLY_BUDGET_USD` ($10 by default). Visitors are told it's resting until the 1st and offered the example reports. See this month's spend at `/admin/spend`.
- **Everyone together** can ask `SCOUT_DAILY_LIMIT` questions a day, which spreads the budget across the month.
- **Only one question runs at a time.** Anyone else is asked to try again in a minute, and that doesn't use up their question.
- **Saved questions are free.** Visitors can replay the saved questions as often as they like without using their question for the day (see below).
- **Questions must be 10 to 300 characters.**
- **Scout works with less effort, using the cheaper model:** Claude Haiku does every job (the planner, researchers, writer and fact-checker), with 3 researchers, 2 web searches and 4 turns each, a shorter report, and no rewrite after the fact-check. Outside the demo, Scout uses Claude Sonnet for planning, writing and checking, and searches more.
- **The researchers stop after 90 seconds.** If a question has taken over 3 minutes by the time its report is written, the final fact-check is skipped. A slow reply from Claude is retried once at most.
- **Visitors need cookies switched on.** A visitor whose browser blocks them is told so before their question counts.
- **The limits reset at midnight UTC.**
- **Scout refuses to start** if `SCOUT_IP_SALT` or `SCOUT_DB` is missing, or if `DEMO_MODE` or a limit is mistyped, so a typo never means "no limit".

Visitors are told about the limits in plain words. When a limit is reached, the page offers the example reports instead.

**Privacy:** visitors are counted by a one-way code made from their internet address, the date and the secret salt. The code is wiped once its day is over, and raw addresses are never stored. Each visitor sees only their own questions. Questions and reports are deleted after 30 days. The details are at `/privacy`.

## Search engines and AI assistants

The site is set up to be found by search engines (Google, Bing) and read correctly by AI assistants (ChatGPT, Claude, Perplexity, Google's AI answers):

- **`/robots.txt`** welcomes every search engine and AI assistant, by name, to everything except your admin pages, the demo's data and readers' personal download links.
- **`/sitemap.xml`** lists the public pages, plus each example report once it's recorded. **`/sitemap-agents.xml`** lists the Agent Library's pages, and `/robots.txt` points to both.
- **`/llms.txt`** is a plain summary of the site written for AI assistants: the key facts, the contents, the example reports, the Agent Library's agents and the questions below.
- **The home page** carries structured data (facts about the book, you and the website that search engines read directly; it says the book is free) and a **Questions people ask** section.
- **Example reports** are written into their page on the server, so tools that don't run scripts can read them, with their own title and description for search results.
- Admin pages, download links and the demo's data are marked "don't index".

**To change the questions and answers**, edit `scout/static/site/faq.md`: each question starts with `## ` and its answer follows. The home page, the structured data and `llms.txt` all update from it. Keep the answers short and true; AI assistants quote them.

**To be found sooner**, add the site to [Google Search Console](https://search.google.com/search-console) and [Bing Webmaster Tools](https://www.bing.com/webmasters) (Bing also feeds ChatGPT's search), and submit `https://buildingscout.info/sitemap.xml` and `https://buildingscout.info/sitemap-agents.xml` in each. Both ask you to prove you own the domain. Google's "HTML file" method is set up: the file it gave you is `scout/static/site/google0bea272a8c90e707.html`, served at `https://buildingscout.info/google0bea272a8c90e707.html`. For another search engine's file, put it in the same folder (Google-style `google….html` files are served automatically), or use its TXT-record method in Railway's DNS settings for the domain.

## Google Analytics and the cookie banner

The public pages (home, demo, privacy and example reports) load Google Tag Manager, container `GTM-PNRC4M8Q`, which is where you set up Google Analytics. UK law (PECR and UK GDPR) needs a visitor's agreement first, so:

- The first time someone visits, a small banner asks **"Can we count your visit?"** with **Accept** and **No thanks**, equally easy to press.
- **Nothing from Google loads until they press Accept.** Their choice is remembered on their device. Accept allows analytics only, never advertising; "No thanks" also removes any Google Analytics cookies.
- The privacy page explains this and has a **Change your cookie choice** button.
- The free-book pages (which show readers' names and download links), your admin pages and the Agent Library's pages never load it.

In Tag Manager, add a **Google Analytics: GA4 Configuration** (or **Google tag**) with your GA4 measurement ID, triggered on **All Pages**, then publish. To use a different container, set `SCOUT_GTM_ID` in Railway; set it to nothing to switch Tag Manager off.

## The Agent Library

The website's **Agent Library** (`/agents`) offers free, ready-made AI helpers in three sections: **Everyday life** (such as Billie the Bill Buster and Freddie the Fridge Raider), **At work** (such as Saskia the Scrum Master) and **Marketing team** (ten teams of five, such as Rosa the RSA Copywriter). Each has a first name and its own animated robot. Visitors can download any agent to add to Claude, a whole section, or every agent at once, or copy an agent's instructions into ChatGPT, Gemini or any other AI chat. The pages never call Claude, so they cost nothing to run, and they store nothing about visitors, set no cookies and never load Google Tag Manager. The downloads are made on the spot from the agents' files, so editing an agent updates its download straight away. The number of agents shown everywhere is counted from `scout/library/agents.json`.

**Archie, the background researcher,** finds recent facts for the marketing agents, with links. He works on the server when you press a button at `/admin/research` (roughly 5 US cents a team), and nothing he finds goes on the website until you've checked it and pressed Publish. Set `SCOUT_RESEARCH_EVERY_DAYS` to have him do a round by himself.

To change an agent, or add a new one, see `docs/agent-library.md`.

## Signing in to your admin pages

Your pages under `/admin` (recording the saved questions, researching for the agents, the month's spend, your readers list) ask for `SCOUT_ADMIN_PASSWORD` on a sign-in page, which works in any browser, including those inside apps. You stay signed in on that device for 12 hours, or until you press **Sign out**. Changing the password in Railway signs everyone out. After 10 wrong passwords in 15 minutes, signing in pauses for 15 minutes, so nobody can keep guessing. Programs can still send the username `admin` and the password with each request.

## Saved questions: free replays for visitors

The demo page offers six **saved questions** in a dropdown. Each one was researched once, for real. A visitor who picks one watches Scout work through it step by step, at the pace it really happened (sped up if it took longer than 40 seconds), then reads the report. Replays never call Claude, cost nothing, and don't use the visitor's question for the day, so people can watch as many as they like. The first three are also the website's example reports, at `/examples/<name>`.

**To record them** (about 10 US cents each, so about 60 cents for all six, counted in the month's demo budget):

1. Open `https://<your site>/admin/recordings` and sign in with your `SCOUT_ADMIN_PASSWORD`.
2. Press **Record the 6 missing questions**. Each one takes a minute or two, and the page refreshes itself until they're done.

They're kept in the demo's database on the Railway volume, so they survive redeploys. A question that isn't recorded yet doesn't appear in the dropdown. Press **Record again** next to a question when its answer might have gone out of date. To change the questions themselves, edit the list in `scout/examples.py`.

You can also make them on your own computer instead, which saves them as files in `scout/static/examples/` for you to commit (the live site uses its own recording first, if it has one):

```bash
python scripts/make_examples.py
```

## The free book (PDF and EPUB)

The website's **Get the book free** form asks for a first name, surname and email address, plus an optional "email me now and then" box. A reader who fills it in gets download links for the PDF and the EPUB. The links work for 7 days, and asking again gives a fresh pair. Each reader is stored once, by email address, with whether they're happy to get emails and how many times they've downloaded.

**To see your readers**, set `SCOUT_ADMIN_PASSWORD` (see the Railway table below), open `https://<your site>/admin` and sign in. The **Readers** page lists everyone who filled in the form, newest first. It shows totals (readers, how many are happy to get emails, new this week, downloads) and has a search box. It also has two spreadsheet downloads: everyone, or only the people happy to get emails. Only email the people marked "Yes". If someone asks you to delete their details, press **Delete** next to their name: it removes them completely, and their download links stop working. Everything is kept in the database on the Railway volume (`SCOUT_DB`), so it survives redeploys.

**When the manuscript changes**, rebuild both editions. It's free and doesn't call Claude. The PDF keeps your Word design exactly (cover, title page, contents, running heads): LibreOffice prints it as laid out. The EPUB is made with pandoc. One-off setup: install LibreOffice from https://www.libreoffice.org (on a Mac, `brew install --cask libreoffice` also works), then:
```bash
pip install -r requirements-book.txt
```
Then give the script your new manuscript. It accepts a `.doc` or `.docx` saved from Word, stores it in the project as `Building-Scout.docx`, and rebuilds both editions:
```bash
python scripts/build_book.py ~/Downloads/Building-Scout.doc
```
If you've made the EPUB yourself, give it too, and the script checks it and uses it instead of making one:
```bash
python scripts/build_book.py ~/Downloads/Building-Scout.docx --epub ~/Downloads/Building-Scout.epub
```
Commit the changed `Building-Scout.docx`, `book/Building-Scout.pdf` and `book/Building-Scout.epub`. If the cover changes, also replace `scout/static/site/book-cover.jpg`, which is the EPUB's cover and the website's. Prefer not to install LibreOffice? In Word, choose File → Save As → PDF and save over `book/Building-Scout.pdf`.

**While this repository is public**, anyone can download the book files (and the manuscript) straight from GitHub, without filling in the form. Make the repository private if the form matters to you.

## Deploying the demo on Railway

1. **Make a separate API key for the demo.** In the Claude Console, create a workspace just for the demo (for example "Scout demo"), set a **monthly spend limit** on it of $10 (the same as `SCOUT_MONTHLY_BUDGET_USD`), and create an API key in that workspace. Then a busy day, a bug or a leaked key can never cost more than that, and you can revoke the demo key without breaking your own work.
2. **Create the service.** In Railway, start a new project from this GitHub repository. Railway reads the `Procfile` to start Scout.
3. **Add a volume** to the service (right-click the service → Attach volume), mounted at `/data`. This keeps the database when Railway redeploys.
4. **Set the variables** in the service's Variables tab:

   | Variable | Value |
   |---|---|
   | `ANTHROPIC_API_KEY` | The demo key from step 1 |
   | `DEMO_MODE` | `1` |
   | `SCOUT_DAILY_LIMIT` | `3`. At about 10 cents a question that's around $9 a month at worst, and the $10 monthly budget stops it anyway. |
   | `SCOUT_PER_VISITOR_LIMIT` | `1` is recommended, so each person gets one question a day and three different people can try it. The default is `2`. |
   | `SCOUT_MAX_CONCURRENT` | `1` |
   | `SCOUT_IP_SALT` | A long random string. Make one with the command below this table. |
   | `SCOUT_DB` | `/data/scout.db`. This is required: without it, the daily counts would start again every time Scout restarts, and your list of readers would be lost. |
   | `SCOUT_ADMIN_PASSWORD` | A long password of your own, for downloading your list of readers from `/admin/signups.csv` and seeing the demo's spend at `/admin/spend`. |
   | `SCOUT_MONTHLY_BUDGET_USD` | `10`. The demo stops taking questions before it spends this much in a month. |
   | `SCOUT_LIVE_QUESTIONS` | Leave it out, or `0`, and visitors can only watch the saved questions, so the demo spends nothing. `1` lets visitors ask their own questions, within the limits above. |
   | `SCOUT_RESEARCH_EVERY_DAYS` | Leave it out, or `0`, and Archie only researches when you press the button. A number such as `30` has him do a round by himself every 30 days, at roughly 50 US cents a round, within the monthly budget. |

   To make the salt, run this and paste the result into Railway:
   ```bash
   python3 -c "import secrets; print(secrets.token_hex(32))"
   ```

   You don't need `SCOUT_PASSWORD`, because the demo is public. Scout's web searches are Claude's own search tool, billed to the same API key at $10 per 1,000 searches, so there's no other key to set.
5. **Keep it to one replica** (Settings → Deploy). The limits are counted in one process and one database file, so a second copy would double them.
6. **Get a web address** (Settings → Networking → Generate Domain).

**Cost:** the demo stops itself before `SCOUT_MONTHLY_BUDGET_USD` (it keeps 50 cents of headroom so the last question can finish). Each question costs roughly 7 to 12 US cents, so $10 is about 100 questions a month. Keep the Console spend limit from step 1 at the same figure: it's Anthropic's own hard stop, and catches anything Scout's own count might miss.

### Before you go live

The site is live at https://buildingscout.info, a domain bought through Railway, which looks after its DNS and security certificate. `www.buildingscout.info` forwards there, and Railway's own address, https://scout-production-aa37f689.up.railway.app, still works too. If the address ever changes, update it in `scout/static/site/index.html` (it's used for link previews). The privacy note currently asks readers to contact you on LinkedIn; once you have an email address on your domain, put it in the "Questions" section of `scout/static/privacy.html`, since it's how readers ask to stop emails or have their details deleted. The cover is `scout/static/site/book-cover.jpg`. See `docs/website.md`.
