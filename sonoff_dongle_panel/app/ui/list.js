// Keeps the list updated in place. Everything that comes from the network is set as
// text or as an attribute, never as HTML.
(() => {
  const list = document.getElementById("list");
  const count = document.getElementById("count");
  const searching = document.getElementById("searching");
  const template = document.getElementById("card");
  let last = JSON.stringify(DATA);

  const set = (node, value) => {
    if (node.textContent !== value) node.textContent = value;
  };
  const link = (node, address) => {
    if (node.getAttribute("href") === address) return;
    if (address) {
      node.href = address;
      node.removeAttribute("aria-disabled");
    } else {
      node.removeAttribute("href");
      node.setAttribute("aria-disabled", "true");
    }
  };

  function create(item) {
    const card = template.content.firstElementChild.cloneNode(true);
    card.dataset.id = item.id;
    return card;
  }

  function picture(card, item) {
    const wanted = item.photo || item.brand;
    if (card.dataset.picture === wanted) return;
    card.dataset.picture = wanted;
    const box = card.querySelector(".pic");
    const drawing = () => {
      const source = document.getElementById("drawing-" + item.brand);
      box.replaceChildren(document.importNode(source.content, true));
    };
    if (!item.photo) return drawing();
    const photo = new Image();
    photo.alt = "";
    photo.onerror = drawing;
    photo.src = item.photo;
    box.replaceChildren(photo);
  }

  function update(card, item) {
    const off = item.state === "off";
    const part = name => card.querySelector(`[data-part="${name}"]`);
    card.className = `card ${item.brand}${item.state === "online" ? "" : " " + item.state}`;
    picture(card, item);
    set(part("title"), item.model || item.name);
    set(part("brand"), item.brandName);
    set(part("state"), TEXT["state_" + item.state]);
    set(part("name"), item.name);
    part("name").hidden = part("name-label").hidden = item.name === item.model;
    set(part("ip-label"), off ? TEXT.last_address : TEXT.address);
    set(part("ip"), item.ip);
    part("net").hidden = !item.light;
    if (item.light) {
      link(part("net"), item.radio);
      part("light").className = "light " + item.light;
      set(part("light"), TEXT["light_" + item.light]);
    }
    const note = off ? TEXT.off_note : item.details ? TEXT.unknown_note : item.manage ? TEXT.manage_note : "";
    set(part("note"), note);
    part("note").hidden = !note;
    part("note").classList.toggle("unknown", Boolean(item.details) && !off);
    link(part("open"), off ? null : item.open);
    part("open").hidden = Boolean(item.details);
    part("copy").hidden = !item.details;
    if (part("details").value !== item.details) {
      part("details").value = item.details;
      part("details").hidden = true;
      set(part("copied"), "");
    }
    part("manage").hidden = !item.manage;
    if (item.manage) link(part("manage"), item.manage);
  }

  let working = false; // Remote Router Mirror is being installed or started

  function render({ items, donated, router, analysis }) {
    if (analysis) window.panelAnalysis?.(analysis);
    if (router) working = Boolean(window.panelRouter?.(router));
    document.getElementById("donate").hidden = donated;
    document.querySelectorAll("[data-first]").forEach(node => { node.hidden = donated; });
    document.getElementById("donated").hidden = !donated;
    const cards = new Map([...list.children].map(card => [card.dataset.id, card]));
    items.forEach((item, position) => {
      const card = cards.get(item.id) || create(item);
      cards.delete(item.id);
      update(card, item);
      if (list.children[position] !== card) {
        list.insertBefore(card, list.children[position] || null);
      }
    });
    cards.forEach(card => card.remove());
    searching.hidden = items.length > 0;
    const online = items.filter(item => item.state === "online").length;
    const waiting = items.some(item => item.state === "wait");
    let found = (items.length === 1 ? TEXT.found_one : TEXT.found).replace("{n}", items.length);
    if (!waiting && online < items.length) {
      found += ", " + TEXT.found_online.replace("{n}", online);
    }
    set(count, items.length ? `${found}. ${TEXT.auto_list}` : TEXT.auto_list);
  }

  async function refresh() {
    if (document.hidden) return;
    try {
      const response = await fetch(LIST_URL, { cache: "no-store" });
      if (!response.ok) return;
      const text = await response.text();
      if (text === last) return;
      render(JSON.parse(text));
      last = text;
    } catch {}
  }

  // Inside Home Assistant, move its own page instead of loading it again.
  list.addEventListener("click", event => {
    const manage = event.target.closest('[data-part="manage"]');
    if (!manage || window.parent === window) return;
    event.preventDefault();
    window.parent.postMessage(
      { type: "home-assistant/navigate", path: manage.getAttribute("href") },
      location.origin
    );
  });

  // The old way first: it also works without https and inside the phone app.
  list.addEventListener("click", async event => {
    const button = event.target.closest('[data-part="copy"]');
    if (!button) return;
    const card = button.closest(".card");
    const box = card.querySelector('[data-part="details"]');
    const said = card.querySelector('[data-part="copied"]');
    const select = () => {
      box.hidden = false;
      box.focus({ preventScroll: true });
      box.select();
      box.setSelectionRange(0, box.value.length);
    };
    let done = false;
    said.textContent = "";
    select();
    try { done = document.execCommand("copy"); } catch {}
    if (!done) try {
      await navigator.clipboard.writeText(box.value);
      done = true;
    } catch {}
    if (done) button.focus({ preventScroll: true });
    else select();
    // What was copied stays readable.
    said.textContent = done ? TEXT.details_copied : TEXT.mail_manual;
  });

  render(DATA);
  let next = () => {};
  // Now, without waiting: the message about donations calls it as soon as the code is good.
  window.panelRefresh = () => next();
  document.addEventListener("visibilitychange", () => next());
  addEventListener("pageshow", event => { if (event.persisted) next(); });
  (async () => {
    for (;;) {
      await refresh();
      await new Promise(resolve => {
        next = resolve;
        setTimeout(resolve, working ? 1500 : 5000);
      });
    }
  })();
})();
