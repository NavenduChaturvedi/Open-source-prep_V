import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const markdownSource = fs.readFileSync(
  path.resolve(here, "../../academy/static/js/markdown.js"),
  "utf8"
);

vm.runInThisContext(markdownSource, { filename: "markdown.js" });

const { render, escapeHtml, highlightCode } = globalThis.AcademyMarkdown;

test("renders headings, paragraphs and inline formatting", () => {
  const html = render(
    "# Lesson title\n\nHello **bold**, *italic*, _also italic_, ~~old~~ and `inline code`.\n\n## Steps"
  );

  assert.match(html, /<h1>Lesson title<\/h1>/);
  assert.match(html, /<h2>Steps<\/h2>/);
  assert.match(html, /<strong>bold<\/strong>/);
  assert.match(html, /<em>italic<\/em>/);
  assert.match(html, /<em>also italic<\/em>/);
  assert.match(html, /<del>old<\/del>/);
  assert.match(html, /<code>inline code<\/code>/);
  assert.doesNotMatch(html, /\*\*bold\*\*/);
});

test("escapes raw HTML everywhere instead of rendering it", () => {
  const html = render(
    [
      "# <script>alert('heading')</script>",
      "",
      "Paragraph with <img src=x onerror=alert(1)> and <b>raw bold</b>.",
      "",
      "> <iframe src=\"javascript:alert(1)\"></iframe>",
      "",
      "<svg onload=alert(1)>"
    ].join("\n")
  );

  assert.doesNotMatch(html, /<script/i);
  assert.doesNotMatch(html, /<img/i);
  assert.doesNotMatch(html, /<iframe/i);
  assert.doesNotMatch(html, /<svg/i);
  assert.doesNotMatch(html, /<b>raw bold<\/b>/);
  assert.match(html, /&lt;script&gt;/);
  assert.match(html, /&lt;img src=x onerror=alert\(1\)&gt;/);
  assert.match(html, /&lt;b&gt;raw bold&lt;\/b&gt;/);
  assert.match(html, /&lt;iframe/);
  assert.match(html, /&lt;svg onload=alert\(1\)&gt;/);
});

