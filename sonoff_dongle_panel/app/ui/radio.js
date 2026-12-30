// The radio analysis. Names of networks and devices are only ever set as text.
(() => {
  const $ = id => document.getElementById(id);
  const SVG = "http://www.w3.org/2000/svg";
  const KINDS = ["no_route", "no_ack", "channel", "buffer", "timeout"];
  const NOTICES = ["r_expired", "r_return", "r_direct", "r_source", "r_none", "r_other"];
  let data = null, last = "", chosen = "", rows = [], edited = false, busy = false;

  const t = (key, ...values) =>
    (TEXT[key] ?? key).replace(/\{(\d)\}/g, (_, i) => values[i] ?? "");
  const number = (value, digits = 1) =>
    new Intl.NumberFormat(LANG, { maximumFractionDigits: digits }).format(value);
  // Times of a log are already local: never convert them.
  const date = text => new Date(text).toLocaleString(LANG, { dateStyle: "short", timeStyle: "short" });

  function duration(seconds) {
    const [size, unit] = seconds < 3600 ? [60, "minute"] : seconds < 172800 ? [3600, "hour"] : [86400, "day"];
    return new Intl.NumberFormat(LANG, { style: "unit", unit, unitDisplay: "long" }).format(Math.floor(seconds / size));
  }
  // "Errors since the restart of ... (3 hours)", or the same without errors.
  function since(e) {
    const from = t("since_" + e.why, e.since && date(e.since));
    return t(e.total ? "counted" : "quiet", from) + (e.since ? ` (${duration(e.seconds)})` : "") + (e.total ? "" : ".");
  }
  const early = e => e.total ? "" : e.partial ? t("early_zha") : e.early ? t("early") : "";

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
  // Never only a colour: the mark in the circle and the words say the same.
  const light = (level, text) => el("span", text, `light ${level}`);
  // marks: for each row, its colour and the words for it, or nothing.
  function table(heads, lines, marks = []) {
    const head = el("tr"), body = el("tbody");
    heads.forEach(([text, n]) => head.append(el("th", text, n ? "n" : "")));
    head.querySelectorAll("th").forEach(th => { th.scope = "col"; });
    lines.forEach((line, n) => {
      const row = el("tr", "", marks[n] ? `on ${marks[n][0]}` : "");
      line.forEach((text, i) => row.append(el("td", String(text), heads[i][1] ? "n" : "")));
      if (marks[n]) row.firstChild.append(light(...marks[n]));
      body.append(row);
    });
    return el("div", "", "scroll", el("table", "", "", el("thead", "", "", head), body));
  }
  function details(id, title, ...content) {
    const box = el("details", "", "", el("summary", title), ...content);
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
    const defs = draw("defs", {});
    for (const [id, fill] of [["hatch", "--brand"], ["hatch-missing", "--soft"], ["hatch-red", "--red-bar"], ["hatch-yellow", "--yellow-bar"]]) {
      const pattern = draw("pattern", { id, width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" });
      pattern.append(draw("rect", { width: 2, height: 6, fill: `var(${fill})` }));
      defs.append(pattern);
    }
    return defs;
  }
  // lanes: one line under the bars for each of the user's networks, with a mark on its channel.
  function plot(label, items, top, mark, unit, lanes = []) {
    // Narrow screens get a narrower drawing, so that the text stays readable.
    const W = Math.max(300, Math.min(760, document.querySelector("main").clientWidth - 40));
    // Without values (top 0) only the channels are drawn.
    const H = top ? 210 : 74, left = 34, base = H - 24, high = base - 22;
    const svg = draw("svg", { class: "plot", viewBox: `0 0 ${W} ${H + lanes.length * 22}`, role: "group", "aria-label": label });
    svg.append(hatch());
    for (const part of top ? [0, 0.5, 1] : []) {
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
      if (item.missing) svg.append(draw("rect", { class: "missing", x, y: base - high, width: slot, height: high }));
      if (mine) svg.append(draw("rect", { class: "mine", x, y: base - high - 18, width: slot, height: high + 18, rx: 4 }));
      const solid = high * Math.min(1, item.value / top), all = high * Math.min(1, item.more / top);
      if (all > solid) svg.append(bar(at, base - all, width, all - (solid ? solid + 2 : 0), `maybe ${item.level || ""}`));
      if (solid) svg.append(bar(at, base - solid, width, solid, `bar ${item.level || ""}`));
      if (item.level === "red") svg.append(draw("text", { class: "alarm", x: x + slot / 2, y: base - all - 5, "text-anchor": "middle" }, "!"));
      if (i % every === 0 || mine) {
        svg.append(draw("text", { x: x + slot / 2, y: H - 6, "text-anchor": "middle", class: mine ? "strong" : "" }, item.label));
      }
      const hit = draw("rect", { class: "hit", x, y: base - high - 18, width: slot, height: high + 18 });
      hint(hit, item.tip);
      svg.append(hit);
    });
    lanes.forEach((lane, row) => {
      const x = left + slot * (items.findIndex(i => i.key === lane.key) + 0.5), y = H + 10 + row * 22;
      const right = x < left + (W - left) / 2, cls = lane.thread ? "own thread" : "own";
      svg.append(
        lane.thread ? draw("rect", { class: cls, x: x - 5, y: y - 5, width: 10, height: 10, rx: 2 })
          : draw("circle", { class: cls, cx: x, cy: y, r: 5.5 }),
        draw("text", { class: "lane", x: right ? x + 11 : x - 11, y: y + 4, "text-anchor": right ? "start" : "end" }, lane.text));
    });
    return svg;
  }

  function swatch(cls, text) {
    const svg = draw("svg", { class: "plot", viewBox: "0 0 16 12", "aria-hidden": "true" });
    svg.append(draw("rect", { class: cls, width: 16, height: 12, rx: 3 }));
    return el("span", "", "", svg, text);
  }

  const netName = network => network.name ||
    t(data.wifi.source === "manual" ? "manual_name" : "hidden");
  const short = text => text.length > 32 ? text.slice(0, 31) + "…" : text;
  function radioName(r) {
    const antenna = data.antennas.find(a => a.id === r.antenna);
    return ([r.system, r.name].filter(Boolean).join(" ") || t("unnamed")) + (antenna ? ` (${antenna.model || antenna.name})` : "");
  }
  const ownName = network => network.kind === "thread" ? [t("thread"), network.name].filter(Boolean).join(" ")
    : radioName(data.radios.find(r => r.id === network.id));
  function moment(text) {
    const when = new Date(text), time = when.toLocaleTimeString(LANG, { hour: "2-digit", minute: "2-digit" });
    if (when.toDateString() === new Date().toDateString()) return t("at_today", time);
    return t("at_day", when.toLocaleDateString(LANG, { day: "numeric", month: "long" }), time);
  }
  // Values from the app: a name (or none), a time, a length of time or a number.
  const said = ([key, ...values]) => t(key, ...values.map(v =>
    v === "" ? t("some_device") : typeof v !== "object" ? v : v.at ? moment(v.at) : duration(v.for)));
  const radio = () => data.radios.find(r => r.id === chosen) || data.radios[0];

  function drawState() {
    const box = $("state"), focused = document.activeElement?.dataset.radioState;
    box.replaceChildren(...data.radios.map(r => {
      const s = r.status, parts = [light(s.level, t("l_" + s.level)), el("strong", radioName(r)),
        ...s.say.map(line => el("span", said(line))), ...s.do.map(line => el("span", said(line), "todo")),
        el("span", `${t("details")} →`, "more")];
      const button = el("button", "", `state-box ${s.level}`, ...parts);
      button.type = "button";
      button.dataset.radioState = r.id;
      button.addEventListener("click", () => {
        chosen = r.id;
        render();
        const target = $(s.to).hidden ? $("diagnosis") : $(s.to);
        target.tabIndex = -1;
        target.focus({ preventScroll: true });
        target.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
      });
      return button;
    }));
    if (focused) box.querySelector(`[data-radio-state="${focused}"]`)?.focus({ preventScroll: true });
  }

  function drawCan(box) {
    const list = el("ul", "", "items");
    for (const { id, state, why } of data.can) {
      const row = el("li", "", "", el("div", "", "line",
        el("strong", t("can_" + id)), el("span", t(state), state === "yes" ? "tag ok" : "tag")));
      if (why) row.append(el("span", t("why_" + why), "note"));
      if (id === "antennas") {
        for (const a of data.antennas) {
          const parts = [a.system ? t("used_by", a.system) : t("unused")];
          parts.push(`${t("chip")}: ${a.chip || t(a.chip_later ? "chip_later" : "unknown_value")}`);
          if (a.firmware_type) parts.push(`${t("firmware_type")}: ${a.firmware_type}`);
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
      fact("chip", r.chip || r.chip_later && t("chip_later"));
      fact("firmware_type", r.firmware_type);
      fact("firmware", r.firmware);
      box.append(facts);
      if (r.online === false && r.system !== "ZHA") box.append(el("p", t("offline"), "note"));
      if (r.experimental) {
        box.append(el("p", "", "note", el("span", t("experimental"), "tag"), " " + t("experimental_text")));
      }
    }
    if (r.errors && !r.errors.total) {
      box.append(el("p", since(r.errors)));
      if (early(r.errors)) box.append(el("p", early(r.errors)));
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
    for (const [key, ...values] of d.notes) box.append(el("p", t(key, ...values)));
    for (const part of ["advice", "later"]) {
      if (!d[part].length) continue;
      const list = el("ol", "", "advice");
      for (const [key, ...values] of d[part]) {
        const row = el("li", t(key, ...values));
        if (key === "a_zigbee") row.append(el("div", t("repair"), "note"));
        list.append(row);
      }
      box.append(el("h3", t(part)), list);
    }
    if (d.advice.length || d.later.length) box.append(el("p", t("own"), "note"));
  }

  function drawChannels(box, r) {
    const { networks, channels, source } = data.wifi, byHand = source === "manual";
    box.hidden = !source && !data.own.length;
    if (box.hidden) return;
    const label = t(!source ? "own_networks" : byHand ? "chart_count" : "chart"), unit = byHand ? "" : "%";
    const items = channels.map(c => {
      const more = byHand ? c.sure + c.maybe : Math.max(c.sure, c.maybe);
      const names = c.networks.slice(0, 5).map(([i, sure]) =>
        `${netName(networks[i])} (${networks[i].channel})${sure ? "" : `, ${t("only40")}`}`);
      if (c.networks.length > 5) names.push("…");
      return {
        key: c.channel, label: String(c.channel), value: c.sure, more,
        tip: !source ? `Zigbee ${c.channel}` : [`Zigbee ${c.channel}: ${c.sure}${unit}${more > c.sure ? ` (${more}${unit} ${t("only40")})` : ""}`, ...names].join("\n"),
      };
    });
    const top = !source ? 0 : byHand ? Math.max(1, ...items.map(i => i.more)) : 100;
    const lanes = data.own.map(n => ({ key: n.channel, thread: n.kind === "thread", text: short(`${ownName(n)}: ${n.channel}`) }));
    const legend = el("div", "", "legend", ...(source ? [swatch("bar", t("sure")), swatch("maybe", t("maybe"))] : []));
    if (r.channel) legend.append(swatch("mine", `${t("yours")}: ${r.channel}`));
    box.append(el("h2", t("channels")), el("p", label), plot(label, items, top, r.channel, unit, lanes), legend);
    for (const { a, b, same } of data.close) {
      const one = data.own[a], two = data.own[b];
      box.append(el("p", t(same ? "close_same" : "close_near", ownName(one), ownName(two), one.channel, two.channel), "warn"));
    }
    if (!source) return box.append(el("p", t("unmeasured"), "note"));
    if (r.channel && !byHand) {
      const s = r.suspect, n = s && networks[s.index];
      box.append(el("p", s ? t("worst", netName(n), n.channel, `${n.signal}%${s.sure ? "" : `, ${t("only40")}`}`) : t("none_worst"), "strongest"));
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
      networks.map((n, i) => [netName(n), n.channel, byHand ? (n.width ? `${n.width} MHz` : t("both_widths")) : `${n.signal}% (${n.seen}/${data.wifi.measured})`, over(i)]),
    ));
  }

  // Totals by kind and by device: the same for the recent errors and for the history.
  function counts(e) {
    const kinds = KINDS.filter(k => e.kinds[k]);
    const parts = [table([[t("kind")], [t("total"), 1]],
      kinds.map(k => [`${t("k_" + k)} (${t(`k_${k}_code`)})`, e.kinds[k]]))];
    if (e.devices.length) {
      parts.push(table([[t("device")], [t("total"), 1], ...kinds.map(k => [t("k_" + k), 1])],
        e.devices.map(d => [d.name, d.total, ...kinds.map(k => d.kinds[k] || 0)]),
        e.devices.map(d => [d.level, t(d.level === "red" ? "in_hour" : "older")])));
    }
    return parts;
  }
  function noticeTables(n) {
    const kinds = NOTICES.filter(k => n.kinds[k]);
    return [table([[t("notice")], [t("total"), 1]], kinds.map(k => [t(k), n.kinds[k]])),
      ...(n.devices.length ? [table([[t("device")], [t("total"), 1]], n.devices.map(d => [d.name, d.total]))] : [])];
  }
  function drawUnreachable(box, r) {
    if (r.system !== "ZHA") return;
    if (!r.unreachable.length) return box.append(el("p", t("all_reachable")));
    box.append(el("h3", t("unreachable", r.unreachable.length)), table([[t("device")], [t("last_seen")]],
      r.unreachable.map(d => [d.name, /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$/.test(d.seen) ? date(d.seen) : "-"])));
  }
  function drawErrors(box, r) {
    const e = r.errors;
    box.hidden = !r.system;
    if (box.hidden) return;
    box.append(el("h2", t("errors")));
    drawUnreachable(box, r);
    if (!e) return box.append(el("p", t("why_" + r.why)));
    if (e.first) box.append(el("p", t("period", date(e.first), date(e.last)), "note"));
    for (const [from, to] of e.holes) box.append(el("p", t("hole", date(from), date(to)), "note"));
    if (["error", "warning"].includes(r.level)) box.append(el("p", t("low_level"), "note"));
    box.append(el("h3", since(e)));
    if (early(e)) box.append(el("p", early(e)));
    if (e.total) {
      if (e.seconds < 3600) box.append(el("p", t("short")));
      box.append(...counts(e));
    }
    const old = e.before.total, told = e.notices.total, oldTold = e.before.notices.total;
    if (told) box.append(details("notices", t("notices", told), el("p", t("notices_text"), "note"), ...noticeTables(e.notices)));
    if (e.hours.some(h => Object.keys(h.kinds).length)) {
      const kinds = KINDS.filter(k => e.kinds[k] || e.before.kinds[k]);
      const items = e.hours.map(h => {
        const total = Object.values(h.kinds).reduce((a, b) => a + b, 0);
        return {
          key: h.hour, level: h.level, missing: h.missing, label: h.hour.slice(11, 13), value: total - h.before, more: total,
          tip: [`${date(h.hour)}: ${total}`, ...(h.missing ? [t("missing")] : []), ...(h.before ? [`${t("before")}: ${h.before}`] : []),
            ...kinds.filter(k => h.kinds[k]).map(k => `${t("k_" + k)}: ${h.kinds[k]}`)].join("\n"),
        };
      });
      // Even, so that the line in the middle is a whole number.
      const most = 2 * Math.ceil(Math.max(1, ...items.map(i => i.more)) / 2);
      box.append(el("h3", t("hours")), plot(t("hours"), items, most, null, ""));
      const levels = new Set(e.hours.map(h => h.level));
      box.append(el("div", "", "legend",
        ...(levels.has("red") ? [swatch("bar red", `! ${t("hour_red", data.red)}`)] : []),
        ...(levels.has("yellow") ? [swatch("bar yellow", t("hour_yellow"))] : []),
        ...(e.hours.some(h => h.before) ? [swatch("maybe grey", t("before"))] : []),
        ...(e.hours.some(h => h.missing) ? [swatch("missing", t("missing"))] : [])));
      box.append(details("hours", t("table"), table([[t("hour")], ...kinds.map(k => [t("k_" + k), 1])],
        e.hours.map(h => [date(h.hour) + (h.missing ? ` (${t("missing").toLowerCase()})` : ""), ...kinds.map(k => h.kinds[k] || 0)]))));
      if (e.partial) box.append(el("p", t("zha_hours"), "note"));
    }
    if (e.undated) box.append(el("p", t("undated", e.undated), "note"));
    if (old || oldTold) {
      box.append(details("before", t("history", old), el("p", t("history_text"), "note"), ...(old ? counts(e.before) : []),
        ...(oldTold ? [el("p", t("notices", oldTold)), ...noticeTables(e.before.notices)] : [])));
    }
  }

  function drawTalk(box, r) {
    box.hidden = !r.system;
    if (box.hidden) return;
    box.append(el("h2", t("talk")));
    if (!r.talk) return box.append(el("p", t("why_" + r.talk_why)));
    box.append(el("p", `${t("typical", number(r.talk.typical * 60, 2))} ${t("from_" + r.talk_from)}`, "note"),
      table([[t("device")], [t("rate"), 1]],
        r.talk.devices.map(d => [d.name, number(d.rate * 60, 2)]),
        r.talk.devices.map(d => d.much && ["yellow", t("much")])));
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
    if (data.ask_thread) {
      const [label, box] = select([["", t("no_thread")], ...Array.from({ length: 16 }, (_, i) => [i + 11, i + 11])],
        data.thread_channel || "", t("thread_channel"));
      box.dataset.radio = "thread";
      $("ask").append(label);
    }
    $("rows").replaceChildren(...rows.map(row => {
      const [one, channel] = select(Array.from({ length: 14 }, (_, i) => [i + 1, i + 1]), row.channel, t("col_channel"));
      const [two, width] = select([["", t("dont_know")], [20, "20 MHz"], [40, "40 MHz"]], row.width ?? "", t("col_width"));
      channel.onchange = () => { row.channel = Number(channel.value); };
      width.onchange = () => { row.width = Number(width.value) || null; };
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
    drawState();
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
    if (rows.length < 30) rows.push({ channel: 1, width: null });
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
