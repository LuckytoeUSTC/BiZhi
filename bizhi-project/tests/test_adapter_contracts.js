"use strict";

const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const ROOT = path.join(__dirname, "..");
const VIDEO = "https://www.bilibili.com/video/BV1Tg1SzUEvK/";
const DYNAMIC = "https://t.bilibili.com/123456789";
const OPUS = "https://www.bilibili.com/opus/123456789";
const NODE = { TEXT_NODE: 3, ELEMENT_NODE: 1 };

function surface(fields = {}, selectors = {}, lists = {}) {
  return {
    nodeType: 1, tagName: "DIV", childNodes: [],
    getAttribute: () => null,
    closest: () => null,
    getClientRects: () => [{}],
    querySelector: (selector) => selectors[selector] || null,
    querySelectorAll: (selector) => lists[selector] || [],
    ...fields
  };
}

function commentNode(uid, name, value, display = "1 hour ago", media = null) {
  const content = media?.content || surface({ textContent: value, childNodes: [{ nodeType: 3, textContent: value }] });
  const info = surface({}, {
    "#user-name": surface({ getAttribute: (name) => name === "data-user-profile-id" ? uid : null }),
    "#user-name a": { innerText: name, href: "https://space.bilibili.com/" + uid }
  });
  const actions = surface({}, { "#pubdate": { innerText: display } });
  return surface({ shadowRoot: surface({}, {
    "bili-comment-user-info": { shadowRoot: info },
    "bili-rich-text": { shadowRoot: surface({}, { "#contents": content }) },
    "bili-comment-pictures-renderer": media?.pictures || null,
    "bili-comment-action-buttons-renderer": { shadowRoot: actions }
  }) });
}

function sourceDocument({ expanded = false, pending = false, segmentedDescription = false, staffRoles = null, commentMedia = null, commentState = "ready", pageAlert = "" } = {}) {
  const replies = [commentNode("123", expanded ? "Renamed reader" : "Reader", "Initially visible reply.", expanded ? "2 hours ago" : "1 hour ago", commentMedia)];
  if (expanded) replies.push(commentNode("456", "Another reader", "An unrelated expanded reply."));
  const repliesRoot = surface({}, { "#view-more": pending ? { innerText: "View more replies", getClientRects: () => [{}] } : null }, {
    "bili-comment-reply-renderer": replies
  });
  const thread = surface({ shadowRoot: surface({}, {
    "bili-comment-renderer": commentNode("180947374", "Creator", commentState === "hydrating" ? "" : "A substantive creator explanation."),
    "bili-comment-replies-renderer": { shadowRoot: repliesRoot }
  }) });
  const noThreads = ["loading", "empty", "terminal_without_count", "blocked", "error"].includes(commentState);
  const comments = surface({}, {
    "bili-comments-header-renderer": { shadowRoot: surface({}, { "#count": { innerText: commentState === "terminal_without_count" ? "" : noThreads ? "0" : expanded || pending ? "3" : "2" } }) },
    "#end": { innerText: commentState === "loading" ? "" : "\u6ca1\u6709\u66f4\u591a\u8bc4\u8bba", getClientRects: () => [{}] },
    "#error": ["blocked", "error"].includes(commentState) ? surface({ innerText: commentState === "blocked" ? "Verification required" : "Loading failed" }) : null
  }, { "bili-comment-thread-renderer": noThreads ? [] : [thread] });
  const body = { innerText: "Observed video description." };
  Object.defineProperty(body, "innerHTML", { get() { throw new Error("Unused video markup must not be read."); } });
  const fullDescription = segmentedDescription
    ? { innerText: "First paragraph.\n\nSecond paragraph with a source link.\n@Creator " }
    : body;
  const description = surface({ textContent: fullDescription.innerText }, {
    ".desc-info-text": segmentedDescription ? { innerText: "First paragraph." } : body,
    ".basic-desc-info": fullDescription,
    ".toggle-btn": { innerText: "Collapse" }
  });
  return surface({ readyState: "complete" }, {
    "bili-comments": commentState === "missing" ? null : { shadowRoot: commentState === "unmounted" ? null : comments },
    "a.up-name": staffRoles ? null : { innerText: "Creator", href: "https://space.bilibili.com/180947374" },
    "#viewbox_report h1": { innerText: "Video title" },
    "#viewbox_report": { innerText: "2026-12-01 08:30:00" },
    "#v_desc": description,
    ".opus-module-content": surface({ innerText: "Observed dynamic.", innerHTML: "<p>Observed dynamic.</p>" })
  }, { "[role=\"alert\"]": pageAlert ? [surface({ innerText: pageAlert })] : [], ".staff-info": (staffRoles || []).map((role, index) => surface({}, {
    ".info-tag": { innerText: role },
    "a.staff-name": { innerText: "Staff " + index, href: "https://space.bilibili.com/" + (800 + index) }
  })) });
}

