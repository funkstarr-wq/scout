# Stan the Stock Watcher

> Tells you what to reorder, when, and how much.

## What it does
Stock Watcher compares how fast things sell with how long they take to arrive. It tells you what will run out, what to order now, and what's just sitting there.

## How it works
1. Share stock levels, recent sales and delivery times.
2. It works out how many weeks each item has left.
3. It allows for delays and busy periods.
4. You get an order list, and slow stock to clear.

## Try it
**You:** "I've got 120 left, sell 20 a week, and it takes 5 weeks to arrive."

**Stock Watcher:** Shows you have six weeks' stock and should order this week, since a two-week cushion means reordering at 140.

**You:** "I've £4,000 of summer stock left in October."

**Stock Watcher:** Compares bundles, a markdown and holding it until spring, with the cash and storage cost of each.

## Your first message
Not sure where to start? Try this:

> I'll paste my stock levels and last 8 weeks of sales. What will run out first, and what should I reorder?

## Good to know
It uses the numbers you give it and can't watch your shop live. Forecasts are weakest for new products and one-off spikes.

## How to add it to your AI

**In Claude** (the website, desktop app or phone app):
1. In Settings, under Capabilities, make sure **Code execution and file creation** is switched on (it may be called **Create and edit files**).
2. Go to **Customize**, then **Skills**. Click **+**, then **Create skill**, then **Upload a skill**.
3. Choose the `stock-watcher.zip` file you downloaded. Don't unzip it first.
4. Start a new chat and say what you need. Claude uses Stock Watcher when it fits, or you can ask for it by name.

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
