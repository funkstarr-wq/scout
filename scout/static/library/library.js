/* The Agent Library's extras, for /agents and every agent's page.
   The pages work fully without this script: every agent, every word and every download.
   This only adds the filters, the search box, the copy buttons, the "Watch it work" player
   and some motion. It never calls an AI, never stores anything and never sends anything. */
(() => {
  "use strict";
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* Tell screen readers something, politely (the page has a hidden status line for this). */
  const status = $("[data-announce]");
  function say(text) {
    if (!status) return;
    status.textContent = "";
    setTimeout(() => (status.textContent = text), 60);
  }

  /* A robot's happy jump (robots.css), started afresh each time. */
  function happy(robot) {
    if (!robot || still) return;
    robot.classList.remove("is-happy");
    void robot.getBoundingClientRect();   // restart the jump if it's already jumping
    robot.classList.add("is-happy");
    clearTimeout(robot.happyTimer);
    robot.happyTimer = setTimeout(() => robot.classList.remove("is-happy"), 1500);
  }

  /* ---------- Browse: the category chips and the search box ---------- */
  const tools = $("[data-tools]");
  if (tools) {
    const cards = $$(".agent-card");
    const sections = $$("[data-cat]");
    const chips = $$("[data-filter]", tools);
    const input = $("#find");
    const count = $("[data-count]");
    const none = $("[data-no-match]");
    let filter = "all", announce = 0;

    function show() {
      const words = input.value.toLowerCase().split(/\s+/).filter(Boolean);
      let shown = 0;
      for (const card of cards) {
        const fits = (filter === "all" || card.dataset.category === filter)
          && words.every((word) => card.dataset.search.includes(word));
        card.hidden = !fits;
        if (fits) shown++;
      }
      for (const section of sections) section.hidden = !$$(".agent-card", section).some((c) => !c.hidden);
      none.hidden = shown > 0;
      // Wait for a pause in typing, so screen readers hear the count once, not after every letter.
      clearTimeout(announce);
      announce = setTimeout(() => {
        count.textContent = shown === 1 ? "Showing 1 agent" : `Showing ${shown} agents`;
      }, 400);
    }

    for (const chip of chips) {
      chip.addEventListener("click", () => {
        filter = chip.dataset.filter;
        for (const c of chips) c.setAttribute("aria-pressed", String(c === chip));
        show();
      });
    }
    input.addEventListener("input", show);
    tools.hidden = false;
  }

  /* ---------- Copy buttons: the instructions, and the first message to try ---------- */
  const heroRobot = $(".hero-bot");
  if (navigator.clipboard && window.isSecureContext) {
    for (const button of $$("[data-copy]")) {
      const source = document.getElementById(button.dataset.copy);
      if (!source) continue;
      const label = button.textContent;
      button.hidden = false;
      button.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(source.textContent.trim() + "\n");
        } catch {
          say("Sorry, that didn't copy. You can select the text and copy it yourself.");
          return;
        }
        button.textContent = "Copied!";
        say("Copied. Paste it into your AI chat.");
        happy(heroRobot);
        clearTimeout(button.copyTimer);
        button.copyTimer = setTimeout(() => (button.textContent = label), 2000);
      });
    }
  }

  /* ---------- Watch it work: a pretend chat, played one example at a time ----------
     Nothing here calls an AI: it plays the examples written in agents.json. */
  const player = $("[data-player]");
  if (player) {
    const pairs = $$("[data-pair]", player);
    const chips = $$("[data-example]", player);
    const dots = $("[data-thinking]", player);
    const bot = $(".player-bot", player);
    let current = 0, run = 0;

    const speed = (rate) => bot && bot.getAnimations && bot.getAnimations({ subtree: true }).forEach((a) => (a.playbackRate = rate));
    const pause = (ms, id) => new Promise((ok, stop) => setTimeout(() => (id === run ? ok() : stop()), ms));

    function reset(pair) {
      $$(".typed", pair).forEach((t) => t.remove());
      $$(".said", pair).forEach((s) => s.classList.remove("visually-hidden"));
      $$(".msg-it", pair).forEach((m) => m.classList.remove("is-waiting", "is-arriving"));
      dots.hidden = true;
      speed(1);
    }

    async function play(i) {
      const id = ++run;
      current = i;
      pairs.forEach((p, k) => (p.hidden = k !== i));
      chips.forEach((c, k) => c.setAttribute("aria-pressed", String(k === i)));
      const pair = pairs[i];
      reset(pair);
      if (still) return;   // less motion: the finished conversation, straight away
      const you = $(".msg-you", pair), reply = $(".msg-it", pair);
      const said = $(".said", you), words = said.textContent;
      try {
        reply.classList.add("is-waiting");
        // Type the message into a copy that screen readers skip; they read the full message.
        said.classList.add("visually-hidden");
        const typed = document.createElement("span");
        typed.className = "typed";
        typed.setAttribute("aria-hidden", "true");
        you.append(typed);
        for (let n = 2; n < words.length + 2; n += 2) {
          typed.textContent = words.slice(0, n);
          await pause(26, id);
        }
        typed.remove();
        said.classList.remove("visually-hidden");
        dots.hidden = false;   // the robot thinks...
        speed(2.2);
        await pause(1400, id);
        dots.hidden = true;
        speed(1);
        reply.classList.add("is-arriving");   // ...and its answer slides in
        requestAnimationFrame(() => requestAnimationFrame(() => reply.classList.remove("is-waiting")));
        await pause(500, id);
        reply.classList.remove("is-arriving");
      } catch {
        /* a newer playback took over */
      }
    }

    chips.forEach((chip, i) => chip.addEventListener("click", () => play(i)));
    $("[data-play]", player).addEventListener("click", () => play(current));
    player.classList.add("is-live");
    $("[data-picker]", player).hidden = false;
    pairs.forEach((p, k) => (p.hidden = k !== 0));
    // Play the first example the first time the player scrolls into view.
    if ("IntersectionObserver" in window) {
      const io = new IntersectionObserver((entries) => {
        if (entries.some((e) => e.isIntersecting)) { io.disconnect(); play(current); }
      }, { threshold: 0.5 });
      io.observe(player);
    }
  }

  /* ---------- Eyes that follow the pointer (the hero robots) ---------- */
  const lookers = $$("[data-eyes-follow] .robot, .robot[data-front]")
    .map((svg) => ({ svg, eyes: $(".r-eyes", svg), x: 0, y: 0 }))
    .filter((l) => l.eyes);
  if (!still && lookers.length) {
    let px = 0, py = 0, frame = 0;
    const look = () => {
      frame = 0;
      let moving = false;
      for (const l of lookers) {
        const box = l.svg.getBoundingClientRect();
        if (box.bottom < 0 || box.top > innerHeight || !box.width) continue;
        const dx = px - (box.left + box.width / 2), dy = py - (box.top + box.height / 2);
        const d = Math.hypot(dx, dy) || 1;
        const tx = (dx / d) * Math.min(7, d / 30), ty = (dy / d) * Math.min(5, d / 40);
        l.x += (tx - l.x) * 0.18;
        l.y += (ty - l.y) * 0.18;
        if (Math.abs(tx - l.x) > 0.05 || Math.abs(ty - l.y) > 0.05) moving = true;
        l.eyes.setAttribute("transform", `translate(${l.x.toFixed(2)} ${l.y.toFixed(2)})`);
      }
      if (moving) frame = requestAnimationFrame(look);
    };
    addEventListener("pointermove", (e) => {
      px = e.clientX; py = e.clientY;
      if (!frame) frame = requestAnimationFrame(look);
    }, { passive: true });
  }
})();
