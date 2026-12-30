// The radio analysis. Names of networks and devices are only ever set as text.
(() => {
  const $ = id => document.getElementById(id);
  const SVG = "http://www.w3.org/2000/svg";
  const KINDS = ["no_route", "no_ack", "channel", "buffer", "timeout"];
  let data = null, last = "", chosen = "", rows = [], edited = false, busy = false;

  const t = (key, ...values) =>
    (TEXT[key] ?? key).replace(/\{(\d)\}/g, (_, i) => values[i] ?? "");
  const number = (value, digits = 1) =>
    new Intl.NumberFormat(LANG, { maximumFractionDigits: digits }).format(value);
  // Times of a log are already local: never convert them.
  const date = text => new Date(text).toLocaleString(LANG, { dateStyle: "short", timeStyle: "short" });

  function el(tag, text, cls, ...children) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (cls) node.className = cls;
    node.append(...children);
    return node;
  }
  function draw(tag, attributes, text) {
    const node = document.createElementNS(SVG, tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function table(heads, lines) {
    const head = el("tr"), body = el("tbody");
    heads.forEach(([text, n]) => head.append(el("th", text, n ? "n" : "")));
    head.querySelectorAll("th").forEach(th => { th.scope = "col"; });
    for (const line of lines) {
      const row = el("tr");
      line.forEach((text, i) => row.append(el("td", String(text), heads[i][1] ? "n" : "")));
      body.append(row);
    }
    return el("div", "", "scroll", el("table", "", "", el("thead", "", "", head), body));
  }
  function details(id, content) {
    const box = el("details", "", "", el("summary", t("table")), content);
    box.dataset.keep = id;
    return box;
  }

  // One tooltip for every chart: mouse, finger and keyboard.
  const tip = $("tip");
  function hint(node, text) {
    node.setAttribute("tabindex", "0");
    node.setAttribute("role", "img");
    node.setAttribute("aria-label", text.replaceAll("\n", ", "));
    const show = () => {
      tip.textContent = text;
      tip.hidden = false;
      const box = node.getBoundingClientRect();
      const left = box.left + box.width / 2 - tip.offsetWidth / 2;
      tip.style.left = Math.max(8, Math.min(left, innerWidth - tip.offsetWidth - 8)) + "px";
      tip.style.top = Math.max(8, box.top - tip.offsetHeight - 8) + "px";
    };
    const hide = () => { tip.hidden = true; };
    node.addEventListener("pointerenter", show);
    node.addEventListener("focus", show);
    node.addEventListener("pointerleave", hide);
    node.addEventListener("blur", hide);
  }
  addEventListener("scroll", () => { tip.hidden = true; }, true);

  // Bars from the baseline, with only the far end rounded.
  function bar(x, y, width, height, cls) {
    const r = Math.min(4, height, width / 2);
    return draw("path", {
      class: cls,
      d: `M${x} ${y + height}V${y + r}q0 ${-r} ${r} ${-r}H${x + width - r}q${r} 0 ${r} ${r}V${y + height}Z`,
    });
  }
  function hatch() {
    const pattern = draw("pattern", {
      id: "hatch", width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)",
    });
    pattern.append(draw("rect", { width: 2, height: 6, fill: "var(--brand)" }));
    const defs = draw("defs", {});
    defs.append(pattern);
    return defs;
  }
  function plot(label, items, top, mark, unit) {
    // Narrow screens get a narrower drawing, so that the text stays readable.
    const W = Math.max(300, Math.min(760, document.querySelector("main").clientWidth - 40));
    const H = 210, left = 34, base = H - 24, high = base - 22;
    const svg = draw("svg", { class: "plot", viewBox: `0 0 ${W} ${H}`, role: "group", "aria-label": label });
    svg.append(hatch());
    for (const part of [0, 0.5, 1]) {
      const y = base - high * part;
      if (part === 0.5 && top < 2) continue;
      svg.append(draw("line", { class: "grid", x1: left, x2: W, y1: y, y2: y }),
        draw("text", { x: left - 6, y: y + 4, "text-anchor": "end" }, number(top * part) + unit));
    }
    const slot = (W - left) / items.length, width = Math.min(24, Math.max(3, slot - 2));
    const every = Math.ceil(24 / slot);
    items.forEach((item, i) => {
      const x = left + slot * i, at = x + (slot - width) / 2;
      const mine = item.key === mark;
      if (mine) svg.append(draw("rect", { class: "mine", x, y: base - high - 18, width: slot, height: high + 18, rx: 4 }));
      const solid = high * Math.min(1, item.value / top), all = high * Math.min(1, item.more / top);
      if (all > solid) svg.append(bar(at, base - all, width, all - (solid ? solid + 2 : 0), "maybe"));
      if (solid) svg.append(bar(at, base - solid, width, solid, "bar"));
      if (i % every === 0 || mine) {
        svg.append(draw("text", { x: x + slot / 2, y: H - 6, "text-anchor": "middle", class: mine ? "strong" : "" }, item.label));
      }
      const hit = draw("rect", { class: "hit", x, y: base - high - 18, width: slot, height: high + 18 });
      hint(hit, item.tip);
      svg.append(hit);
    });
    return svg;
  }

  const netName = network => network.name ||
    t(data.wifi.source === "manual" ? "manual_name" : "hidden");
  const radio = () => data.radios.find(r => r.id === chosen) || data.radios[0];

  function drawCan(box) {
    const list = el("ul", "", "items");
    for (const { id, ok, why } of data.can) {
      const row = el("li", "", "", el("div", "", "line",
        el("strong", t("can_" + id)), el("span", t(ok ? "yes" : "no"), ok ? "tag ok" : "tag")));
      if (!ok) row.append(el("span", t("why_" + why), "note"));
      if (id === "antennas") {
        for (const a of data.antennas) {
          const parts = [a.system ? t("used_by", a.system) : t("unused")];
          parts.push(`${t("chip")}: ${a.chip || t("unknown_value")}`);
          parts.push(`${t("firmware")}: ${a.firmware || t("unknown_value")}`);
          row.append(el("span", `${a.brand} ${a.model || a.name}. ${parts.join(". ")}.`, "note"));
        }
      }
      list.append(row);
    }
    box.append(el("h2", t("can")), list, el("p", t("computer", data.arch), "note"));
  }

  function drawDiagnosis(box, r) {
    const d = r.diagnosis;
    box.append(el("h2", t("diagnosis")));
    if (r.system) {
      const antenna = data.antennas.find(a => a.id === r.antenna);
      const facts = el("dl", "", "facts");
      const fact = (name, value) => facts.append(el("dt", t(name)), el("dd", value || t("unknown_value")));
      fact("system", [r.system, r.version].filter(Boolean).join(" "));
      fact("zigbee_channel", r.channel && String(r.channel));
      fact("connection", antenna ? `${antenna.brand} ${antenna.model || antenna.name}` : r.connection && t(r.connection));
      fact("chip", r.chip);
      fact("firmware", r.firmware);
      box.append(facts);
      if (r.online === false) box.append(el("p", t("offline"), "note"));
      if (r.experimental) {
        box.append(el("p", "", "note", el("span", t("experimental"), "tag"), " " + t("experimental_text")));
      }
    }
    box.append(el("h3", t(d.summary)));
    if (d.causes.length) {
      const list = el("ul", "", "items");
      for (const c of d.causes) {
        const row = el("li", "", "", el("div", "", "line", el("strong", t("c_" + c.cause)),
          el("span", t("level_" + c.level), c.level === "probable" ? "tag bad" : "tag")));
        for (const [key, ...values] of c.proof) {
          if (key.startsWith("p_wifi")) values[0] = values[0] || t("hidden");
          row.append(el("span", t(key, ...values)));
        }
        list.append(row);
      }
      box.append(list, el("p", t("levels"), "note"));
    }
    for (const [key] of d.notes) box.append(el("p", t(key)));
    if (d.advice.length) {
      const list = el("ol", "", "advice");
      for (const [key, ...values] of d.advice) {
        const row = el("li", t(key, ...values));
        if (key === "a_zigbee") row.append(el("div", t("repair"), "note"));
        list.append(row);
      }
      box.append(el("h3", t("advice")), list, el("p", t("own"), "note"));
    }
  }

  function drawChannels(box, r) {
    const { networks, channels, source } = data.wifi, byHand = source === "manual";
    box.hidden = !channels.length;
    if (box.hidden) return;
    const label = t(byHand ? "chart_count" : "chart"), unit = byHand ? "" : "%";
    const items = channels.map(c => {
      const more = byHand ? c.sure + c.maybe : Math.max(c.sure, c.maybe);
      const names = c.networks.slice(0, 5).map(([i, sure]) =>
        `${netName(networks[i])} (${networks[i].channel})${sure ? "" : ", 40 MHz"}`);
      if (c.networks.length > 5) names.push("…");
      return {
        key: c.channel, label: String(c.channel), value: c.sure, more,
        tip: [`Zigbee ${c.channel}: ${c.sure}${unit}${more > c.sure ? ` (40 MHz: ${more}${unit})` : ""}`, ...names].join("\n"),
      };
    });
    const top = byHand ? Math.max(1, ...items.map(i => i.more)) : 100;
    const swatch = (cls, text) => {
      const svg = draw("svg", { viewBox: "0 0 16 12", "aria-hidden": "true" });
      svg.append(draw("rect", { class: cls, width: 16, height: 12, rx: 3 }));
      const holder = el("span");
      holder.append(svg, text);
      return holder;
    };
    const legend = el("div", "", "legend");
    legend.append(swatch("bar", t("sure")), swatch("maybe", t("maybe")));
    if (r.channel) legend.append(swatch("mine", `${t("yours")}: ${r.channel}`));
    legend.querySelectorAll("svg").forEach(s => s.classList.add("plot"));
    box.append(el("h2", t("channels")), el("p", label), plot(label, items, top, r.channel, unit), legend);
    if (r.channel && !byHand) {
      const s = r.suspect, n = s && networks[s.index];
      box.append(el("p", s ? t("worst", netName(n), n.channel, `${n.signal}%${s.sure ? "" : " (40 MHz)"}`) : t("none_worst"), "strongest"));
    }
    if (!byHand) box.append(el("p", t("width_note"), "note"), el("p", t("place"), "note"));
    box.append(el("h3", t("wifi_list")));
    if (!networks.length) return box.append(el("p", t("no_wifi")));
    const over = i => {
      const found = channels.find(c => c.channel === r.channel)?.networks.find(([n]) => n === i);
      return !r.channel ? "-" : t(found ? (found[1] ? "over_yes" : "over_maybe") : "over_no");
    };
    box.append(table(
      [[t("col_network")], [t("col_channel"), 1], byHand ? [t("col_width"), 1] : [t("col_signal"), 1], [t("col_over")]],
      networks.map((n, i) => [netName(n), n.channel, byHand ? `${n.width} MHz` : `${n.signal}% (${n.seen}/${data.wifi.measured})`, over(i)]),
    ));
  }

  function drawErrors(box, r) {
    const e = r.errors;
    box.hidden = !r.system;
    if (box.hidden) return;
    box.append(el("h2", t("errors")));
    if (!e) return box.append(el("p", t("why_" + r.why)));
    if (e.first) box.append(el("p", t("period", date(e.first), date(e.last)), "note"));
    if (e.hours.length && e.seconds < 3600) box.append(el("p", t("short")));
    if (["error", "warning"].includes(r.level)) box.append(el("p", t("low_level"), "note"));
    if (!e.total) return box.append(el("p", t("no_errors")));
    const kinds = KINDS.filter(k => e.kinds[k]);
    box.append(table([[t("kind")], [t("total"), 1]],
      kinds.map(k => [`${t("k_" + k)} (${t(`k_${k}_code`)})`, e.kinds[k]])));
    if (e.hours.length) {
      const items = e.hours.map(h => {
        const total = Object.values(h.kinds).reduce((a, b) => a + b, 0);
        return {
          key: h.hour, label: h.hour.slice(11, 13), value: total, more: total,
          tip: [`${date(h.hour)}: ${total}`, ...kinds.filter(k => h.kinds[k]).map(k => `${t("k_" + k)}: ${h.kinds[k]}`)].join("\n"),
        };
      });
      // Even, so that the line in the middle is a whole number.
      const most = 2 * Math.ceil(Math.max(1, ...items.map(i => i.value)) / 2);
      box.append(el("h3", t("hours")), plot(t("hours"), items, most, null, ""),
        details("hours", table([[t("hour")], ...kinds.map(k => [t("k_" + k), 1])],
          e.hours.map(h => [date(h.hour), ...kinds.map(k => h.kinds[k] || 0)]))));
    } else if (r.system === "ZHA") box.append(el("p", t("zha_hours"), "note"));
    if (e.undated) box.append(el("p", t("undated", e.undated), "note"));
    if (e.devices.length) {
      box.append(table([[t("device")], [t("total"), 1], ...kinds.map(k => [t("k_" + k), 1])],
        e.devices.map(d => [d.name, d.total, ...kinds.map(k => d.kinds[k] || 0)])));
    }
  }

  function drawTalk(box, r) {
    box.hidden = !r.system;
    if (box.hidden) return;
    box.append(el("h2", t("talk")));
    if (!r.talk) return box.append(el("p", t("why_" + r.talk_why)));
    box.append(el("p", `${t("typical", number(r.talk.typical * 60, 2))} ${t("from_" + r.talk_from)}`, "note"),
      table([[t("device")], [t("rate"), 1], [""]],
        r.talk.devices.map(d => [d.name, number(d.rate * 60, 2), d.much ? t("much") : ""])));
  }

  function select(values, value, label) {
    const box = el("select");
    for (const [v, text] of values) {
      const option = el("option", text);
      option.value = v;
      box.append(option);
    }
    box.value = value;
    return [el("label", label, "", box), box];
  }
  function drawForm() {
    $("ask").replaceChildren(...data.radios.filter(r => r.ask_channel).map(r => {
      const values = [["", t("choose_channel")], ...Array.from({ length: 16 }, (_, i) => [i + 11, i + 11])];
      const [label, box] = select(values, r.channel || "", `${t("zigbee_channel")} ${r.name || r.system}`);
      box.dataset.radio = r.id;
      return label;
    }));
    $("rows").replaceChildren(...rows.map(row => {
      const [one, channel] = select(Array.from({ length: 14 }, (_, i) => [i + 1, i + 1]), row.channel, t("col_channel"));
      const [two, width] = select([[20, "20 MHz"], [40, "40 MHz"]], row.width, t("col_width"));
      channel.onchange = () => { row.channel = Number(channel.value); };
      width.onchange = () => { row.width = Number(width.value); };
      const remove = el("button", t("remove"), "btn alt");
      remove.type = "button";
      remove.onclick = () => { rows = rows.filter(r => r !== row); edited = true; fields(); };
      return el("div", "", "pair", one, two, remove);
    }));
  }
  function fields() {
    // Adding a row must not lose a channel already chosen above.
    const chosenNow = new Map([...$("ask").querySelectorAll("select")].map(s => [s.dataset.radio, s.value]));
    drawForm();
    for (const box of $("ask").querySelectorAll("select")) {
      if (chosenNow.get(box.dataset.radio)) box.value = chosenNow.get(box.dataset.radio);
    }
  }

  function render() {
    const r = radio();
    chosen = r.id;
    tip.hidden = true;
    const running = Boolean(data.step);
    $("start").disabled = running || busy;
    $("start").textContent = t(data.finished ? "again" : "start");
    $("progress").hidden = !running;
    $("progress").value = { detect: 0, logs: 1, wifi: 2 + data.done }[data.step] ?? 0;
    $("step").textContent = running
      ? t("step_" + data.step, Math.min(data.done + 1, data.measures), data.measures)
      : data.finished ? t("finished", date(data.finished * 1000)) : t("time");
    $("pick").hidden = data.radios.length < 2;
    $("which").replaceChildren(...data.radios.map(x => {
      const option = el("option", [x.system || t("unnamed"), x.name].filter(Boolean).join(" "));
      option.value = x.id;
      return option;
    }));
    $("which").value = chosen;
    const open = new Set([...document.querySelectorAll("details[data-keep][open]")].map(d => d.dataset.keep));
    const parts = { diagnosis: drawDiagnosis, channels: drawChannels, errors: drawErrors, talk: drawTalk, can: drawCan };
    for (const [id, fill] of Object.entries(parts)) {
      $(id).replaceChildren();
      fill($(id), r);
    }
    document.querySelectorAll("details[data-keep]").forEach(d => { d.open = open.has(d.dataset.keep); });
    if (!edited) {
      if (!rows.length && data.wifi.source === "manual") {
        rows = data.wifi.networks.map(({ channel, width }) => ({ channel, width }));
      }
      drawForm();
    }
  }
  function take(text) {
    if (text === last) return;
    data = JSON.parse(text);
    last = text;
    render();
  }
  async function refresh() {
    try {
      const answer = await fetch(BASE + "/data", { cache: "no-store" });
      if (answer.status === 403) $("step").textContent = t("refused");
      else if (!answer.ok) throw 0;
      else take(await answer.text());
    } catch {
      $("step").textContent = t("lost");
      last = "";
    }
  }
  const post = (path, body) => fetch(BASE + path, {
    method: "POST", cache: "no-store", body, headers: { "X-Panel-Radio": "1", "Content-Type": "application/json" },
  });

  $("start").addEventListener("click", async () => {
    busy = true;
    $("start").disabled = true;
    try {
      const answer = await post("/start", "");
      if (!answer.ok) throw 0;
      busy = false;
      take(await answer.text());
    } catch { $("step").textContent = t("lost"); last = ""; } finally { busy = false; }
  });
  $("which").addEventListener("change", event => { chosen = event.target.value; render(); });
  $("form").addEventListener("change", () => { edited = true; });
  $("add").addEventListener("click", () => {
    if (rows.length < 30) rows.push({ channel: 1, width: 20 });
    edited = true;
    fields();
  });
  $("form").addEventListener("submit", async event => {
    event.preventDefault();
    const channels = {};
    for (const box of $("ask").querySelectorAll("select")) if (box.value) channels[box.dataset.radio] = Number(box.value);
    try {
      const answer = await post("/manual", JSON.stringify({ channels, networks: rows }));
      if (!answer.ok) throw 0;
      edited = false;
      take(await answer.text());
      $("said").textContent = t("saved");
    } catch { $("said").textContent = t("not_saved"); }
  });
  let width = innerWidth;
  addEventListener("resize", () => { if (data && innerWidth !== width) { width = innerWidth; render(); } });

  (async () => {
    for (;;) {
      if (!document.hidden) await refresh();
      await new Promise(resolve => setTimeout(resolve, data?.step ? 1500 : 6000));
    }
  })();
})();
