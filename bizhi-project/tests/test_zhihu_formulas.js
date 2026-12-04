"use strict";

const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const ROOT = path.join(__dirname, "..");
const URL = "https://www.zhihu.com/question/123/answer/456";
const text = (value) => ({ nodeType: 3, textContent: value });

function element(tag, attributes = {}, children = []) {
  return {
    nodeType: 1, tagName: tag.toUpperCase(), childNodes: children,
    textContent: children.map((node) => node.textContent || "").join(""),
    classList: { contains: (name) => (attributes.class || "").split(" ").includes(name) },
    getAttribute: (name) => attributes[name] ?? null,
    querySelector: () => null,
    querySelectorAll: () => []
  };
}

function collect(children) {
  const body = element("div", {}, children);
  body.innerText = "Rendered source formula.";
  const card = {
    querySelectorAll: (selector) => selector === 'meta[itemprop="url"]'
      ? [element("meta", { content: URL })] : [],
    querySelector: (selector) => ({
      ".RichText.ztext": body,
      ".AuthorInfo-name a": { textContent: "Creator", href: "https://www.zhihu.com/people/Creator" },
      'meta[itemprop="dateCreated"],meta[itemprop="datePublished"]': element("meta", { content: "2026-12-01T15:11:58Z" }),
      'meta[itemprop="dateModified"]': element("meta", { content: "2026-12-01T15:11:58Z" })
    }[selector] || null)
  };
  const context = vm.createContext({ document: {
    querySelectorAll: () => [card],
    querySelector: () => ({ textContent: "Source question" })
  } });
  const source = fs.readFileSync(path.join(ROOT, "browser-adapters/zhihu-original.js"), "utf8");
  return vm.runInContext(source, context)(URL);
}

test("MathJax wrappers retain exact source TeX once, including nested powers and escaping", () => {
  const tex = "\\frac{e^{-x^2}}{1+x} < y & \\\"quoted\\\"";
  const formula = element("span", { class: "ztext-math", "data-tex": tex }, [
    element("span", {}, [
      element("svg", {}, [text("duplicate visual glyphs")]),
      element("span", { class: "MJX_Assistive_MathML" }, [
        element("math", {}, [element("msup", {}, [text("e"), text("-x2")])])
      ]),
      element("script", { type: "math/tex" }, [text("duplicate script source")])
    ])
  ]);
  const result = collect([element("p", {}, [text("Before "), formula, text(" after.")])]);
  assert.equal(result.omitted.length, 0);
  assert.equal((result.body.html.match(/<code /g) || []).length, 1);
  assert.equal(result.body.html.includes("duplicate"), false);
  const script = "import json,sys; from bizhiproof.safety import sanitize_html; print(json.dumps(sanitize_html(json.load(sys.stdin))))";
  const [cleaned, plain] = JSON.parse(execFileSync("python3", ["-c", script], {
    cwd: ROOT, input: JSON.stringify(result.body.html), encoding: "utf8"
  }));
  assert.equal(plain, "Before \\(" + tex + "\\) after.");
  assert.equal(cleaned.includes("data-tex="), true);
  assert.equal(cleaned.includes("&lt; y &amp;"), true);
});

test("unsupported MathML without observed TeX remains incomplete", () => {
  const result = collect([element("span", { class: "ztext-math", "data-tex": " " }, [
    element("math", {}, [text("unresolved formula")])
  ])]);
  assert.equal(result.omitted.length, 1);
  assert.equal(result.omitted[0].tag, "math");
  assert.equal(result.body.html.includes("<code"), false);
});