function collect(file, argument, current = VIDEO, fixture = {}) {
  const source = fs.readFileSync(path.join(ROOT, "browser-adapters", file), "utf8");
  const context = vm.createContext({
    URL, Node: NODE, location: new URL(current), document: sourceDocument(fixture),
    getComputedStyle: () => ({ display: "block", visibility: "visible" })
  });
  return vm.runInContext(source, context)(argument);
}

test("discussion previews require explicit initial evidence and never use legacy root positions", () => {
  const base = { url: VIDEO, item_id: "fixture" };
  for (const phase of [undefined, "unknown", "expanded", "invalid"]) {
    const result = collect("bilibili-comments.js", { ...base, preview_phase: phase });
    assert.equal(result.threads[0].replies[0].is_default_preview, false);
    assert.equal(result.acquisition.replies_complete, false);
    assert.equal(result.acquisition.default_preview_complete, undefined);
    assert.equal(result.acquisition.creator_scan_complete, undefined);
  }
  const initial = collect("bilibili-comments.js", { ...base, preview_phase: "initial" });
  assert.equal(initial.threads[0].replies[0].is_default_preview, true);
  assert.equal(initial.acquisition.replies_complete, true);
  assert.equal(initial.acquisition.default_preview_complete, undefined);
  const legacy = collect("bilibili-comments.js", { ...base, preview_phase: "initial", expanded_root_indices: [0] });
  assert.equal(legacy.threads[0].replies[0].is_default_preview, false);
  assert.equal(legacy.diagnostics.preview_phase, "unknown");
  assert.match(legacy.diagnostics.warnings[0], /indices are ignored/);
});

test("initial readiness distinguishes delayed mounts from a verified empty discussion", () => {
  const options = { url: VIDEO, item_id: "bilibili:video:BV1Tg1SzUEvK", preview_phase: "initial" };
  for (const [commentState, state] of [["missing", "missing_component"], ["unmounted", "missing_shadow_root"], ["loading", "loading"], ["hydrating", "loading"], ["terminal_without_count", "loading"]]) {
    const probe = collect("bilibili-comments.js", { ...options, readiness_only: true }, VIDEO, { commentState });
    assert.equal(probe.capture_kind, "readiness");
    assert.equal(probe.ready, false);
    assert.equal(probe.readiness.state, state);
    assert.equal(Object.hasOwn(probe, "threads"), false);
    assert.match(probe.wait_selector, /bili-comment-renderer:has/);
    const failed = collect("bilibili-comments.js", options, VIDEO, { commentState });
    assert.equal(failed.capture_kind, "failure");
    assert.equal(failed.item_id, options.item_id);
    assert.ok(Number.isFinite(Date.parse(failed.observed_at)));
    assert.equal(Object.hasOwn(failed, "threads"), false);
    assert.equal(Object.hasOwn(failed, "acquisition"), false);
  }
  const ready = collect("bilibili-comments.js", { ...options, readiness_only: true });
  assert.equal(ready.ready, true);
  const initial = collect("bilibili-comments.js", options);
  assert.equal(initial.threads[0].replies[0].is_default_preview, true);
  const empty = collect("bilibili-comments.js", options, VIDEO, { commentState: "empty" });
  assert.equal(empty.capture_kind, "snapshot");
  assert.equal(empty.diagnostics.readiness.state, "empty");
  assert.equal(empty.threads.length, 0);
  assert.equal(empty.acquisition.total_count, 0);
  assert.equal(empty.acquisition.root_scan_complete, true);
});

