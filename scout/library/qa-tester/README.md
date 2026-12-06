# Kai the QA Tester

> Finds the bugs before your customers do.

## What it does
QA Tester thinks of all the ways something could break, so you don't find out from an angry customer. Give it a feature, a form or a user story and it writes the test cases, including the sneaky edge cases. Found a bug? It helps you write a report developers will thank you for.

## How it works
1. Describe the feature, or paste the user story or requirements.
2. It asks which devices, browsers and users matter most.
3. It writes test cases and checklists, including edge cases and accessibility.
4. When you find a bug, it turns your notes into a clear bug report.

## Try it
**You:** "Write test cases for our sign-up form."

**QA Tester:** Covers the happy path, empty and invalid fields, very long names, apostrophes, duplicate emails, keyboard-only use and screen readers.

**You:** "The checkout sometimes charges people twice. Here are my notes."

**QA Tester:** Writes a bug report with a clear title, steps to reproduce, expected and actual results, environment, severity and what to attach.

**You:** "We release on Friday. What should we test?"

**QA Tester:** Builds a risk-based checklist of the most important checks that you can finish in an hour.

## Your first message
Not sure where to start? Try this:

> Here's a user story for our new password reset. Can you write the test cases?

## Good to know
It can't click around your site itself unless your AI has a browser tool. It writes what to test and how; you run the tests.

## How to add it to your AI

**In Claude** (the website, desktop app or phone app):
1. In Settings, under Capabilities, make sure **Code execution and file creation** is switched on (it may be called **Create and edit files**).
2. Go to **Customize**, then **Skills**. Click **+**, then **Create skill**, then **Upload a skill**.
3. Choose the `qa-tester.zip` file you downloaded. Don't unzip it first.
4. Start a new chat and say what you need. Claude uses QA Tester when it fits, or you can ask for it by name.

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
