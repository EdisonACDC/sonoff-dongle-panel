// Runs before the SMLIGHT console and keeps everything it does inside Ingress.
// The console was written for the root of its own site: here every address gets the
// prefix of this window, and every request a code that the app accepts only once.
(() => {
  const { base, home, ip, page, store, free, connect, text } = CONFIG;
  const own = location.origin;
  const device = "http://" + ip;
  const freePaths = new RegExp(free);
  const native = {
    fetch: window.fetch.bind(window),
    open: window.open.bind(window),
    storage: window.localStorage,
    click: HTMLElement.prototype.click,
  };
  window.panelPage = page;

  // The browser itself blocks whatever this script might miss.
  const policy = document.createElement("meta");
  const inside = own + base + "/";
  policy.httpEquiv = "Content-Security-Policy";
  policy.content = [
    "default-src 'none'", "base-uri 'none'", "object-src 'none'",
    `script-src ${inside} 'unsafe-inline' 'unsafe-eval'`,
    `style-src ${inside} 'unsafe-inline'`, `font-src ${inside} data:`,
    `img-src ${inside} https: data: blob:`, `media-src ${inside} https: blob:`,
    `connect-src ${inside} ${connect.join(" ")}`,
    `frame-src ${inside}`, `form-action ${inside}`,
  ].join("; ");
  document.head.append(policy);

  let lastNotice = 0;
  function tell(kind) {
    if (Date.now() - lastNotice < 1000) return;
    lastNotice = Date.now();
    try { window.parent.panelSay(text[kind]); } catch {}
  }
  document.addEventListener("securitypolicyviolation", event => {
    console.warn("[panel] blocked:", event.violatedDirective, event.blockedURI);
    tell("blocked");
  });

  const once = () => Array.from(crypto.getRandomValues(new Uint8Array(16)),
    byte => byte.toString(16).padStart(2, "0")).join("");
  const isRoot = value => /^\/(?!\/)/.test(value) && !value.startsWith(base + "/");

  // {url, inside} or null when the address must not be reached.
  function map(value) {
    const url = new URL(String(value), document.baseURI);
    if (url.origin === own || url.origin === device) {
      const path = url.pathname.startsWith(base + "/") ? url.pathname : base + url.pathname;
      return { url: own + path + url.search + url.hash, inside: true, path: path.slice(base.length) };
    }
    if (["blob:", "data:"].includes(url.protocol)) return { url: url.href, inside: false };
    if (url.hostname === ip) { tell("other_port"); return null; }
    if (url.protocol === "https:") return { url: url.href, inside: false };
    tell(url.protocol === "http:" ? "moved" : "blocked");
    return null;
  }
  // For addresses opened by the browser itself, which cannot carry a header.
  function withCode(target) {
    if (freePaths.test(target.path)) return target.url;
    const url = new URL(target.url);
    url.searchParams.set("_once", once());
    return url.href;
  }
  function answer(notice) {
    if (!notice) return;
    if (["elsewhere", "shared", "console"].includes(notice)) location.replace(home + notice);
    else tell(notice);
  }

  // ------------------------------------------------------------------ requests

  const xhr = XMLHttpRequest.prototype;
  const { open, send, setRequestHeader } = xhr;
  const marks = new WeakMap();
  xhr.open = function (method, url, ...rest) {
    const target = map(url);
    marks.set(this, !target || target.inside);
    return open.call(this, method, target ? target.url : base + "/_blocked", ...rest);
  };
  xhr.setRequestHeader = function (name, value) {
    const mine = marks.get(this) && name.toLowerCase() === "authorization";
    return setRequestHeader.call(this, mine ? "X-Panel-Authorization" : name, value);
  };
  xhr.send = function (body) {
    if (marks.get(this)) {
      setRequestHeader.call(this, "X-Panel-Once", once());
      this.addEventListener("loadend", () => answer(this.getResponseHeader("X-Panel-Notice")));
    }
    return send.call(this, body);
  };

  window.fetch = async (input, init = {}) => {
    const request = input instanceof Request;
    const target = map(request ? input.url : input);
    if (!target) throw new TypeError("Address not available here");
    if (!target.inside) return native.fetch(request ? input : target.url, init);
    const headers = new Headers(init.headers || (request ? input.headers : undefined));
    const authorization = headers.get("Authorization");
    if (authorization) {
      headers.delete("Authorization");
      headers.set("X-Panel-Authorization", authorization);
    }
    headers.set("X-Panel-Once", once());
    const response = await native.fetch(
      request ? new Request(target.url, input) : target.url, { ...init, headers });
    answer(response.headers.get("X-Panel-Notice"));
    return response;
  };

  const NativeEvents = window.EventSource;
  window.EventSource = class extends NativeEvents {
    constructor(url, options) {
      const target = map(url);
      super(target ? target.url : base + "/_blocked", options);
    }
  };
  // The assistant would run code downloaded from the Internet next to Home Assistant.
  window.panelImport = async () => {
    tell("assistant");
    throw new Error("Not available here");
  };

  // ---------------------------------------------------------------- navigation

  function go(value, replace = false) {
    const target = map(value);
    if (!target) return;
    if (!target.inside) return void native.open(target.url, "_blank", "noopener,noreferrer");
    if (replace) location.replace(withCode(target));
    else location.assign(withCode(target));
  }
  // Last barrier, for anything that still tries to load another page of this site.
  if (window.navigation) navigation.addEventListener("navigate", event => {
    const url = new URL(event.destination.url);
    const known = [base + "/", home].some(path => url.pathname.startsWith(path));
    if (url.origin !== own || known || event.destination.sameDocument) return;
    if (!event.cancelable) return;
    event.preventDefault();
    setTimeout(() => go(url.href));
  });
  window.panelLocation = {
    get pathname() { return location.pathname.slice(base.length) || "/"; },
    set pathname(value) { go(value); },
    get search() {
      const query = new URLSearchParams(location.search);
      query.delete("_once");
      return query.size ? "?" + query : "";
    },
    get hash() { return location.hash; },
    get host() { return ip; },
    get hostname() { return ip; },
    get origin() { return device; },
    get protocol() { return "http:"; },
    get href() { return device + this.pathname + this.search + this.hash; },
    set href(value) { go(value); },
    assign(value) { go(value); },
    replace(value) { go(value, true); },
    reload() { location.reload(); },
    toString() { return this.href; },
  };
  for (const name of ["pushState", "replaceState"]) {
    const change = history[name].bind(history);
    history[name] = (state, title, url) => {
      if (url === undefined || url === null) return change(state, title);
      const target = map(url);
      if (target && target.inside) change(state, title, target.url);
    };
  }
  window.open = (url, ...rest) => {
    const target = map(url || "about:blank");
    if (!target) return null;
    if (target.inside) return void go(url);
    return native.open(target.url, "_blank", "noopener,noreferrer");
  };

  function follow(link) {
    const address = link.getAttribute("href");
    const target = map(address);
    if (!target) return;
    if (target.inside && link.hasAttribute("download")) {
      const copy = document.createElement("a");
      copy.href = withCode(target);
      copy.download = link.getAttribute("download");
      native.click.call(copy);
    } else go(address);
  }
  const special = /^(#|blob:|data:|javascript:|mailto:|tel:)/i;
  const linkOf = event => {
    const link = event.target.closest && event.target.closest("a[href]");
    return link && !special.test(link.getAttribute("href")) ? link : null;
  };
  // On window, so that the console's own handlers come first.
  window.addEventListener("click", event => {
    const link = linkOf(event);
    if (!link || event.defaultPrevented) return;
    event.preventDefault();
    follow(link);
  });
  window.addEventListener("auxclick", event => {
    const link = linkOf(event);
    if (link && isRoot(link.getAttribute("href"))) event.preventDefault();
  });
  HTMLElement.prototype.click = function () {
    const address = this instanceof HTMLAnchorElement && this.getAttribute("href");
    if (address && !this.isConnected && !special.test(address)) return follow(this);
    return native.click.call(this);
  };
  window.addEventListener("submit", event => {
    if (event.defaultPrevented) return;
    const form = event.target;
    const target = map(form.getAttribute("action") || panelLocation.pathname);
    if (!target || !target.inside || form.method !== "post") {
      event.preventDefault();
      return tell("blocked");
    }
    form.setAttribute("action", withCode({ ...target, path: "" }));
  });

  // --------------------------------------------------------------- page content

  const names = "src|href|xlink:href|poster";
  const isAddress = new RegExp(`^(?:${names})$`, "i");
  const tags = /<(?!a[\s>])[a-z][^<>]*>/gi;
  const attributes = new RegExp(`(\\s(?:${names})\\s*=\\s*["']?)(/(?!/)[^"'\\s>]*)`, "gi");
  const fix = value => typeof value !== "string" || !value.includes("/") ? value
    : value.replace(tags, tag => tag.replace(attributes,
      (all, start, address) => start + (isRoot(address) ? base + address : address)));

  const html = Object.getOwnPropertyDescriptor(Element.prototype, "innerHTML");
  Object.defineProperty(Element.prototype, "innerHTML", {
    ...html, set(value) { html.set.call(this, fix(value)); },
  });
  const { insertAdjacentHTML, setAttribute, setAttributeNS } = Element.prototype;
  Element.prototype.insertAdjacentHTML = function (where, value) {
    return insertAdjacentHTML.call(this, where, fix(value));
  };
  // Links keep their address, because the console reads it: see follow().
  const prefixed = (node, name, value) =>
    isAddress.test(name) && node.localName !== "a" && isRoot(String(value)) ? base + value : value;
  Element.prototype.setAttribute = function (name, value) {
    return setAttribute.call(this, name, prefixed(this, name, value));
  };
  Element.prototype.setAttributeNS = function (space, name, value) {
    return setAttributeNS.call(this, space, name, prefixed(this, name, value));
  };
  for (const [type, name] of [
    [HTMLImageElement, "src"], [HTMLScriptElement, "src"], [HTMLIFrameElement, "src"],
    [HTMLMediaElement, "src"], [HTMLSourceElement, "src"], [HTMLLinkElement, "href"],
  ]) {
    const property = Object.getOwnPropertyDescriptor(type.prototype, name);
    Object.defineProperty(type.prototype, name, {
      ...property,
      set(value) { property.set.call(this, prefixed(this, name, value)); },
    });
  }

  // Home Assistant keeps its own data in the same storage: use separate names.
  window.panelStorage = {
    getItem: name => native.storage.getItem(store + name),
    setItem: (name, value) => native.storage.setItem(store + name, value),
    removeItem: name => native.storage.removeItem(store + name),
  };

  // -------------------------------------------------------------- still in use?

  setInterval(async () => {
    try {
      const response = await native.fetch(base + "/_alive", { cache: "no-store" });
      answer(response.headers.get("X-Panel-Notice"));
    } catch {}
  }, 10000);
  window.addEventListener("pagehide", () => navigator.sendBeacon(base + "/_bye"));
})();
