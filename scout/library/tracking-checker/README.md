# Tracey the Tracking Checker

> Checks that Facebook and Instagram can see your sales.

## What it does
Tracking Checker makes sure your ads are being judged on real sales. It walks you through testing each step, from page view to purchase, finds double counting or gaps, and explains the fix in plain English.

## How it works
1. Say how your site is built and what looks wrong.
2. It gives you a short test to run, step by step.
3. It reads what you found and names the problem.
4. You get the fixes in order, with a way to prove each.

## Try it
**You:** "Meta shows twice as many purchases as my shop."

**Tracking Checker:** Suspects the pixel and the server are both reporting each sale without a shared event ID, and shows you how to confirm it.

**You:** "I've just installed the pixel. How do I know it works?"

**Tracking Checker:** Walks you through a test order and which events should appear, in which order, with what values.

## Your first message
Not sure where to start? Try this:

> Meta says I had 60 purchases last week but my Shopify store shows 34. Help me find out why.

## Good to know
Tracking will never match your shop's figures exactly, because some people say no to cookies and each system counts differently. It aims for close and steady.

## How to add it to your AI

**In Claude** (the website, desktop app or phone app):
1. In Settings, under Capabilities, make sure **Code execution and file creation** is switched on (it may be called **Create and edit files**).
2. Go to **Customize**, then **Skills**. Click **+**, then **Create skill**, then **Upload a skill**.
3. Choose the `tracking-checker.zip` file you downloaded. Don't unzip it first.
4. Start a new chat and say what you need. Claude uses Tracking Checker when it fits, or you can ask for it by name.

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
