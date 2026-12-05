// Internal Chrome, current rendered Back-style equipment table only. No requests.
window.captureEquipmentTable = async () => {
  const headers = ["Item", "Special Abilities", "ML", "Bind", "Quest", "Chest"];
  const text = node => node.innerText.trim();
  if (location.origin !== "https://ddowiki.com" ||
      !window.mw?.config?.get("wgPageName")?.startsWith("Category:")) {
    throw new Error("Expected a rendered Wiki category");
  }
  function headerLabel(cell) {
    const literal = text(cell);
    if (literal === "Chest") return literal;
    const toggle = cell.querySelector("button, [role=button], .mw-collapsible-toggle, .collapseButton, .collapse-button");
    if (toggle && ["Collapse", "Expand"].includes(text(toggle)) &&
        literal.split(/\s+/).join(" ") === text(toggle) + " Chest") return "Chest";
    return literal;
  }
  const matches = [...document.querySelectorAll("#mw-content-text table")].filter(t =>
    JSON.stringify([...t.rows[0]?.cells || []].map(headerLabel)) === JSON.stringify(headers));
  if (matches.length !== 1) throw new Error("Expected one table with the observed equipment headers");
  const rows = [...matches[0].rows].slice(1).map(tr => {
    const cells = [...tr.cells];
    if (cells.length !== headers.length || cells.some(c => c.rowSpan !== 1 || c.colSpan !== 1)) {
      throw new Error("Incomplete or spanning equipment row");
    }
    const links = [...cells[0].querySelectorAll('a[href^="/page/Item:"]')];
    const hrefs = [...new Set(links.map(a => a.getAttribute("href")))];
    if (hrefs.length !== 1) throw new Error("Ambiguous item link");
    return {href: hrefs[0], cells: cells.map(text),
      listLines: [...cells[1].querySelectorAll("li")].map(li => ({
        text: text(li), nested: !!li.parentElement.closest("li")
      }))};
  });
  const revision = mw.config.get("wgRevisionId");
  if (!rows.length || !Number.isSafeInteger(revision) || revision <= 0) throw new Error("Missing source");
  const capture = {schema: 1, observedAt: new Date().toISOString(), categoryUrl: location.href,
    categoryRevision: revision, headers: [...matches[0].rows[0].cells].map(text), rows};
  const bytes = new TextEncoder().encode(JSON.stringify(capture));
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return {captureJSON: new TextDecoder().decode(bytes),
    sha256: [...new Uint8Array(digest)].map(b => b.toString(16).padStart(2, "0")).join("")};
};
