/* The Agent Library's extras, for /agents and every agent's page.
   The pages work fully without this script: every agent, every word and every download.
   This adds the filters, the search box, the copy buttons, the "Watch it work" player and
   the motion. It never calls an AI, never stores anything and never sends anything.
   With "reduce motion" switched on, nothing moves: everything shows finished. */
(() => {
  "use strict";
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const watch = (targets, options, seen) => {   // call seen(element, index) as each comes into view, once
    if (!("IntersectionObserver" in window)) return targets.forEach((t) => seen(t, 0));
    const io = new IntersectionObserver((entries) => {
      entries.filter((e) => e.isIntersecting).forEach((e, i) => { io.unobserve(e.target); seen(e.target, i); });
    }, options);
    targets.forEach((t) => io.observe(t));
  };

  /* Tell screen readers something, politely (the page has a hidden status line for this). */
  const status = $("[data-announce]");
  function say(text) {
    if (!status) return;
    status.textContent = "";
    setTimeout(() => (status.textContent = text), 60);
  }

  /* A robot's happy jump (robots.css), or a wave of its arms. */
  function happy(robot, restart = true) {
    if (!robot || still || (!restart && robot.classList.contains("is-happy"))) return;
    robot.classList.remove("is-happy");
    void robot.getBoundingClientRect();   // start the jump again if it's already jumping
    robot.classList.add("is-happy");
    clearTimeout(robot.happyTimer);
    robot.happyTimer = setTimeout(() => robot.classList.remove("is-happy"), 1500);
  }
  function wave(robot) {
    if (!robot || still) return;
    robot.classList.remove("is-waving");
    void robot.getBoundingClientRect();
    robot.classList.add("is-waving");
    clearTimeout(robot.waveTimer);
    robot.waveTimer = setTimeout(() => robot.classList.remove("is-waving"), 1000);
  }
  const heroRobot = $(".hero-bot") || $(".robot[data-front]");

  /* ---------- Cards: they rise in to say hello, hop when you point at them, and their
     robot travels with you to the agent's page ---------- */
  const cards = $$(".agent-card");
  for (const card of cards) {
    const robot = $(".robot", card), link = $("h3 a", card);
    card.addEventListener("pointerenter", () => happy(robot, false));
    card.addEventListener("focusin", () => happy(robot, false));
    card.addEventListener("animationend", (e) => { if (e.animationName === "card-rise") card.classList.add("has-risen"); });
    link.addEventListener("click", () => {
      const slug = link.getAttribute("href").split("/").pop();
      if (/^[a-z0-9-]+$/.test(slug)) robot.style.viewTransitionName = "robot-" + slug;
    });
  }
  if (!still && cards.length && "IntersectionObserver" in window) {
    document.body.classList.add("js-rise");
    watch(cards, { rootMargin: "0px 0px -8% 0px" }, (card, i) => {
      card.style.setProperty("--rise-delay", `${Math.min(i, 6) * 0.08}s`);
      card.classList.add("is-in");
    });
  }

  /* ---------- Browse: the category chips and the search box ---------- */
  const tools = $("[data-tools]");
  if (tools) {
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
        if (fits) { shown++; card.classList.add("is-in", "has-risen"); }
      }
      for (const section of sections) section.hidden = !$$(".agent-card", section).some((c) => !c.hidden);
      none.hidden = shown > 0;
      // Wait for a pause in typing, so screen readers hear the count once, not after every letter.
      clearTimeout(announce);
      announce = setTimeout(() => {
        count.textContent = shown === 1 ? "Showing 1 agent" : `Showing ${shown} agents`;
      }, 400);
    }

    // Choosing a chip: the cards that stay slide into their new places (or fade in, in browsers
    // without View Transitions), then wave.
    function choose(chip) {
      filter = chip.dataset.filter;
      chips.forEach((c) => c.setAttribute("aria-pressed", String(c === chip)));
      const after = () => cards.filter((c) => !c.hidden).slice(0, 12).forEach((c) => wave($(".robot", c)));
      if (still) return show();
      if (document.startViewTransition) {
        cards.forEach((c, i) => (c.style.viewTransitionName = `card-${i}`));
        const move = document.startViewTransition(show);
        move.finished.finally(() => { cards.forEach((c) => (c.style.viewTransitionName = "")); after(); });
      } else {
        show();
        cards.filter((c) => !c.hidden).forEach((c) => {
          c.classList.remove("is-fading-in");
          void c.offsetWidth;
          c.classList.add("is-fading-in");
        });
        after();
      }
    }

    chips.forEach((chip) => chip.addEventListener("click", () => choose(chip)));
    input.addEventListener("input", show);
    tools.hidden = false;
  }

  /* ---------- Download: confetti, a happy jump and "Downloaded ✓". The download itself
     goes ahead straight away, untouched. ---------- */
  const COLOURS = ["#da7757", "#1d3a9c", "#2e5bd8", "#f4b942", "#ffffff"];
  function confetti(from) {
    if (still || !from.animate) return;
    const box = from.getBoundingClientRect();
    const layer = document.createElement("div");
    layer.className = "confetti";
    layer.setAttribute("aria-hidden", "true");
    for (let i = 0; i < 26; i++) {
      const bit = document.createElement("i");
      bit.style.background = COLOURS[i % COLOURS.length];
      bit.style.left = `${box.left + box.width / 2}px`;
      bit.style.top = `${box.top + box.height / 2}px`;
      layer.append(bit);
      const angle = (i / 26) * Math.PI * 2 + Math.random() * 0.4, reach = 70 + Math.random() * 80;
      const x = Math.cos(angle) * reach, y = Math.sin(angle) * reach * 0.7 - 30;
      bit.animate([
        { transform: "translate(-50%, -50%) rotate(0)", opacity: 1 },
        { transform: `translate(calc(-50% + ${x}px), calc(-50% + ${y + 50}px)) rotate(${(Math.random() - 0.5) * 600}deg)`, opacity: 0 },
      ], { duration: 650 + Math.random() * 250, easing: "cubic-bezier(.2,.7,.4,1)", fill: "forwards" });
    }
    document.body.append(layer);
    setTimeout(() => layer.remove(), 950);
  }
  for (const link of $$("[data-download]")) {
    const label = link.textContent;
    link.addEventListener("click", (e) => {
      if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      confetti(link);
      happy(heroRobot);
      link.textContent = "Downloading…";
      say("Your download has started.");
      clearTimeout(link.doneTimer);
      clearTimeout(link.resetTimer);
      link.doneTimer = setTimeout(() => (link.textContent = "Downloaded ✓"), 1200);
      link.resetTimer = setTimeout(() => (link.textContent = label), 5000);
    });
  }

  /* ---------- Copy buttons: the instructions, and the first message to try ---------- */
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
          say(source.hidden ? "Sorry, that didn't copy. Open Read the instructions and copy them from there."
                            : "Sorry, that didn't copy. You can select the text and copy it yourself.");
          return;
        }
        button.textContent = "Copied!";
        say("Copied. Paste it into your AI chat.");
        if (button.closest(".agent-hero")) happy(heroRobot);
        else if (!still) {
          button.classList.remove("copy-hop");
          void button.offsetWidth;
          button.classList.add("copy-hop");
        }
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
        dots.hidden = false;   // the robot thinks, its prop moving faster...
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
    watch([player], { threshold: 0.5 }, () => play(current));   // the first time it scrolls into view
  }

  /* ---------- How it works: each step lights up in turn as it comes into view ---------- */
  const steps = $$(".step");
  if (still) steps.forEach((s) => s.classList.add("is-lit"));
  else watch(steps, { threshold: 0.6 }, (step, i) => setTimeout(() => step.classList.add("is-lit"), 150 + i * 420));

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

  /* ---------- Anything off screen stops moving, to save phones' batteries ---------- */
  if (!still && "IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => e.target.classList.toggle("is-offscreen", !e.isIntersecting));
    }, { rootMargin: "100px" });
    $$(".robot, .ticker, .parade-art, .step-art, .how-steps")
      .filter((el) => !el.closest(".parade-art") || el.matches(".parade-art"))
      .forEach((el) => io.observe(el));
  }
})();
