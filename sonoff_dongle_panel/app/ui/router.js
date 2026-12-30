// The box of Remote Router Mirror. It only says "install" or "start": which app is written in the app.
// window.panelRouter: the new state, from list.js. True while something is going on.
(() => {
  const box = document.getElementById("router"), ask = document.getElementById("router-ask");
  const parts = [...box.querySelectorAll("[data-part]")];
  const error = box.querySelector("[data-error]"), time = box.querySelector("[data-time]");
  let now = ROUTER.now, wanted = false; // wanted: this window started it, so it opens it
  const say = why => {
    error.textContent = why ? ROUTER.text["e_" + why] || ROUTER.text.e_failed : "";
    error.hidden = !why;
  };
  // The page of the other app in this same window: Home Assistant only changes its own page.
  function open() {
    if (parent === window) location.assign(ROUTER.app);
    else parent.postMessage({ type: "home-assistant/navigate", path: ROUTER.app }, location.origin);
  }
  function draw(state) {
    now = state;
    parts.forEach(part => { part.hidden = part.dataset.part !== now.state; });
    if (now.state !== "missing" && ask.open) ask.close();
    say(now.error);
    time.textContent = ROUTER.text.elapsed.replace("{0}",
      `${Math.floor(now.seconds / 60)}:${String(now.seconds % 60).padStart(2, "0")}`);
    const working = now.state === "installing" || now.state === "starting";
    if (wanted && now.state === "ready") { wanted = false; open(); }
    else if (!working && now.state !== "unknown") wanted = false;
    return working;
  }
  async function go(what) {
    say("");
    try {
      const answer = await fetch(`${ROUTER.base}/${what}`, {
        method: "POST", cache: "no-store", headers: { "X-Panel-Router": "1" } });
      if (!answer.ok) throw 0;
      wanted = true;
      draw(await answer.json());
      window.panelRefresh?.();
    } catch { say("no_answer"); }
  }
  const jobs = {
    install: () => ask.showModal(),
    no: () => ask.close(),
    yes: () => { ask.close(); return go("install"); },
    start: () => go("start"),
    open,
  };
  for (const place of [box, ask]) place.addEventListener("click", async event => {
    const button = event.target.closest("[data-do]");
    if (!button) return;
    button.disabled = true;
    try { await jobs[button.dataset.do](); } finally { button.disabled = false; }
  });
  window.panelRouter = draw;
  draw(now);
})();
