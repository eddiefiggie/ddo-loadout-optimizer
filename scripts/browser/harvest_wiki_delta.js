// Read a bounded Item: RecentChanges interval from an already authorized Wiki tab.
// Set window.__deltaSince to a UTC date or timestamp. Inspect window.__delta.state
// on failure. Only a complete run has summaryText and a proposed nextSince.
(async () => {
  const since = window.__deltaSince ?? "2026-10-13";
  const until = new Date().toISOString();
  const D = window.__delta = { since, harvested: until, items: Object.create(null),
    done: false, state: "running", throttles: 0 };
  const pause = () => new Promise(resolve => setTimeout(resolve, 1800));
  async function api(params) {
    const res = await fetch("/api.php", { method: "POST", redirect: "error",
      body: new URLSearchParams({ format: "json", ...params }) });
    if (res.status !== 200) {
      if ([202, 429].includes(res.status)) D.throttles++;
      throw Error("HTTP " + res.status);
    }
    const data = JSON.parse(await res.text());
    if (!data || data.error || data.errors || data.warnings) throw Error("invalid API result");
    return data;
  }

  let stage = "RecentChanges";
  try {
    const start = /^\d{4}-\d{2}-\d{2}$/.test(since) ? since + "T00:00:00Z" : since;
    if (typeof start !== "string" || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z$/.test(start)
        || !Number.isFinite(Date.parse(start)) || Date.parse(start) > Date.parse(until)) throw Error("invalid interval");
    const changed = new Map();
    const tokens = new Set();
    let continuation = {};
    for (let n = 1; ; n++) {
      const data = await api({ action: "query", list: "recentchanges", rcnamespace: "500",
        rctype: "new|edit", rcprop: "ids|title|timestamp", rcstart: until, rcend: start,
        rclimit: "500", ...continuation });
      if (!Array.isArray(data.query?.recentchanges)) throw Error("missing change list");
      for (const c of data.query.recentchanges) {
        if (!["new", "edit"].includes(c?.type) || typeof c.title !== "string" ||
            !/^Item:.+/.test(c.title) || !Number.isSafeInteger(c.revid) || c.revid < 1 ||
            !Number.isFinite(Date.parse(c.timestamp)) || Date.parse(c.timestamp) < Date.parse(start) ||
            Date.parse(c.timestamp) > Date.parse(until)) throw Error("invalid change");
        const title = c.title.slice(5);
        const meta = changed.get(title) || { created: false, edits: 0, revision: c.revid };
        meta.revision = Math.max(meta.revision, c.revid);
        if (c.type === "new") meta.created = true;
        else meta.edits++;
        changed.set(title, meta);
      }
      if (!Object.hasOwn(data, "continue")) break;
      const token = data.continue;
      if (!token || typeof token.rccontinue !== "string" || !token.rccontinue ||
          typeof token.continue !== "string" || Object.keys(token).some(k => !["continue", "rccontinue"].includes(k)) ||
          tokens.has(token.rccontinue) || n >= 20) throw Error("incomplete pagination");
      tokens.add(token.rccontinue);
      continuation = token;
      await pause();
    }
    D.expectedTitles = changed.size;
    const pick = (wt, k) => { const m = wt.match(new RegExp("\\|\\s*" + k + "\\s*=\\s*([^\\n]*)", "i")); return m ? m[1].trim() : null; };
    for (const [title, meta] of changed) {
      stage = "raw revision for " + title;
      D.items[title] = { ...meta, missing: true };
      await pause();
      const raw = await api({ action: "query", prop: "revisions", rvprop: "ids|content",
        rvslots: "main", revids: meta.revision });
      const pages = Object.values(raw.query?.pages || {});
      const page = pages[0];
      const rev = page?.revisions?.[0];
      const wt = rev?.slots?.main?.["*"];
      if (pages.length !== 1 || page?.title !== "Item:" + title || page.revisions?.length !== 1 ||
          rev?.revid !== meta.revision || typeof wt !== "string" || !wt.trim()) throw Error("unverified revision");
      const i = wt.search(/\|\s*enhancements\s*=/i);
      const ench = [];
      if (i >= 0) for (const l of wt.slice(i).split("\n").slice(1)) { if (/^\s*\|/.test(l)) break; if (l.trim()) ench.push(l.trim()); }
      stage = "rendered revision for " + title;
      await pause();
      const { parse } = await api({ action: "parse", oldid: meta.revision, prop: "text|revid" });
      const html = parse?.text?.["*"];
      if (parse?.title !== page.title || parse?.revid !== rev.revid || typeof html !== "string" ||
          !html.trim()) throw Error("unverified rendering");
      const doc = new DOMParser().parseFromString(html, "text/html");
      const tips = [...new Set([...doc.querySelectorAll("span.tooltip")].map(s => s.textContent.replace(/\s+/g, " ").trim()))];
      D.items[title] = { ...meta, rawRevision: rev.revid, renderedRevision: parse.revid, missing: false,
        ml: pick(wt, "minimum level") || pick(wt, "minlevel"), type: pick(wt, "type"), slot: pick(wt, "slot"),
        enchantments: ench, tooltips: tips };
    }
    D.done = true;
    D.state = "done";
    D.nextSince = until;
    D.summaryText = JSON.stringify({ ...D, diagnosticOnly: true }).replace(/\|/g, "~").replace(/[=&?]/g, " ");
  } catch (error) {
    D.state = "failed: " + stage + ": " + error.message;
  }
})();
