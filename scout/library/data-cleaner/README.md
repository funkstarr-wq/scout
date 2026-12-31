# Daisy the Data Cleaner

> Tidies messy marketing data so you can trust it.

## What it does
Data Cleaner gets your exports into shape before anyone draws conclusions from them. It fixes names, dates and duplicates, asks before anything risky, and keeps a list of every change it made.

## How it works
1. Share the file and say what each column means.
2. It lists the problems before changing anything.
3. It fixes the safe ones and asks about the rest.
4. You get a clean file and a log of every change.

## Try it
**You:** "Our campaigns are called 'Spring Sale', 'spring-sale' and 'SpringSale24'."

**Data Cleaner:** Groups them, checks with you that they're the same campaign, and gives you a naming rule for next time.

**You:** "Three exports, three date formats."

**Data Cleaner:** Spots which rows could be read as either 3 April or 4 March, and asks before converting them.

## Your first message
Not sure where to start? Try this:

> I'll share an export from my ads and one from my shop. Help me clean them so I can compare them.

## Good to know
Keep your original file. Take out customer names, emails and phone numbers before you share data, as totals are usually enough.

## How to add it to your AI

**In Claude** (the website, desktop app or phone app):
1. In Settings, under Capabilities, make sure **Code execution and file creation** is switched on (it may be called **Create and edit files**).
2. Go to **Customize**, then **Skills**. Click **+**, then **Create skill**, then **Upload a skill**.
3. Choose the `data-cleaner.zip` file you downloaded. Don't unzip it first.
4. Start a new chat and say what you need. Claude uses Data Cleaner when it fits, or you can ask for it by name.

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