test("source blocks and a bounded readiness failure stop without collecting late content", () => {
  const options = { url: VIDEO, item_id: "bilibili:video:BV1Tg1SzUEvK", preview_phase: "initial" };
  for (const [commentState, status] of [["blocked", "blocked"], ["error", "failed"]]) {
    const result = collect("bilibili-comments.js", { ...options, readiness_only: true }, VIDEO, { commentState });
    assert.equal(result.capture_kind, "failure");
    assert.equal(result.attempt_status, status);
    assert.ok(result.error);
    assert.equal(Object.hasOwn(result, "wait_selector"), false);
  }
  const timeout = collect("bilibili-comments.js", { ...options, initial_readiness_error: "Timeout 10000ms exceeded" });
  assert.equal(timeout.error_code, "initial_readiness_timeout");
  assert.equal(timeout.diagnostics.readiness.state, "ready");
  assert.equal(Object.hasOwn(timeout, "threads"), false);
  assert.equal(Object.hasOwn(timeout, "acquisition"), false);
  const otherError = collect("bilibili-comments.js", { ...options, initial_readiness_error: "Target closed" });
  assert.equal(otherError.error_code, "initial_readiness_wait_failed");
  const unrelated = collect("bilibili-comments.js", options, VIDEO, { pageAlert: "Video loading failed" });
  assert.equal(unrelated.capture_kind, "snapshot");
  const pageBlock = collect("bilibili-comments.js", options, VIDEO, { pageAlert: "Verification required" });
  assert.equal(pageBlock.attempt_status, "blocked");
});

test("late inline search icons do not become attachments or change default-preview media identity", () => {
  const pictureURL = "https://i0.hdslb.com/bfs/new_dyn/source-picture.png";
  const inlineURL = "https://i0.hdslb.com/bfs/reply/source-diagram.png";
  const iconURL = "https://i0.hdslb.com/bfs/reply/search-icon.png";
  const image = (url, ancestor = null) => surface({
    tagName: "IMG",
    getAttribute: (name) => name === "src" ? url : null,
    closest: (selector) => selector === 'a[data-type="search"]' ? ancestor : null
  });
  function media(withIcon) {
    const link = surface({
      tagName: "A", href: "https://search.bilibili.com/all?keyword=Lean",
      getAttribute: (name) => name === "data-type" ? "search" : null,
      childNodes: [{ nodeType: 3, textContent: "Lean reference" }]
    });
    const inline = image(inlineURL);
    const icon = image(iconURL, link);
    if (withIcon) link.childNodes.unshift(icon);
    return {
      content: surface({
        textContent: "See Lean reference.",
        childNodes: [{ nodeType: 3, textContent: "See " }, link, { nodeType: 3, textContent: "." }, inline]
      }, {}, { img: withIcon ? [icon, inline] : [inline] }),
      pictures: surface({ shadowRoot: surface({}, {}, { "#content img": [image(pictureURL)] }) })
    };
  }
  const base = { url: VIDEO, item_id: "fixture" };
  const initial = collect("bilibili-comments.js", { ...base, preview_phase: "initial" }, VIDEO, { commentMedia: media(false) });
  const expanded = collect("bilibili-comments.js", { ...base, preview_phase: "expanded" }, VIDEO, { commentMedia: media(true) });
  for (const observed of [initial, expanded]) {
    const reply = observed.threads[0].replies[0];
    assert.equal(reply.text, "See Lean reference.");
    assert.deepEqual(Array.from(reply.images, (item) => item.url), [pictureURL, inlineURL]);
    assert.equal(observed.acquisition.omitted_media.length, 0);
  }
  assert.equal(JSON.stringify(initial.threads[0].replies[0].images), JSON.stringify(expanded.threads[0].replies[0].images));
  assert.equal(initial.threads[0].replies[0].is_default_preview, true);
  assert.equal(expanded.threads[0].replies[0].is_default_preview, false);
});

test("styled video-link icons remain text references while ordinary linked pictures remain attachments", () => {
  const iconURL = "https://i0.hdslb.com/bfs/activity-plat/static/video-link-icon.png";
  const pictureURL = "https://i0.hdslb.com/bfs/reply/linked-picture.png";
  function media(withIcon) {
    const link = surface({
      tagName: "A", href: VIDEO,
      getAttribute: (name) => name === "style" ? "--icon-width:1.2em;--icon-height:1.2em;" : null,
      childNodes: [{ nodeType: 3, textContent: "Related video" }]
    });
    const icon = surface({
      tagName: "IMG",
      getAttribute: (name) => ({ src: iconURL, style: "width:var(--icon-width);height:var(--icon-height);" })[name] || null,
      closest: (selector) => selector === 'a[data-type="link"]' ? link : null
    });
    const picture = surface({
      tagName: "IMG",
      getAttribute: (name) => name === "src" ? pictureURL : null,
      closest: (selector) => selector === 'a[data-type="link"]' ? surface({ tagName: "A" }) : null
    });
    if (withIcon) link.childNodes.unshift(icon);
    return { content: surface({
      textContent: "Related video", childNodes: [link, picture]
    }, {}, { img: withIcon ? [icon, picture] : [picture] }) };
  }
  const observations = [false, true].map((expanded) => collect("bilibili-comments.js", {
    url: VIDEO, item_id: "fixture", preview_phase: expanded ? "expanded" : "initial"
  }, VIDEO, { commentMedia: media(expanded) }));
  for (const observed of observations) {
    const reply = observed.threads[0].replies[0];
    assert.equal(reply.text, "Related video");
    assert.deepEqual(Array.from(reply.images, (item) => item.url), [pictureURL]);
  }
  assert.equal(JSON.stringify(observations[0].threads[0].replies[0].images), JSON.stringify(observations[1].threads[0].replies[0].images));
});

