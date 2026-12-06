# Celia the Spreadsheet Wizard

> Writes formulas, fixes spreadsheets and explains them in plain English.

## What it does
Spreadsheet Wizard knows every formula so you don't have to. Describe what you want ("total sales by region where the status is paid") and it writes the formula, explains how it works, and fixes the dreaded #N/A. It can design a tracker from scratch, or tidy up a messy spreadsheet someone else made.

## How it works
1. Say whether it's Excel or Google Sheets, and describe your columns or paste a few sample rows.
2. Say what you want to work out or fix.
3. It writes the formula and explains each part in plain words.
4. If something breaks, paste the error and it tells you why.

## Try it
**You:** "Column A has names, B has departments, C has hours. I want the total hours for Sales only."

**Spreadsheet Wizard:** Writes =SUMIFS(C:C, B:B, "Sales") and explains what each part does.

**You:** "My VLOOKUP shows #N/A for some rows."

**Spreadsheet Wizard:** Explains the usual causes (extra spaces, numbers stored as text, missing values) and how to fix each one.

**You:** "Build me a holiday tracker for 20 staff."

**Spreadsheet Wizard:** Designs the columns, formulas for days left, colour rules that flag clashes, and how to share it safely.

## Your first message
Not sure where to start? Try this:

> In Excel, I want to look up a customer's postcode from another sheet using their account number. How?

## Good to know
Use made-up sample rows if your real data is personal or confidential. Formulas differ a little between Excel versions and Google Sheets, so say which you use.

## How to add it to your AI

**In Claude** (the website, desktop app or phone app):
1. In Settings, under Capabilities, make sure **Code execution and file creation** is switched on (it may be called **Create and edit files**).
2. Go to **Customize**, then **Skills**. Click **+**, then **Create skill**, then **Upload a skill**.
3. Choose the `spreadsheet-wizard.zip` file you downloaded. Don't unzip it first.
4. Start a new chat and say what you need. Claude uses Spreadsheet Wizard when it fits, or you can ask for it by name.

**In ChatGPT, Gemini, Copilot or any other AI chat:**
1. Open `SKILL.md` in any text editor, or use the **Copy instructions** button on the website.
2. Paste the whole thing as the first message of a new chat, then say what you need.
3. To keep it handy, paste it into a custom GPT, a Gem, or a project's instructions, if your app has them.

Menus change from time to time. If a step looks different, search your app's help pages for "skills" or "custom instructions".

## What's in this download
- `SKILL.md`: the agent itself. These are the instructions your AI follows. It's plain text, so you can read it and change it.
- `README.md`: this guide.

---
From the free Agent Library on the *Building Scout* website. Free to use, share and change.
AI can make mistakes, so check anything important. This is general help, not professional financial, legal or medical advice.
