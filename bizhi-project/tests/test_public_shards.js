"use strict";

const assert = require("node:assert/strict");
const { createHash, webcrypto } = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../web/app.js"), "utf8").replace(/\nstartReader\(\);\s*$/, "\n");

class Element {
  constructor() {
    this.innerHTML = "";
    this.className = "";
    this.childNodes = [];
    this.attributes = new Map();
    this.value = "";
  }
  get textContent() { return this.value; }
  set textContent(value) {
    this.value = value;
    this.innerHTML = value;
    this.childNodes = value ? [{}] : [];
  }
  setAttribute(name, value) { this.attributes.set(name, value); }
  querySelector() { return null; }
  querySelectorAll() { return []; }
  replaceChildren() { this.innerHTML = ""; this.value = ""; this.childNodes = []; }
}

function bundleItem(id) {
  const item = {
    id, title: `Title ${id}`, platform: "bilibili", kind: "text_post",
    last_checked_at: "2026-12-02T08:00:00Z", change_kind: "new",
    author: { id: "author", name: "Author" }, status: { body: "ready", images: "not_applicable", comments: "partial" },
    body: { text: `Body ${id}` }, images: [], comments: { scope: "full", threads: [] }, stale_components: []
  };
  const payload = Object.fromEntries(Object.entries(item).filter(([key]) => !["last_checked_at", "change_kind"].includes(key)));
  const raw = Buffer.from(JSON.stringify(payload), "utf8");
  const sha256 = createHash("sha256").update(raw).digest("hex");
  const metadata = Object.fromEntries(Object.entries(item).filter(([key]) => !["body", "images", "comments", "ai_review"].includes(key)));
  metadata.content_ref = { path: `items/${sha256}.json`, sha256 };
  return { item, metadata, raw };
}

function response(raw) {
  return { ok: true, arrayBuffer: async () => Uint8Array.from(raw).buffer };
}

function reader(fetch) {
  const content = new Element();
  const document = {
    querySelector: (selector) => selector === "#reader-content" ? content : null,
    createElement: () => new Element()
  };
  const context = vm.createContext({ URL, window: { location: { href: "https://example.test/bizhi/" } }, document,
    crypto: webcrypto, TextDecoder, AbortController, setTimeout, clearTimeout, fetch });
  vm.runInContext(source, context);
  const view = vm.runInContext("({ state, renderReader, loadPublicItem })", context);
  return { ...view, content };
}

test("legacy feeds render without per-item requests", async () => {
  const value = bundleItem("legacy");
  let requests = 0;
  const view = reader(async () => { requests++; throw new Error("Unexpected request"); });
  view.state.visible = [value.item];
  view.state.selectedId = value.item.id;
  await view.renderReader();
  assert.equal(requests, 0);
  assert.match(view.content.innerHTML, /Body legacy/);
});

test("only selected items load and stale responses cannot replace a later selection", async () => {
  const first = bundleItem("first");
  const second = bundleItem("second");
  const neverSelected = bundleItem("unselected");
  const requests = [];
  const releases = new Map();
  const view = reader((url, options) => {
    requests.push([String(url), options.cache]);
    return requests.length > 2 ? Promise.resolve(response(first.raw)) : new Promise((resolve) => releases.set(String(url), resolve));
  });
  view.state.visible = [first.metadata, second.metadata, neverSelected.metadata];
  view.state.selectedId = "first";
  const firstRender = view.renderReader();
  assert.match(view.content.innerHTML, /Loading\.\.\./);
  view.state.selectedId = "second";
  const secondRender = view.renderReader();
  assert.equal(requests.length, 2);
  assert.ok(requests.every(([url, cache]) => url.startsWith("https://example.test/bizhi/data/items/") && cache === "force-cache"));
  releases.get(requests[1][0])(response(second.raw));
  await secondRender;
  assert.match(view.content.innerHTML, /Body second/);
  releases.get(requests[0][0])(response(first.raw));
  await firstRender;
  assert.match(view.content.innerHTML, /Body second/);
  assert.doesNotMatch(view.content.innerHTML, /Body first/);
  view.state.selectedId = "first";
  await view.renderReader();
  assert.match(view.content.innerHTML, /Body first/);
  assert.equal(requests.length, 3, "A cancelled obsolete selection is fetched again when selected.");
  assert.equal(view.content.attributes.get("aria-busy"), "false");
});

test("a deselected item cannot restore content after the view becomes empty", async () => {
  const value = bundleItem("first");
  let release;
  const view = reader(() => new Promise((resolve) => { release = resolve; }));
  view.state.visible = [value.metadata];
  view.state.selectedId = "first";
  const loading = view.renderReader();
  view.state.visible = [];
  view.state.selectedId = null;
  await view.renderReader();
  release(response(value.raw));
  await loading;
  assert.equal(view.content.innerHTML, "");
});

test("unsafe references, checksum failures, and mismatched metadata show Unaccessible", async () => {
  for (const failure of ["path", "checksum", "metadata"]) {
    const value = bundleItem(failure);
    let requests = 0;
    if (failure === "path") value.metadata.content_ref.path = "https://other.test/item.json";
    if (failure === "metadata") value.metadata.title = "Forged title";
    const view = reader(async () => {
      requests++;
      return response(failure === "checksum" ? Buffer.from("{}") : value.raw);
    });
    view.state.visible = [value.metadata];
    view.state.selectedId = failure;
    await view.renderReader();
    assert.match(view.content.innerHTML, /Unaccessible/);
    assert.doesNotMatch(view.content.innerHTML, /Loading\.\.\.|Body /);
    assert.equal(view.content.attributes.get("aria-busy"), "false");
    assert.equal(requests, failure === "path" ? 0 : 1);
  }
});

test("failed item requests can retry without retaining a rejected cache entry", async () => {
  const value = bundleItem("retry");
  let requests = 0;
  const view = reader(async () => {
    if (++requests === 1) throw new Error("Temporary network error");
    return response(value.raw);
  });
  view.state.visible = [value.metadata];
  view.state.selectedId = "retry";
  await view.renderReader();
  assert.match(view.content.innerHTML, /Unaccessible/);
  await view.renderReader();
  assert.match(view.content.innerHTML, /Body retry/);
  assert.equal(requests, 2);
});

test("source-only index updates reuse cached content and reconstruct current check metadata", async () => {
  const value = bundleItem("unchanged");
  let requests = 0;
  const view = reader(async () => { requests++; return response(value.raw); });
  const first = await view.loadPublicItem(value.metadata);
  assert.equal(first.last_checked_at, value.metadata.last_checked_at);
  assert.equal(first.change_kind, "new");
  const updated = { ...value.metadata, last_checked_at: "2026-12-02T09:00:00Z", change_kind: "unchanged" };
  const second = await view.loadPublicItem(updated);
  assert.equal(second.last_checked_at, updated.last_checked_at);
  assert.equal(second.change_kind, "unchanged");
  assert.equal(second.body.text, "Body unchanged");
  assert.equal(requests, 1);
});