test("initial previews survive expanded supplements through existing stable identity and merge rules", () => {
  const base = { url: VIDEO, item_id: "fixture" };
  const initial = collect("bilibili-comments.js", { ...base, preview_phase: "initial" }, VIDEO, { pending: true });
  const expanded = collect("bilibili-comments.js", { ...base, preview_phase: "expanded" }, VIDEO, { expanded: true });
  assert.equal(initial.threads[0].replies[0].platform_comment_id, null);
  assert.equal(expanded.threads[0].replies[0].is_default_preview, false);
  const script = `
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path('tests').resolve()))
from test_reviews import DEFAULT_SOURCES, REGISTRY, T2, T3, original, seed
from bizhiproof.model import ingest_document, public_feed, walk_comments
from tools.prepare_comments import convert
state = seed(original(uid='180947374'))
identity = next(iter(state['items']))
first_id = None
for index, observed in enumerate(json.load(sys.stdin)):
    observed['item_id'] = identity
    observed['observed_at'] = [T2, T3][index]
    root = observed['threads'][0]
    root['selection'] = {'include': True, 'reason': 'Substantive creator explanation.'}
    for reply in root['replies']:
        reply['selection'] = {'include': False, 'reason': 'Not independently selected.'}
    if index:
        observed['acquisition'].update(creator_scan_complete=True, default_preview_complete=True)
    batches, _ = convert([observed], state, REGISTRY, DEFAULT_SOURCES)
    for _, batch in batches:
        state, _ = ingest_document(state, batch, now=[T2, T3][index], sources=DEFAULT_SOURCES)
    preview = state['items'][identity]['comments']['threads'][0]['replies'][0]
    if not index:
        first_id = preview['id']
    assert preview['id'] == first_id
    assert preview['is_default_preview'] is True
exported = public_feed(state, DEFAULT_SOURCES)['items'][0]['comments']
assert exported['coverage'] == 'complete'
assert len(list(walk_comments(state['items'][identity]['comments']['threads']))) == 3
assert len(list(walk_comments(exported['threads']))) == 2
print(json.dumps(exported['threads'][0]['replies'][0]))
`;
  const retained = JSON.parse(execFileSync("python3", ["-c", script], {
    cwd: ROOT, input: JSON.stringify([initial, expanded]), encoding: "utf8"
  }));
  assert.match(retained.id, /^dom-sha256:/);
  assert.equal(retained.author.name, "Renamed reader");
  assert.equal(retained.created_display, "2 hours ago");
  assert.equal(retained.text, "Initially visible reply.");
  assert.equal(retained.is_default_preview, true);
});

test("Bilibili original and discussion identity guards reject same IDs at unrelated origins or paths", () => {
  const badVideoPages = [
    VIDEO.replace("www.bilibili.com", "example.test"),
    VIDEO.replace("/video/", "/other/"),
    VIDEO.replace("https:", "http:"),
    VIDEO.replace("www.bilibili.com", "www.bilibili.com:8443"),
    VIDEO.replace("www.bilibili.com", "reader@www.bilibili.com"),
    VIDEO.replace("BV1Tg1SzUEvK/", "BV1Tg1SzUEvK-extra/")
  ];
  for (const current of badVideoPages) {
    assert.ok(collect("bilibili-original.js", VIDEO, current).error);
    const failure = collect("bilibili-comments.js", { url: VIDEO }, current);
    assert.equal(failure.error_code, "item_identity_mismatch");
    assert.equal(failure.item_id, "bilibili:video:BV1Tg1SzUEvK");
    assert.ok(failure.observed_at);
  }
  assert.ok(collect("bilibili-original.js", badVideoPages[0]).error);
  assert.equal(collect("bilibili-comments.js", { url: badVideoPages[0] }).error_code, "item_identity_mismatch");
  const video = collect("bilibili-original.js", VIDEO, VIDEO + "?p=2");
  assert.equal(video.body_text, "Observed video description.");
  assert.equal(Object.hasOwn(video, "body_html"), false);
  assert.equal(collect("bilibili-comments.js", { url: VIDEO }, VIDEO + "?p=2").threads.length, 1);
});