test("renders valid links safely and strips dangerous URL schemes", () => {
  const html = render(
    [
      "[Git](https://git-scm.com)",
      "[Week 1](/weeks/1 \"Week one\")",
      "[Email](mailto:learner@example.com)",
      "[bad js](javascript:alert(1))",
      "[bad data](data:text/html,<script>alert(1)</script>)",
      "[bad file](file:///etc/passwd)",
      "[bad vb](vbscript:msgbox(1))",
      "[protocol relative](//evil.example/path)"
    ].join("\n\n")
  );

  assert.match(
    html,
    /<a href="https:\/\/git-scm\.com" target="_blank" rel="noopener noreferrer">Git<\/a>/
  );
  assert.match(html, /<a href="\/weeks\/1" title="Week one">Week 1<\/a>/);
  assert.match(html, /<a href="mailto:learner@example\.com">Email<\/a>/);
  assert.match(html, /bad js|javascript/);
  assert.doesNotMatch(html, /href="javascript:/i);
  assert.doesNotMatch(html, /href="data:/i);
  assert.doesNotMatch(html, /href="file:/i);
  assert.doesNotMatch(html, /href="vbscript:/i);
  assert.doesNotMatch(html, /href="\/\/evil/i);
  assert.doesNotMatch(html, /<script/i);
});

test("supports autolinks and keeps mailto or http(s) only", () => {
  const html = render(
    "Visit <https://example.com/path> or <mailto:learner@example.com> but <javascript:alert(1)> must stay text."
  );

  assert.match(
    html,
    /<a href="https:\/\/example\.com\/path" target="_blank" rel="noopener noreferrer">https:\/\/example\.com\/path<\/a>/
  );
  assert.match(
    html,
    /<a href="mailto:learner@example\.com">mailto:learner@example\.com<\/a>/
  );
  assert.doesNotMatch(html, /href="javascript:/i);
  assert.match(html, /&lt;javascript:alert\(1\)&gt;/);
});

test("renders unordered, ordered, nested and task lists", () => {
  const html = render(
    [
      "- First item",
      "  - Nested item",
      "    - Deep item",
      "- [x] Completed task",
      "- [ ] Open task",
      "",
      "3. Third",
      "4. Fourth"
    ].join("\n")
  );

  assert.match(html, /<ul>/);
  assert.match(html, /<li>First item<ul><li>Nested item<ul><li>Deep item<\/li><\/ul><\/li><\/ul><\/li>/);
  assert.match(
    html,
    /<li class="task-list-item"><input type="checkbox" disabled checked aria-label="Completed task"> Completed task<\/li>/
  );
  assert.match(
    html,
    /<li class="task-list-item"><input type="checkbox" disabled aria-label="Incomplete task"> Open task<\/li>/
  );
  assert.match(html, /<ol start="3"><li>Third<\/li><li>Fourth<\/li><\/ol>/);
  // Avoid accidentally nesting an ordered list inside the unordered list.
  assert.match(html, /<\/ul>\n<ol start="3">/);
});

test("renders aligned GFM tables with inline formatting", () => {
  const html = render(
    [
      "| Command | Purpose | Score |",
      "| :--- | :---: | ---: |",
      "| `git status` | Show **status** | 10 |",
      "| `git log` | Show history | 20 |"
    ].join("\n")
  );

  assert.match(html, /<div class="table-wrap"><table>/);
  assert.match(
    html,
    /<thead><tr><th>Command<\/th><th class="align-center">Purpose<\/th><th class="align-right">Score<\/th><\/tr><\/thead>/
  );
  assert.match(
    html,
    /<td><code>git status<\/code><\/td><td class="align-center">Show <strong>status<\/strong><\/td><td class="align-right">10<\/td>/
  );
  assert.match(html, /<td><code>git log<\/code><\/td>/);
  assert.match(html, /<\/tbody><\/table><\/div>/);
});

test("renders pipe lines without a separator as a line-broken paragraph", () => {
  const html = render(
    "| First pipe line | value |\n| Second pipe line | value |\n\nNormal paragraph."
  );

  assert.doesNotMatch(html, /<table/);
  assert.match(
    html,
    /<p>\| First pipe line \| value \|<br>\n\| Second pipe line \| value \|<\/p>/
  );
  assert.match(html, /<p>Normal paragraph\.<\/p>/);
});

test("renders blockquotes, horizontal rules and hard line breaks", () => {
  const html = render(
    [
      "> A quote",
      ">",
      "> - quoted item",
      "",
      "---",
      "",
      "Line one  ",
      "Line two"
    ].join("\n")
  );

  assert.match(
    html,
    /<blockquote><p>A quote<\/p>\s*<ul><li>quoted item<\/li><\/ul><\/blockquote>/
  );
  assert.match(html, /<hr>/);
  assert.match(html, /<p>Line one<br>\nLine two<\/p>/);
});

test("renders fenced code blocks with escaped content and highlighting", () => {
  const html = render(
    [
      "```python",
      "def greet(name):",
      "    # say hello",
      "    return \"<hello>\" + name",
      "```",
      "",
      "```unknown",
      "<script>alert(1)</script>",
      "```"
    ].join("\n")
  );

  assert.match(html, /<div class="code-block">/);
  assert.match(html, /<span class="code-lang">python<\/span>/);
  assert.match(html, /aria-label="Copy python code to clipboard">Copy<\/button>/);
  assert.match(html, /<code class="language-python">/);
  assert.match(html, /<span class="tok-keyword">def<\/span>/);
  assert.match(html, /<span class="tok-comment"># say hello<\/span>/);
  assert.match(html, /<span class="tok-string">&quot;&lt;hello&gt;&quot;<\/span>/);
  assert.doesNotMatch(html, /<script/i);
  assert.match(html, /&lt;script&gt;alert\(1\)&lt;\/script&gt;/);
  assert.match(html, /<code class="language-unknown">/);
});

test("highlightCode handles supported languages and safely falls back", () => {
  const python = highlightCode("def run():\n    return 42  # done", "python");
  assert.match(python, /<span class="tok-keyword">def<\/span>/);
  assert.match(python, /<span class="tok-number">42<\/span>/);
  assert.match(python, /<span class="tok-comment"># done<\/span>/);

  const javascript = highlightCode("const answer = 42; // note\nconsole.log('ok');", "js");
  assert.match(javascript, /<span class="tok-keyword">const<\/span>/);
  assert.match(javascript, /<span class="tok-comment">\/\/ note<\/span>/);
  assert.match(javascript, /<span class="tok-string">&#39;ok&#39;<\/span>/);

  const unknown = highlightCode("<b>plain & safe</b>", "not-a-real-language");
  assert.equal(unknown, "&lt;b&gt;plain &amp; safe&lt;/b&gt;");
  const escaped = highlightCode("</script><img src=x onerror=1>", "python");
  assert.doesNotMatch(escaped, /<script|<img/i);
});

test("escapeHtml covers all five HTML-sensitive characters and empty values", () => {
  assert.equal(
    escapeHtml(`<tag attr="value" data-x='1'>&</tag>`),
    "&lt;tag attr=&quot;value&quot; data-x=&#39;1&#39;&gt;&amp;&lt;/tag&gt;"
  );
  assert.equal(escapeHtml(null), "");
  assert.equal(render(null), "");
  assert.equal(render(""), "");
});
