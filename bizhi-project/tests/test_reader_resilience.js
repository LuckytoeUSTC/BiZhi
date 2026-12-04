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
    this.markup = "";
    this.writes = 0;
    this.childNodes = [];
    this.attributes = new Map();
    this.dataset = {};
    this.className = "";
    this.value = "";
    this.scrollTop = 0;
  }
  get innerHTML() { return this.markup; }
  set innerHTML(value) { this.markup = value; this.writes++; }
  get textContent() { return this.value; }
  set textContent(value) { this.value = value; this.innerHTML = value; this.childNodes = value ? [{}] : []; }
  setAttribute(key, value) { this.attributes.set(key, String(value)); }
  querySelector(selector) { return selector === "iframe" && this.markup.includes("<iframe") ? {} : null; }
  querySelectorAll() { return []; }
  replaceChildren() { this.innerHTML = ""; this.value = ""; this.childNodes = []; }
}

function fixture(id, body = "Body") {
  const item = { id, platform: "bilibili", kind: "text_post", title: id,
    author: { id: "author", name: "Author" }, status: { body: "ready", images: "not_applicable", comments: "not_requested" },
    body: { text: body }, images: [], comments: { scope: "not_requested", threads: [] }, stale_components: [] };
  const raw = Buffer.from(JSON.stringify(item));
  const sha256 = createHash("sha256").update(raw).digest("hex");
  const metadata = Object.fromEntries(Object.entries(item).filter(([key]) => !["body", "images", "comments", "ai_review"].includes(key)));
  metadata.content_ref = { path: `items/${sha256}.json`, sha256 };
  return { item, raw, metadata, sha256 };
}

function reader(fetch = async () => { throw new Error("Unexpected request"); }) {
  const elements = new Map();
  const document = { querySelector(selector) { if (!elements.has(selector)) elements.set(selector, new Element()); return elements.get(selector); },
    createElement: () => new Element(), querySelectorAll: () => [] };
  const context = vm.createContext({ URL, document, window: { location: { href: "https://example.test/bizhi/" } },
    crypto: webcrypto, TextDecoder, AbortController, setTimeout, clearTimeout, fetch });
  vm.runInContext(source, context);
  const api = vm.runInContext("({ state, loadPublicItem, renderReader, openItem, updateView, renderDiscussion, latestSourceCheckTime, cleanApplies, validDiscoveryBatch, ITEM_CACHE_MAX_ITEMS, ITEM_CACHE_MAX_BYTES })", context);
  return { ...api, element: (selector) => document.querySelector(selector) };
}

function response(raw) { return { ok: true, arrayBuffer: async () => Uint8Array.from(raw).buffer }; }

test("long reading sessions keep a bounded LRU cache and evicted content remains readable", async () => {
  const values = new Map();
  let requests = 0;
  const view = reader(async (url) => { requests++; return response(values.get(new URL(url).pathname.split("/").at(-1))); });
  const items = Array.from({ length: view.ITEM_CACHE_MAX_ITEMS + 2 }, (_, index) => fixture(`item-${index}`));
  for (const value of items) values.set(`${value.sha256}.json`, value.raw);
  for (const value of items.slice(0, -1)) await view.loadPublicItem(value.metadata);
  assert.equal(view.state.itemContents.size, view.ITEM_CACHE_MAX_ITEMS);
  assert.equal(view.state.itemContents.has(items[0].sha256), false);
  await view.loadPublicItem(items[1].metadata);
  await view.loadPublicItem(items.at(-1).metadata);
  assert.equal(view.state.itemContents.has(items[1].sha256), true, "A revisited item is kept ahead of older unused entries.");
  assert.equal(view.state.itemContents.has(items[2].sha256), false);
  assert.equal((await view.loadPublicItem(items[0].metadata)).body.text, "Body");
  assert.equal(requests, items.length + 1);
  assert.ok(view.state.itemCacheBytes <= view.ITEM_CACHE_MAX_BYTES);
  assert.equal(view.state.itemContentSizes.size, view.state.itemContents.size);
});

test("a valid item larger than the cache budget is readable without being retained", async () => {
  let value;
  const view = reader(async () => response(value.raw));
  value = fixture("large", "x".repeat(view.ITEM_CACHE_MAX_BYTES + 1));
  const loaded = await view.loadPublicItem(value.metadata);
  assert.equal(loaded.body.text.length, view.ITEM_CACHE_MAX_BYTES + 1);
  assert.equal(view.state.itemContents.size, 0);
  assert.equal(view.state.itemContentSizes.size, 0);
  assert.equal(view.state.itemCacheBytes, 0);
});

