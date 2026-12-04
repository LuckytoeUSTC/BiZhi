"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

test("the full dynamic page retains text while excluding gallery labels and empty image sources", () => {
  const url = "https://t.bilibili.com/123456789";
  const visibleImage = {
    currentSrc: "https://example.test/picture.png@264w",
    alt: "Observed picture",
    getAttribute: () => "//example.test/picture.png@264w",
    getClientRects: () => [{}], closest: () => null
  };
  const emptyImage = { ...visibleImage, currentSrc: url, getAttribute: () => "" };
  const content = {
    innerText: "Title\nOriginal paragraph.\nView larger\nRotate left",
    innerHTML: "<div>Observed fixture</div>",
    querySelector: (selector) => ({
      ".dyn-card-opus__summary": { innerText: "Original paragraph.\n\nSecond paragraph." },
      ".dyn-card-opus__title": { textContent: "Title" }
    })[selector] || null,
    querySelectorAll: (selector) => selector === "img" ? [visibleImage, emptyImage] : []
  };
  const nodes = {
    ".bili-dyn-content__orig .dyn-card-opus": content,
    ".bili-dyn-title__text": { textContent: "Creator" },
    ".bili-dyn-time": { textContent: "2026-12-01 21:22" }
  };
  const context = vm.createContext({ URL, location: new URL(url),
    document: { querySelector: (selector) => nodes[selector] || null },
    getComputedStyle: () => ({ display: "block", visibility: "visible" }) });
  const source = fs.readFileSync(path.join(__dirname, "../browser-adapters/bilibili-dynamic-original.js"), "utf8");
  const result = vm.runInContext(source, context)(url);
  assert.equal(result.body.text, "Original paragraph.\n\nSecond paragraph.");
  assert.equal(result.author_name, "Creator");
  assert.equal(result.title, "Title");
  assert.equal(result.image_candidates.length, 1);
  assert.equal(result.body_complete, false);
  assert.equal(result.author_profile_observed, null);
});
