/* The Agent Library's extras. The pages work fully without this script; it adds the section
   switches, filters, search, copy buttons, the "Watch it work" player and the motion. It never
   calls an AI, stores or sends anything. With "reduce motion" on, nothing moves. */
(() => {
  "use strict";
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const calm = document.body.hasAttribute("data-calm");   // no confetti, jumps or waves
  const watch = (targets, options, seen) => {   // call seen(element, index) as each comes into view, once
    if (!("IntersectionObserver" in window)) return targets.forEach((t) => seen(t, 0));
    const io = new IntersectionObserver((entries) => {
      entries.filter((e) => e.isIntersecting).forEach((e, i) => { io.unobserve(e.target); seen(e.target, i); });
    }, options);
    targets.forEach((t) => io.observe(t));
  };

  /* Tell screen readers something, politely. */
  const status = $("[data-announce]");
  const say = (text) => { if (status) { status.textContent = ""; setTimeout(() => (status.textContent = text), 60); } };

  /* Play a class's animation again, even if it's already playing. */
  const again = (el, cls) => { el.classList.remove(cls); void el.getBoundingClientRect(); el.classList.add(cls); };
  /* A robot's happy jump (robots.css), or a wave ("is-waving"). */
  function cheer(robot, cls = "is-happy", ms = 1500) {
    if (!robot || still || calm) return;
    again(robot, cls);
    clearTimeout(robot[cls]);
    robot[cls] = setTimeout(() => robot.classList.remove(cls), ms);
  }
  const heroRobot = $(".hero-bot") || $(".robot[data-front]");

  /* Cards: they rise in to say hello, hop when you point at them, and their robot travels with
     you to the agent's page. */
  const cards = $$(".agent-card");
  for (const card of cards) {
    const robot = $(".robot", card), link = $("a", card);
    const hop = () => robot.classList.contains("is-happy") || cheer(robot);
    card.addEventListener("pointerenter", hop);
    card.addEventListener("focusin", hop);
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

  /* The At work and Marketing team rows of robots rise into place, one after another, as each band
     comes into view. */
  const robotRows = $$("[data-work-row]");
  if (robotRows.length && !still && "IntersectionObserver" in window) {
    robotRows.forEach((row) => row.classList.add("will-rise"));
    watch(robotRows, { threshold: 0.3 }, (row) => row.classList.replace("will-rise", "is-up"));
  }

  /* Browse: the section switches, category chips and search box. One section shows at a time:
     Everyday life to start with, or the one the address points to (/agents#work, or
     /agents#people for a category). The search box looks through every section. */
  const tools = $("[data-tools]");
  if (tools && $("[data-shelf]")) {
    const browse = $("#browse"), shelves = $$("[data-shelf]"), groups = $$("[data-cat]"), input = $("#find");
    const switches = $$("[data-switch]", tools), rows = $$("[data-chips]", tools), chips = $$("[data-filter]", tools);
    const count = $("[data-count]"), none = $("[data-no-match]");
    let section = shelves[0].dataset.shelf, filter = "all", announce = 0;

    function show(quietly) {
      const words = input.value.toLowerCase().split(/\s+/).filter(Boolean);
      const searching = words.length > 0;   // searches every section
      let shown = 0;
      for (const card of cards) {
        const fits = searching ? words.every((word) => card.dataset.search.includes(word))
          : card.dataset.section === section && (filter === "all" || card.dataset.category === filter);
        card.hidden = !fits;
        if (fits) { shown++; if (!quietly) card.classList.add("is-in", "has-risen"); }
      }
      for (const box of [...groups, ...shelves]) box.hidden = !$$(".agent-card", box).some((c) => !c.hidden);
      browse.classList.toggle("is-searching", searching);
      switches.forEach((s) => s.setAttribute("aria-pressed", String(!searching && s.dataset.switch === section)));
      rows.forEach((row) => (row.hidden = row.dataset.chips !== section));
      chips.forEach((c) => c.setAttribute("aria-pressed",
        String(!searching && c.parentElement.dataset.chips === section && c.dataset.filter === filter)));
      none.hidden = shown > 0;
      const said = shown === 1 ? "Showing 1 agent" : `Showing ${shown} agents`;
      // Wait for a pause in typing, so screen readers hear the count once, not after every letter.
      clearTimeout(announce);
      if (quietly) count.textContent = said;
      else announce = setTimeout(() => (count.textContent = said), 400);
    }

    // Choosing a section or chip: cards slide into place (or fade in), then wave. The address
    // changes to match, so it can be shared.
    function choose(newSection, newFilter) {
      section = newSection;
      filter = newFilter;
      input.value = "";
      history.replaceState(null, "", "#" + (filter === "all" ? section : filter));
      const after = () => cards.filter((c) => !c.hidden).slice(0, 12).forEach((c) => cheer($(".robot", c), "is-waving", 1000));
      if (still) return show();
      if (document.startViewTransition) {
        cards.forEach((c, i) => (c.style.viewTransitionName = `card-${i}`));
        const move = document.startViewTransition(() => show());
        move.finished.finally(() => { cards.forEach((c) => (c.style.viewTransitionName = "")); after(); });
      } else {
        show();
        cards.filter((c) => !c.hidden).forEach((c) => again(c, "is-fading-in"));
        after();
      }
    }

    function fromAddress() {
      let id;
      try { id = decodeURIComponent(location.hash.slice(1)).replace(/^cat-/, ""); } catch { return null; }   // v1 said #cat-money
      const shelf = shelves.find((s) => s.dataset.shelf === id);
      const group = groups.find((g) => g.dataset.cat === id);
      if (!shelf && !group) return null;
      section = shelf ? id : group.closest("[data-shelf]").dataset.shelf;
      filter = shelf ? "all" : id;
      input.value = "";
      return shelf || group;
    }

    switches.forEach((s) => s.addEventListener("click", () => choose(s.dataset.switch, "all")));
    chips.forEach((c) => c.addEventListener("click", () => choose(c.parentElement.dataset.chips, c.dataset.filter)));
    input.addEventListener("input", () => show());
    addEventListener("hashchange", () => {
      const target = fromAddress();
      if (target) { show(); target.scrollIntoView(); }
    });
    const target = fromAddress();
    show(true);
    $("[data-jump]").hidden = true;
    tools.hidden = false;
    if (target) target.scrollIntoView({ behavior: "instant" });
  }

  /* Download: confetti, a happy jump and "Downloaded ✓"; the download itself goes ahead untouched. */
  const COLOURS = ["#da7757", "#1d3a9c", "#2e5bd8", "#f4b942", "#ffffff"];
  function confetti(from) {
    if (still || calm || !from.animate) return;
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
      cheer(heroRobot);
      link.textContent = "Downloading…";
      say("Your download has started.");
      clearTimeout(link.doneTimer);
      clearTimeout(link.resetTimer);
      link.doneTimer = setTimeout(() => (link.textContent = "Downloaded ✓"), 1200);
      link.resetTimer = setTimeout(() => (link.textContent = label), 5000);
    });
  }

  /* Copy buttons: the instructions, and the first message to try. */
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
        if (button.closest(".agent-hero")) cheer(heroRobot);
        else if (!still && !calm) again(button, "copy-hop");
        clearTimeout(button.copyTimer);
        button.copyTimer = setTimeout(() => (button.textContent = label), 2000);
      });
    }
  }

  /* Watch it work: a pretend chat, one example at a time, from agents.json. It never calls an AI. */
  const player = $("[data-player]");
  if (player) {
    const pairs = $$("[data-pair]", player), chips = $$("[data-example]", player);
    const dots = $("[data-thinking]", player), bot = $(".player-bot", player);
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
        // Type into a copy screen readers skip; they read the full message.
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
    watch([player], { threshold: 0.5 }, () => play(current));   // when first in view
  }

  /* How it works: each step lights up in turn as it comes into view. */
  const steps = $$(".step");
  if (still) steps.forEach((s) => s.classList.add("is-lit"));
  else watch(steps, { threshold: 0.6 }, (step, i) => setTimeout(() => step.classList.add("is-lit"), 150 + i * 420));

  /* Eyes that follow the pointer (the hero robots). */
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

  /* Anything off screen stops moving, to save phones' batteries. */
  if (!still && "IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => e.target.classList.toggle("is-offscreen", !e.isIntersecting));
    }, { rootMargin: "100px" });
    $$(".robot:not(.parade-art .robot), .ticker, .parade-art, .step-art, .how-steps").forEach((el) => io.observe(el));
  }
})();
