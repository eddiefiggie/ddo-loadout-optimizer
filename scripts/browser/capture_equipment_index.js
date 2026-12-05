// Run in the internal Chrome tab after ordinary navigation. Reads this page only.
(() => {
  function identity() {
    if (location.origin !== "https://ddowiki.com" || !window.mw?.config) {
      throw new Error("A rendered DDO Wiki article is required");
    }
    const title = mw.config.get("wgPageName").replace(/_/g, " ");
    const revision = mw.config.get("wgRevisionId");
    const pageId = mw.config.get("wgArticleId");
    if (!(pageId > 0 && revision > 0) || revision !== mw.config.get("wgCurRevisionId")) {
      throw new Error("Missing or historical article identity");
    }
    return {title, revision, pageId};
  }

  window.captureEquipmentCategory = () => {
    const article = identity();
    const section = document.querySelector("#mw-pages");
    const list = section?.querySelector(".mw-category");
    if (!article.title.startsWith("Category:") || !list) {
      throw new Error("Missing rendered category member list");
    }
    const members = [...list.querySelectorAll("li")].map(li => {
      const links = li.querySelectorAll("a");
      if (links.length !== 1 || !links[0].title) throw new Error("Ambiguous category member");
      return {title: links[0].title, href: links[0].getAttribute("href")};
    });
    const summary = section.querySelector("p")?.textContent.trim() || "";
    const match = summary.match(/following ([\d,]+) pages? (?:is|are) in this category(?:, out of ([\d,]+) total)?[.]/i);
    const count = value => Number(value.replace(/,/g, ""));
    if (!match || count(match[1]) !== members.length) throw new Error("Unverified rendered member count");
    const total = count(match[2] || match[1]);
    const next = new Set();
    for (const a of section.querySelectorAll("a")) {
      if (list.contains(a)) continue;
      if (a.textContent.trim().toLowerCase() === "next page") next.add(a.href);
      else if (a.textContent.trim().toLowerCase() !== "previous page") {
        throw new Error("Unrecognized category navigation");
      }
    }
    if (next.size > 1 || !members.length) throw new Error("Ambiguous or empty category page");
    return {...article, url: location.href, next: [...next][0] || null, total, members};
  };

  window.captureEquipmentIdentity = () => {
    const article = identity();
    const canonical = document.querySelector('link[rel="canonical"]')?.href;
    if (!article.title.startsWith("Item:") || !canonical) throw new Error("Missing canonical item");
    return {...article, canonical};
  };
})();