test("rapid navigation cancels obsolete fetches and reselecting an aborted item starts a fresh request", async () => {
  const a = fixture("first"), b = fixture("second");
  const requests = [];
  const view = reader((url, options) => new Promise((resolve) => requests.push({ url: String(url), signal: options.signal, resolve })));
  view.state.visible = [a.metadata, b.metadata];
  view.state.selectedId = a.item.id;
  const first = view.renderReader();
  view.state.selectedId = b.item.id;
  const second = view.renderReader();
  assert.equal(requests[0].signal.aborted, true);
  assert.equal(view.state.itemLoads.size, 1);
  view.state.selectedId = a.item.id;
  const latest = view.renderReader();
  assert.equal(requests.length, 3);
  assert.equal(requests[1].signal.aborted, true);
  requests[2].resolve(response(a.raw));
  await latest;
  requests[0].resolve(response(a.raw));
  requests[1].resolve(response(b.raw));
  await Promise.all([first, second]);
  assert.match(view.element("#reader-content").innerHTML, /first/);
  assert.equal(view.state.itemLoads.size, 0);
  assert.equal(view.state.itemLoadControllers.size, 0);
  assert.equal(view.state.itemContents.has(a.sha256), true);
  assert.equal(view.state.itemContents.has(b.sha256), false);
});

test("leaving the reader removes a hidden cross-origin player", () => {
  const view = reader();
  const shell = view.element("#video-shell");
  shell.innerHTML = '<iframe src="https://player.bilibili.com/player.html"></iframe>';
  view.updateView("reader");
  assert.match(shell.innerHTML, /iframe/);
  view.updateView("timeline");
  assert.doesNotMatch(shell.innerHTML, /iframe/);
  assert.match(shell.innerHTML, /id="play-button"/);
  assert.equal(view.state.view, "timeline");
});

test("opening an entry in a large timeline does not rebuild its DOM", () => {
  const view = reader();
  const entries = Array.from({ length: 20000 }, (_, index) => ({ id: `item-${index}`, title: "Entry", status: { body: "not_applicable" } }));
  const previous = new Element(), selected = new Element();
  view.state.visible = entries;
  view.state.selectedId = entries[0].id;
  view.state.timelineElements.set(entries[0].id, previous);
  view.state.timelineElements.set(entries.at(-1).id, selected);
  view.element("#timeline-list").innerHTML = "Existing timeline";
  const writes = view.element("#timeline-list").writes;
  view.openItem(entries.at(-1).id);
  assert.equal(view.element("#timeline-list").writes, writes);
  assert.equal(previous.attributes.get("aria-current"), "false");
  assert.equal(selected.attributes.get("aria-current"), "true");
  assert.equal(view.state.selectedId, entries.at(-1).id);
});

test("deep reply chains preserve every comment without recursion failure and cycles terminate", () => {
  const view = reader();
  const root = { id: "root", author: { id: "root", name: "Root" }, text: "Original", replies: [] };
  let cursor = root;
  for (let index = 0; index < 4000; index++) {
    const next = { id: `reply-${index}`, author: { id: String(index), name: `Reader ${index}` }, text: "Reply", replies: [] };
    cursor.replies.push(next); cursor = next;
  }
  cursor.replies.push(root);
  cursor.reply_to_id = "root";
  const result = view.renderDiscussion({ platform: "bilibili", author: { id: "creator" }, comments: { scope: "full", threads: [root] }, stale_components: [] });
  assert.equal((result.match(/data-comment-id=/g) || []).length, 4001);
  assert.match(result, /data-comment-id="reply-3999"/);
  assert.match(result, /Reply to Root/);
});


test("a later failed attempt cannot make a mixed collection look freshly checked", () => {
  const view = reader();
  const valid = "2026-12-04T08:00:00Z", failed = "2026-12-04T12:00:00Z";
  const feed = { tide: { status: "partial", finished_at: failed }, runs: [
    { activity: "source_collection", status: "complete", finished_at: valid },
    { activity: "source_collection", status: "failed", finished_at: failed }
  ] };
  assert.equal(view.latestSourceCheckTime(feed).toISOString(), new Date(valid).toISOString());
  assert.equal(view.latestSourceCheckTime({ tide: feed.tide, runs: [feed.runs[1]] }), null);
  assert.equal(view.latestSourceCheckTime({ tide: { status: "partial", finished_at: valid } }).toISOString(), new Date(valid).toISOString());
});

test("a compact discovery watermark preserves Clean release and successful-check time", () => {
  const view = reader();
  const first = "2026-12-04T08:00:00Z", second = "2026-12-04T09:00:00Z";
  const failed = "2026-12-04T10:00:00Z", retry = "2026-12-04T11:00:00Z";
  const run = (id, collection, start, end, status = "complete") => ({ id, collection_id: collection,
    source_id: "bilibili:following", activity: "source_collection", purpose: "discovery", started_at: start, finished_at: end, status });
  const full = { tide: { status: "failed", finished_at: failed }, runs: [
    run("first", "round-1", first, first), run("second", "round-2", second, second),
    run("failed", "round-3", failed, failed, "failed"), run("retry", "round-1", retry, retry)
  ] };
  const compact = { ...full, runs: [full.runs[1], { ...full.runs[3], started_at: first }] };
  for (const [collection_id, started_at] of [["round-1", first], ["round-2", second]]) {
    const marker = { version: 1, collection_id, started_at };
    assert.equal(view.cleanApplies(compact, marker), view.cleanApplies(full, marker));
  }
  assert.equal(view.validDiscoveryBatch(compact).collection_id, "round-2");
  assert.equal(view.latestSourceCheckTime(compact).toISOString(), view.latestSourceCheckTime(full).toISOString());
});
