/* The Agent Library's extras, for /agents and every agent's page.
   The pages work fully without this script: every agent, every word and every download.
   This only adds the filters, the search box and some motion. It never calls an AI,
   never stores anything and never sends anything anywhere. */
(() => {
  "use strict";
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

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
})();
