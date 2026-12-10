// Offline synthetic MediaWiki format-version-1 fixtures.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const { atest } = require("./_harness");

const SRC = fs.readFileSync(path.join(__dirname, "..", "scripts", "browser", "harvest_wiki_delta.js"), "utf8");

/** Run the snippet against `respond(params, call)`, which returns a response body
 *  string ("" is a throttled answer). Timers fire at once. */
async function run(respond) {
  const seen = { iframes: 0, calls: 0 };
  const ctx = vm.createContext({
    console: { log() {} },
    URLSearchParams,
    setTimeout: (fn) => setImmediate(fn),
    fetch: async (url, opts) => {
      const params = Object.fromEntries(opts.body);
      const body = respond(params, seen.calls++);
      if (typeof body === "number") return {status: body};
      return { status: body ? 200 : 202, text: async () => body };
    },
    document: {
      createElement: () => ({ style: {}, remove() {} }),
      body: { appendChild(f) { seen.iframes++; setImmediate(() => f.onload && f.onload()); } },
    },
    DOMParser: class { parseFromString() { return { querySelectorAll: () => [] }; } },
  });
  ctx.window = ctx;
  ctx.__deltaSince = "2000-01-01";
  await vm.runInContext(SRC, ctx);
  return { D: ctx.window.__delta, seen };
}

const change = { title: "Item:Test", type: "edit", revid: 7, timestamp: "2001-01-01T00:00:00Z" };
const rc = rows => ({query: {recentchanges: rows}});
const continuation = n => ({continue: "-||", rccontinue: String(n)});
const raw = {query: {pages: {1: {title: change.title, revisions: [
  {revid: 7, slots: {main: {"*": "{{Named item\n| minimum level = 20\n}}"}}}
]}}}};
const rendered = {parse: {title: change.title, revid: 7, text: {"*": "<p>Test</p>"}}};
function incomplete(D) {
  assert.strictEqual(D.done, false);
  assert.strictEqual(D.nextSince, undefined);
  assert.strictEqual(D.summaryText, undefined);
}

(async () => {
  await atest("access denial or unreadable result stops after one request", async () => {
    for (const body of [202, 403, 429, "<html>challenge</html>", "{}", '{"error":{}}']) {
      const {D, seen} = await run(() => body);
      incomplete(D);
      assert.strictEqual(seen.calls, 1);
      assert.strictEqual(seen.iframes, 0);
    }
  });
  await atest("terminal empty response completes with an empty checkpoint", async () => {
    const {D} = await run(() => JSON.stringify(rc([])));
    assert.strictEqual(D.done, true);
    assert.strictEqual(D.expectedTitles, 0);
    assert.strictEqual(D.nextSince, D.harvested);
  });
  await atest("continuation cap, malformed and repeated tokens keep checkpoint pending", async () => {
    for (const [token, calls] of [[n => continuation(n), 20], [() => ({}), 1], [() => continuation(1), 2]]) {
      const {D, seen} = await run((p, n) => JSON.stringify({...rc([]), continue: token(n)}));
      incomplete(D);
      assert.strictEqual(seen.calls, calls);
    }
  });
  await atest("explicit create and edit events retain the newest matching raw/rendered revision", async () => {
    const {D} = await run((p, n) => {
      if (n === 0) return JSON.stringify({...rc([change]), continue: continuation(1)});
      if (n === 1) {
        assert.strictEqual(p.continue, "-||");
        assert.strictEqual(p.rccontinue, "1");
        return JSON.stringify(rc([{...change, type: "new", revid: 6}]));
      }
      if (n === 2) { assert.strictEqual(p.revids, "7"); return JSON.stringify(raw); }
      assert.strictEqual(p.oldid, "7");
      return JSON.stringify(rendered);
    });
    assert.strictEqual(D.done, true);
    assert.strictEqual(D.items.Test.created, true);
    assert.strictEqual(D.items.Test.edits, 1);
    assert.strictEqual(D.items.Test.rawRevision, 7);
    assert.strictEqual(D.items.Test.renderedRevision, 7);
    assert.strictEqual(D.items.Test.ml, "20");
  });
  await atest("missing event identity, failed parse or mismatched evidence blocks completion", async () => {
    for (const responses of [
      [rc([{...change, type: "log"}])], [rc([{...change, revid: undefined}])],
      [rc([change]), {}], [rc([change]), raw, {}],
      [rc([change]), raw, {parse: {...rendered.parse, revid: 6}}],
      [rc([change]), raw, {parse: {...rendered.parse, title: "Item:Other"}}]
    ]) {
      const {D} = await run((p, n) => JSON.stringify(responses[n]));
      incomplete(D);
      if (responses.length > 1) assert.strictEqual(D.items.Test.missing, true);
    }
  });
})();
