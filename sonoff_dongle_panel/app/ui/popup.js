// The message about donations, in the list and above an open console. It never loads or
// closes the console, and waits while something is being written, saved or updated.
(() => {
  const { status, page, every } = POPUP;
  const TICK = 5000;
  const TYPING = 10000; // a key was pressed this short a time ago
  const NAME = "remote-dongle-mirror-message"; // when it was closed, for every window
  const box = document.getElementById("popup");
  const ask = document.getElementById("popup-ask");
  const inside = document.getElementById("popup-page");
  const consoleFrame = document.querySelector(".framed > iframe");
  let next = 0, closed = 0, lastKey = -TYPING;

  const pressed = () => { lastKey = performance.now(); };
  function watch() {
    try { consoleFrame.contentWindow.addEventListener("keydown", pressed, true); } catch {}
  }
  addEventListener("keydown", pressed, true);
  if (consoleFrame) {
    watch();
    consoleFrame.addEventListener("load", watch);
  }

  function writing() {
    if (performance.now() - lastKey < TYPING) return true;
    let element = document.activeElement;
    try {
      while (element) {
        const deeper = element.shadowRoot?.activeElement || element.contentDocument?.activeElement;
        if (!deeper) break;
        element = deeper;
      }
      return Boolean(element) && (element.isContentEditable || element.matches(
        "textarea,select,input:not([type=button],[type=submit],[type=reset],[type=image]," +
        "[type=checkbox],[type=radio],[type=range],[type=color],[type=file])"));
    } catch {
      return false;
    }
  }

  function lastClosed() {
    let saved = 0;
    try { saved = Number(localStorage.getItem(NAME)) || 0; } catch {}
    return Math.max(closed, saved > Date.now() ? 0 : saved);
  }

  async function state() {
    const answer = await fetch(status, { cache: "no-store" });
    if (!answer.ok) throw 0;
    return answer.json();
  }

  async function check() {
    if (box.open) {
      // Something started meanwhile, maybe from another window: step aside.
      if (!ask.hidden && (await state()).busy && !ask.hidden) box.close();
      return;
    }
    if (document.hidden || Date.now() < next || writing()) return;
    const left = lastClosed() + every * 1000 - Date.now();
    if (left > 0) {
      next = Date.now() + Math.min(left, every * 1000);
      return;
    }
    const { wait, busy } = await state();
    if (busy) return;
    if (wait === null || wait > 0) {
      next = Date.now() + Math.min(wait ?? 60, 60) * 1000;
      return;
    }
    if (document.hidden || writing()) return;
    ask.hidden = false;
    inside.hidden = true;
    box.showModal();
  }

  box.addEventListener("close", () => {
    closed = Date.now();
    next = 0;
    try { localStorage.setItem(NAME, closed); } catch {}
    inside.querySelector("iframe")?.remove();
  });
  box.querySelectorAll("[data-close]").forEach(button =>
    button.addEventListener("click", () => box.close()));
  // The link opens its new window first.
  document.getElementById("popup-donate").addEventListener("click", () =>
    setTimeout(() => box.close()));
  document.getElementById("popup-done").addEventListener("click", () => {
    const frame = document.createElement("iframe");
    frame.title = document.getElementById("popup-done").textContent;
    frame.allow = "clipboard-write";
    frame.src = page;
    frame.addEventListener("load", () => {
      try {
        frame.contentWindow.addEventListener("keydown", event => {
          if (event.key === "Escape") box.close();
        });
      } catch {}
    });
    inside.append(frame);
    ask.hidden = true;
    inside.hidden = false;
  });

  (async () => {
    for (;;) {
      try { await check(); } catch {}
      await new Promise(resolve => setTimeout(resolve, TICK));
    }
  })();
})();
