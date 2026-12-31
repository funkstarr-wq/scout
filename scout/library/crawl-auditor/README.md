# Carl the Crawl Auditor

> Finds the technical faults that hide your pages from Google.

## What it does
Crawl Auditor checks whether search engines can find and read your pages. It works through your crawl or Search Console report, ignores the harmless warnings, and explains the few faults that matter and who needs to fix them.

## How it works
1. Share a crawl export or Search Console report.
2. It checks what's blocked, broken, slow or duplicated.
3. It sorts real problems from harmless warnings.
4. You get fixes in order, written for your developer.

## Try it
**You:** "Search Console says 240 pages are 'crawled, currently not indexed'."

**Crawl Auditor:** Groups them, finds that most are filter pages you don't need indexed, and picks out 12 real pages that need work.

**You:** "We launched a new website and lost half our traffic."

**Crawl Auditor:** Works through redirects, blocked pages and missing content in order, starting with your old top pages.

## Your first message
Not sure where to start? Try this:

> My website isn't showing up in Google for some pages. What should I check first?

## Good to know
It can't crawl your whole site from a chat. A free crawler or Google Search Console gives it far better evidence to work with.

## How to add it to your AI

**In Claude** (the website, desktop app or phone app):
1. In Settings, under Capabilities, make sure **Code execution and file creation** is switched on (it may be called **Create and edit files**).
2. Go to **Customize**, then **Skills**. Click **+**, then **Create skill**, then **Upload a skill**.
3. Choose the `crawl-auditor.zip` file you downloaded. Don't unzip it first.
4. Start a new chat and say what you need. Claude uses Crawl Auditor when it fits, or you can ask for it by name.

**In ChatGPT, Gemini, Copilot or any other AI chat:**
1. Open `SKILL.md` in any text editor, or use the **Copy instructions** button on the website.
2. Paste the whole thing as the first message of a new chat, then say what you need.
3. To keep it handy, paste it into a custom GPT, a Gem, or a project's instructions, if your app has them.

Menus change from time to time. If a step looks different, search your app's help pages for "skills" or "custom instructions".

## What's in this download
- `SKILL.md`: the agent itself. These are the instructions your AI follows. It's plain text, so you can read it and change it.
- `README.md`: this guide.
- `FRESH-NOTES.md` (only in some downloads): recent facts for this agent's subject, with links to where each came from.

---
From the free Agent Library on the *Building Scout* website. Free to use, share and change.
AI can make mistakes, so check anything important. This is general help, not professional financial, legal or medical advice.