test("dynamic identities preserve the documented t-to-opus mapping with the same strict source checks", () => {
  assert.equal(collect("bilibili-dynamic-original.js", DYNAMIC, OPUS).url, DYNAMIC);
  assert.equal(collect("bilibili-comments.js", { url: DYNAMIC }, OPUS).threads.length, 1);
  for (const current of [OPUS.replace("www.bilibili.com", "example.test"), OPUS.replace("https:", "http:"), OPUS.replace("/opus/", "/other/"), OPUS.replace("123456789", "987654321")]) {
    assert.throws(() => collect("bilibili-dynamic-original.js", DYNAMIC, current), /must match/);
    assert.equal(collect("bilibili-comments.js", { url: DYNAMIC }, current).error_code, "item_identity_mismatch");
  }
});

test("video descriptions retain later text spans and creator mentions after expansion", () => {
  const observed = collect("bilibili-original.js", VIDEO, VIDEO, { segmentedDescription: true });
  assert.equal(observed.body_text, "First paragraph.\n\nSecond paragraph with a source link.\n@Creator ");
  assert.equal(observed.body_text.includes("Collapse"), false);
  assert.equal(observed.desc_control, "Collapse");
});

test("collaborative video authors require a unique explicit uploader role", () => {
  const uploader = collect("bilibili-original.js", VIDEO, VIDEO, { staffRoles: ["Planner", "UP\u4e3b", "Performer"] });
  assert.equal(uploader.author.id, "801");
  assert.equal(uploader.author.name, "Staff 1");
  for (const staffRoles of [["Planner", "Performer"], ["UP\u4e3b", "UP\u4e3b"], ["UP\u4e3b collaborator"]]) {
    const unresolved = collect("bilibili-original.js", VIDEO, VIDEO, { staffRoles });
    assert.equal(unresolved.author.id, "");
    assert.equal(unresolved.author.name, "");
  }
});

function element(tag, attributes = {}, children = []) {
  return {
    nodeType: 1, tagName: tag.toUpperCase(), childNodes: children, className: "",
    getAttribute: (name) => attributes[name] ?? null,
    setAttribute(name, value) { attributes[name] = value; },
    append(child) { this.childNodes.push(child); }
  };
}

test("reader sanitization preserves canonical table captions and formula styling without unsafe attributes", () => {
  const text = (value) => ({ nodeType: 3, textContent: value });
  const sourceBody = [
    element("table", {}, [element("caption", {}, [text("Observed table caption")]), element("tbody", {}, [])]),
    element("p", {}, [
      element("img", { src: "https://example.test/formula.png", "data-tex": "x^2", onerror: "run()" }),
      element("img", { src: "https://example.test/picture.png", "data-tex": " " }),
      element("img", { src: "https://example.test/legacy.png", class: "math" }),
      element("script", {}, [text("run()")])
    ])
  ];
  const source = fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8");
  const definitions = source.replace(/\nstartReader\(\);\s*$/, "\n");
  assert.notEqual(definitions, source);
  const context = vm.createContext({
    URL, Node: NODE, window: { location: { href: "https://example.test/reader/" } },
    document: { createElement: (tag) => element(tag), createTextNode: text },
    DOMParser: class { parseFromString() { return { body: { childNodes: sourceBody } }; } }
  });
  vm.runInContext(definitions, context);
  const result = vm.runInContext('sanitizeHTML("fixture", "https://www.zhihu.com/")', context);
  const caption = result.childNodes[0].childNodes[0];
  assert.equal(caption.tagName, "CAPTION");
  assert.equal(caption.childNodes[0].textContent, "Observed table caption");
  const images = result.childNodes[1].childNodes;
  assert.equal(images.length, 3);
  assert.deepEqual(Array.from(images, (image) => image.className), ["formula", "", "formula"]);
  assert.equal(images[0].src, "https://example.test/formula.png");
  assert.equal(images[0].getAttribute("data-tex"), null);
  assert.equal(images[0].getAttribute("onerror"), null);
});
