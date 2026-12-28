/* Safe, dependency-free Markdown renderer for GSoC Academy lessons.
   Supports headings, paragraphs, lists, tables, blockquotes, links, inline
   code and fenced code blocks with lightweight syntax highlighting.
   Raw HTML is always escaped. */
(function (global) {
  "use strict";

  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  /* ---------- Lightweight syntax highlighting ---------- */

  var HIGHLIGHT_SPECS = {
    python: {
      comment: "#[^\\n]*",
      string:
        '"""[\\s\\S]*?"""|\'\'\'[\\s\\S]*?\'\'\'|"(?:\\\\.|[^"\\\\\\n])*"|\'(?:\\\\.|[^\'\\\\\\n])*\'',
      variable: "\\b(?:self|cls)\\b",
      keyword:
        "\\b(?:False|None|True|and|as|assert|async|await|break|class|continue|def|del|elif|else|except|finally|for|from|global|if|import|in|is|lambda|nonlocal|not|or|pass|raise|return|try|while|with|yield|match|case)\\b",
      number: "\\b(?:0[xX][0-9a-fA-F]+|\\d+(?:\\.\\d+)?)\\b"
    },
    powershell: {
      flags: "gim",
      comment: "#[^\\n]*|<#[\\s\\S]*?#>",
      string:
        '"(?:\\\\.|[^"\\\\\\n])*"|\'(?:\\\\.|[^\'\\\\\\n])*\'',
      variable: "\\$[A-Za-z_][\\w]*(?::[\\w]+)?|\\$[_?]",
      function: "\\b[A-Za-z]+-[A-Za-z]+\\b",
      keyword:
        "\\b(?:begin|break|catch|class|continue|data|do|dynamicparam|else|elseif|end|enum|exit|filter|finally|for|foreach|from|function|if|in|param|process|return|switch|throw|trap|try|until|using|while|workflow)\\b",
      number: "\\b\\d+(?:\\.\\d+)?\\b"
    },
    bash: {
      comment: "#[^\\n]*",
      string:
        '"(?:\\\\.|[^"\\\\])*"|\'[^\']*\'',
      variable: "\\$\\{?[A-Za-z_][\\w]*\\}?|\\$[0-9@#?$!*-]",
      keyword:
        "\\b(?:if|then|else|elif|fi|for|in|do|done|while|until|case|esac|function|return|exit|export|local|readonly|set|unset|source|alias|echo|printf|cd|sudo)\\b",
      number: "\\b\\d+(?:\\.\\d+)?\\b"
    },
    sh: {
      alias: "bash"
    },
    shell: {
      alias: "bash"
    },
    sql: {
      flags: "gim",
      comment: "--[^\\n]*|/\\*[\\s\\S]*?\\*/",
      string: "'(?:''|[^'])*'|\"(?:\\\"\"|[^\"])*\"",
      keyword:
        "\\b(?:select|from|where|insert|into|values|update|set|delete|create|table|alter|drop|index|view|join|left|right|inner|outer|on|group|by|order|having|limit|offset|as|and|or|not|null|is|in|exists|distinct|union|all|primary|key|foreign|references|default|constraint|check|between|like|case|when|then|else|end|asc|desc)\\b",
      number: "\\b\\d+(?:\\.\\d+)?\\b"
    },
    json: {
      comment: "(?!)",
      string: '"(?:\\\\.|[^"\\\\\\n])*"',
      keyword: "\\b(?:true|false|null)\\b",
      number: "-?\\b\\d+(?:\\.\\d+)?(?:[eE][+-]?\\d+)?\\b"
    },
    javascript: {
      comment: "//[^\\n]*|/\\*[\\s\\S]*?\\*/",
      string:
        '"(?:\\\\.|[^"\\\\\\n])*"|\'(?:\\\\.|[^\'\\\\\\n])*\'|`(?:\\\\.|[^`\\\\])*`',
      variable: "\\b(?:this|super)\\b",
      keyword:
        "\\b(?:async|await|break|case|catch|class|const|continue|debugger|default|delete|do|else|export|extends|finally|for|from|function|if|import|in|instanceof|let|new|of|return|static|switch|throw|try|typeof|var|void|while|with|yield|true|false|null|undefined)\\b",
      number: "\\b\\d+(?:\\.\\d+)?\\b"
    },
    js: {
      alias: "javascript"
    },
    gitignore: {
      comment: "#[^\\n]*",
      keyword: "!",
      string: "(?!)",
      number: "(?!)"
    },
    html: {
      comment: "<!--[\\s\\S]*?-->",
      string: '"(?:[^"\\n]*)"|\'[^\'\\n]*\'',
      keyword: "</?[A-Za-z][\\w-]*",
      number: "(?!)"
    }
  };

  var compiledPatterns = {};

  function normalizeLanguage(language) {
    var value = String(language || "").trim().toLowerCase();
    if (!value) return "";
    var base = value.split(/[\s,{]/)[0];
    return base.replace(/[^a-z0-9+#.-]/g, "");
  }

  function resolveSpec(language) {
    var key = normalizeLanguage(language);
    if (!key) return null;
    var seen = {};
    while (HIGHLIGHT_SPECS[key] && HIGHLIGHT_SPECS[key].alias) {
      if (seen[key]) return null;
      seen[key] = true;
      key = HIGHLIGHT_SPECS[key].alias;
    }
    return { key: key, spec: HIGHLIGHT_SPECS[key] || null };
  }

  function compilePattern(key, spec) {
    if (compiledPatterns[key]) return compiledPatterns[key];
    var groups = ["comment", "string", "variable", "function", "keyword", "number"];
    var parts = [];
    groups.forEach(function (name) {
      parts.push("(?<" + name + ">" + (spec[name] || "(?!)") + ")");
    });
    var flags = spec.flags || "gm";
    var pattern = new RegExp(parts.join("|"), flags);
    compiledPatterns[key] = pattern;
    return pattern;
  }

  function highlightCode(code, language) {
    var resolved = resolveSpec(language);
    if (!resolved || !resolved.spec) return escapeHtml(code);
    var pattern;
    try {
      pattern = compilePattern(resolved.key, resolved.spec);
    } catch (_error) {
      return escapeHtml(code);
    }
    pattern.lastIndex = 0;
    var output = "";
    var lastIndex = 0;
    var match;
    var names = ["comment", "string", "variable", "function", "keyword", "number"];
    while ((match = pattern.exec(code)) !== null) {
      if (match[0].length === 0) {
        pattern.lastIndex += 1;
        continue;
      }
      if (match.index > lastIndex) {
        output += escapeHtml(code.slice(lastIndex, match.index));
      }
      var tokenType = "plain";
      for (var i = 0; i < names.length; i += 1) {
        if (match.groups && match.groups[names[i]] !== undefined) {
          tokenType = names[i];
          break;
        }
      }
      if (tokenType === "plain") {
        output += escapeHtml(match[0]);
      } else {
        output += '<span class="tok-' + tokenType + '">' + escapeHtml(match[0]) + "</span>";
      }
      lastIndex = match.index + match[0].length;
    }
    output += escapeHtml(code.slice(lastIndex));
    return output;
  }

  /* ---------- Inline Markdown ---------- */

  function safeUrl(raw) {
    var url = String(raw || "").trim();
    if (!url) return null;
    var compact = url.replace(/[\u0000-\u0020\u007f-\u009f]+/g, "").toLowerCase();
    if (/^(?:javascript|data|vbscript|file):/.test(compact)) return null;
    if (/^[a-z][a-z0-9+.-]*:/.test(compact)) {
      return /^(?:https?|mailto):/.test(compact) ? url : null;
    }
    if (url.indexOf("//") === 0) return null;
    return url;
  }

  function formatText(escaped) {
    return escaped
      .replace(/~~(?=\S)([\s\S]*?\S)~~/g, "<del>$1</del>")
      .replace(/\*\*(?=\S)([\s\S]*?\S)\*\*/g, "<strong>$1</strong>")
      .replace(/__(?=\S)([\s\S]*?\S)__/g, "<strong>$1</strong>")
      .replace(/(^|[\s(])\*(?=\S)([^*\n]+?)(?<=\S)\*(?=$|[\s).,;:!?])/g, "$1<em>$2</em>")
      .replace(/(^|[\s(])_(?=\S)([^_\n]+?)(?<=\S)_(?=$|[\s).,;:!?])/g, "$1<em>$2</em>");
  }

  function renderInline(raw, options) {
    var text = String(raw == null ? "" : raw);
    var allowLinks = !options || options.allowLinks !== false;
    var textBuffer = "";
    var tokens = [];
    var tokenPrefix = "\uE000";
    while (text.indexOf(tokenPrefix) !== -1) tokenPrefix += "\uE000";
    var index = 0;

    function addToken(html) {
      var tokenIndex = tokens.length;
      tokens.push(html);
      textBuffer += tokenPrefix + String(tokenIndex) + tokenPrefix;
    }

    while (index < text.length) {
      var character = text[index];

      if (character === "`") {
        var tickCount = 0;
        while (text[index + tickCount] === "`") tickCount += 1;
        var fence = "`".repeat(tickCount);
        var closing = text.indexOf(fence, index + tickCount);
        if (closing !== -1) {
          var inlineCode = text.slice(index + tickCount, closing);
          if (
            inlineCode.length >= 2 &&
            inlineCode.charAt(0) === " " &&
            inlineCode.charAt(inlineCode.length - 1) === " " &&
            inlineCode.trim() !== ""
          ) {
            inlineCode = inlineCode.slice(1, -1);
          }
          addToken("<code>" + escapeHtml(inlineCode) + "</code>");
          index = closing + tickCount;
          continue;
        }
        textBuffer += text.slice(index, index + tickCount);
        index += tickCount;
        continue;
      }

      if (character === "[" && allowLinks) {
        var linkMatch = text.slice(index).match(/^\[([^\]\n]+)\]\(([^)\s]+)(?:\s+"([^"\n]*)")?\)/);
        if (linkMatch) {
          var labelHtml = renderInline(linkMatch[1], { allowLinks: false });
          var href = safeUrl(linkMatch[2]);
          if (href) {
            var external = /^https?:/i.test(href);
            var title = linkMatch[3] ? ' title="' + escapeHtml(linkMatch[3]) + '"' : "";
            addToken(
              '<a href="' +
                escapeHtml(href) +
                '"' +
                title +
                (external ? ' target="_blank" rel="noopener noreferrer"' : "") +
                ">" +
                labelHtml +
                "</a>"
            );
          } else {
            addToken(labelHtml);
          }
          index += linkMatch[0].length;
          continue;
        }
      }

      if (character === "<" && allowLinks) {
        var autoMatch = text.slice(index).match(/^<((?:https?:\/\/|mailto:)[^>\s]+)>/i);
        if (autoMatch) {
          var autoHref = safeUrl(autoMatch[1]);
          if (autoHref) {
            var autoExternal = /^https?:/i.test(autoHref);
            addToken(
              '<a href="' +
                escapeHtml(autoHref) +
                '"' +
                (autoExternal ? ' target="_blank" rel="noopener noreferrer"' : "") +
                ">" +
                escapeHtml(autoMatch[1]) +
                "</a>"
            );
          } else {
            textBuffer += autoMatch[0];
          }
          index += autoMatch[0].length;
          continue;
        }
      }

      textBuffer += character;
      index += 1;
    }

    var rendered = formatText(escapeHtml(textBuffer));
    if (!tokens.length) return rendered;
    var tokenPattern = new RegExp(tokenPrefix.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "(\\d+)" + tokenPrefix.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "g");
    return rendered.replace(tokenPattern, function (_match, tokenIndex) {
      return tokens[Number(tokenIndex)];
    });
  }

  /* ---------- Block helpers ---------- */

  function renderCodeBlock(code, info) {
    var infoText = String(info || "").trim();
    var firstWord = infoText ? infoText.split(/\s+/)[0] : "";
    var language = normalizeLanguage(firstWord);
    var label = firstWord || "code";
    var highlighted = highlightCode(code, language);
    var languageClass = language ? ' class="language-' + escapeHtml(language) + '"' : "";
    return (
      '<div class="code-block">' +
      '<div class="code-block-header">' +
      '<span class="code-lang">' +
      escapeHtml(label) +
      "</span>" +
      '<button type="button" class="code-copy-btn" data-code-copy aria-label="Copy ' +
      escapeHtml(label) +
      ' code to clipboard">Copy</button>' +
      "</div>" +
      "<pre><code" +
      languageClass +
      ">" +
      highlighted +
      "</code></pre>" +
      "</div>"
    );
  }

  function renderParagraph(lines) {
    var parts = [];
    var everyPipeRow = lines.length > 0 && lines.every(function (line) {
      var trimmed = line.trim();
      return trimmed.charAt(0) === "|" || trimmed.charAt(trimmed.length - 1) === "|";
    });

    lines.forEach(function (line, index) {
      var content = line;
      var hardBreak = false;
      if (/ {2,}$/.test(content)) {
        hardBreak = true;
        content = content.replace(/ {2,}$/, "");
      } else if (/\\$/.test(content)) {
        hardBreak = true;
        content = content.slice(0, -1);
      }
      var rendered = renderInline(content);
      if (hardBreak || everyPipeRow) {
        if (index < lines.length - 1) rendered += "<br>";
      }
      parts.push(rendered);
    });

    return "<p>" + parts.join("\n") + "</p>";
  }

  function matchListItem(line) {
    var match = line.match(/^([ \t]*)([-*+]|\d+[.)])\s+(.*)$/);
    if (!match) return null;
    var indent = match[1].replace(/\t/g, "    ").length;
    var ordered = /^\d/.test(match[2]);
    var start = ordered ? parseInt(match[2], 10) : 1;
    return {
      indent: indent,
      ordered: ordered,
      start: isNaN(start) ? 1 : start,
      marker: match[2],
      text: match[3]
    };
  }

  function countIndent(line) {
    var match = line.match(/^[ \t]*/);
    return match ? match[0].replace(/\t/g, "    ").length : 0;
  }

  function parseList(lines, start, baseIndent) {
    var first = matchListItem(lines[start]);
    var ordered = first.ordered;
    var startNumber = first.start;
    var items = [];
    var index = start;

    while (index < lines.length) {
      var item = matchListItem(lines[index]);
      if (!item) {
        if (lines[index].trim() === "" && index + 1 < lines.length) {
          var afterBlank = matchListItem(lines[index + 1]);
          if (afterBlank && afterBlank.indent === baseIndent && afterBlank.ordered === ordered) {
            index += 1;
            continue;
          }
        }
        break;
      }
      if (item.indent < baseIndent) break;
      if (item.indent > baseIndent) break;
      if (item.ordered !== ordered) break;

      index += 1;
      var itemText = item.text;
      var children = [];

      while (index < lines.length) {
        var nextItem = matchListItem(lines[index]);
        if (nextItem) {
          if (nextItem.indent > baseIndent) {
            var nested = parseList(lines, index, nextItem.indent);
            children.push(nested.html);
            index = nested.next;
            continue;
          }
          break;
        }
        if (lines[index].trim() === "") {
          if (index + 1 < lines.length) {
            var peek = matchListItem(lines[index + 1]);
            if (peek && peek.indent > baseIndent) {
              index += 1;
              continue;
            }
          }
          break;
        }
        if (countIndent(lines[index]) > baseIndent) {
          children.push("<br>" + renderInline(lines[index].trim()));
          index += 1;
          continue;
        }
        break;
      }

      var prefix = "";
      var isTask = false;
      var taskMatch = itemText.match(/^\[([ xX])\]\s+(.*)$/);
      if (taskMatch) {
        isTask = true;
        var checked = taskMatch[1].toLowerCase() === "x";
        prefix =
          '<input type="checkbox" disabled' +
          (checked ? " checked" : "") +
          ' aria-label="' +
          (checked ? "Completed task" : "Incomplete task") +
          '"> ';
        itemText = taskMatch[2];
      }

      items.push(
        '<li' +
          (isTask ? ' class="task-list-item"' : "") +
          ">" +
          prefix +
          renderInline(itemText) +
          (children.length ? children.join("") : "") +
          "</li>"
      );
    }

    var tag = ordered ? "ol" : "ul";
    var startAttribute = ordered && startNumber !== 1 ? ' start="' + startNumber + '"' : "";
    return {
      html: "<" + tag + startAttribute + ">" + items.join("") + "</" + tag + ">",
      next: index
    };
  }

  function splitTableRow(line) {
    var trimmed = line.trim();
    if (trimmed.charAt(0) === "|") trimmed = trimmed.slice(1);
    if (trimmed.charAt(trimmed.length - 1) === "|") trimmed = trimmed.slice(0, -1);
    var cells = [];
    var current = "";
    var inCode = false;
    for (var i = 0; i < trimmed.length; i += 1) {
      var character = trimmed[i];
      if (character === "\\" && trimmed[i + 1] === "|") {
        current += "|";
        i += 1;
        continue;
      }
      if (character === "`") inCode = !inCode;
      if (character === "|" && !inCode) {
        cells.push(current.trim());
        current = "";
        continue;
      }
      current += character;
    }
    cells.push(current.trim());
    return cells;
  }

  function isTableSeparator(line) {
    if (!line || line.indexOf("-") === -1) return false;
    var cells = splitTableRow(line);
    if (!cells.length) return false;
    return cells.every(function (cell) {
      return /^:?-{3,}:?$/.test(cell.replace(/\s+/g, ""));
    });
  }

  function renderTable(lines, start) {
    var header = splitTableRow(lines[start]);
    var separator = splitTableRow(lines[start + 1]);
    var alignments = separator.map(function (cell) {
      var compact = cell.replace(/\s+/g, "");
      if (compact.charAt(0) === ":" && compact.charAt(compact.length - 1) === ":") return "center";
      if (compact.charAt(compact.length - 1) === ":") return "right";
      return "left";
    });
    var index = start + 2;
    var rows = [];
    while (index < lines.length && lines[index].trim() !== "" && lines[index].indexOf("|") !== -1) {
      rows.push(splitTableRow(lines[index]));
      index += 1;
    }

    var headHtml = header
      .map(function (cell, cellIndex) {
        var alignment = alignments[cellIndex] || "left";
        var alignClass = alignment !== "left" ? ' class="align-' + alignment + '"' : "";
        return "<th" + alignClass + ">" + renderInline(cell) + "</th>";
      })
      .join("");

    var bodyHtml = rows
      .map(function (row) {
        var cells = [];
        for (var cellIndex = 0; cellIndex < header.length; cellIndex += 1) {
          var alignment = alignments[cellIndex] || "left";
          var alignClass = alignment !== "left" ? ' class="align-' + alignment + '"' : "";
          cells.push("<td" + alignClass + ">" + renderInline(row[cellIndex] || "") + "</td>");
        }
        return "<tr>" + cells.join("") + "</tr>";
      })
      .join("");

    return {
      html:
        '<div class="table-wrap"><table><thead><tr>' +
        headHtml +
        "</tr></thead><tbody>" +
        bodyHtml +
        "</tbody></table></div>",
      next: index
    };
  }

  function isHorizontalRule(line) {
    return /^\s{0,3}([-*_])(?:\s*\1){2,}\s*$/.test(line);
  }

  function isHeading(line) {
    return /^\s{0,3}#{1,6}\s+/.test(line);
  }

  function isFence(line) {
    return /^\s{0,3}(`{3,}|~{3,})/.test(line);
  }

  function isBlockquote(line) {
    return /^\s{0,3}>\s?/.test(line);
  }

  function isBlockStart(lines, index) {
    var line = lines[index];
    if (!line) return false;
    if (isFence(line)) return true;
    if (isHeading(line)) return true;
    if (isHorizontalRule(line)) return true;
    if (isBlockquote(line)) return true;
    if (matchListItem(line)) return true;
    if (
      line.indexOf("|") !== -1 &&
      index + 1 < lines.length &&
      isTableSeparator(lines[index + 1])
    ) {
      return true;
    }
    return false;
  }

  function renderBlocks(lines) {
    var blocks = [];
    var index = 0;

    while (index < lines.length) {
      var line = lines[index];

      if (line.trim() === "") {
        index += 1;
        continue;
      }

      var fenceMatch = line.match(/^\s{0,3}(`{3,}|~{3,})(.*)$/);
      if (fenceMatch) {
        var marker = fenceMatch[1].charAt(0);
        var markerLength = fenceMatch[1].length;
        var info = fenceMatch[2].trim();
        var codeLines = [];
        index += 1;
        var closingPattern = new RegExp(
          "^\\s{0,3}" + (marker === "`" ? "`" : "~") + "{" + markerLength + ",}\\s*$"
        );
        while (index < lines.length && !closingPattern.test(lines[index])) {
          codeLines.push(lines[index]);
          index += 1;
        }
        if (index < lines.length) index += 1;
        blocks.push(renderCodeBlock(codeLines.join("\n"), info));
        continue;
      }

      var headingMatch = line.match(/^\s{0,3}(#{1,6})\s+(.*)$/);
      if (headingMatch) {
        var level = headingMatch[1].length;
        var headingText = headingMatch[2].replace(/\s+#+\s*$/, "");
        blocks.push("<h" + level + ">" + renderInline(headingText) + "</h" + level + ">");
        index += 1;
        continue;
      }

      if (isHorizontalRule(line)) {
        blocks.push("<hr>");
        index += 1;
        continue;
      }

      if (isBlockquote(line)) {
        var quoteLines = [];
        while (index < lines.length && isBlockquote(lines[index])) {
          quoteLines.push(lines[index].replace(/^\s{0,3}>\s?/, ""));
          index += 1;
        }
        blocks.push("<blockquote>" + renderBlocks(quoteLines) + "</blockquote>");
        continue;
      }

      if (
        line.indexOf("|") !== -1 &&
        index + 1 < lines.length &&
        isTableSeparator(lines[index + 1])
      ) {
        var table = renderTable(lines, index);
        blocks.push(table.html);
        index = table.next;
        continue;
      }

      var listItem = matchListItem(line);
      if (listItem) {
        var list = parseList(lines, index, listItem.indent);
        blocks.push(list.html);
        index = list.next;
        continue;
      }

      var paragraphLines = [];
      while (index < lines.length && lines[index].trim() !== "" && !isBlockStart(lines, index)) {
        paragraphLines.push(lines[index]);
        index += 1;
      }
      if (paragraphLines.length) {
        blocks.push(renderParagraph(paragraphLines));
      } else {
        blocks.push(renderParagraph([line]));
        index += 1;
      }
    }

    return blocks.join("\n");
  }

  function render(markdown) {
    var source = String(markdown == null ? "" : markdown).replace(/\r\n?/g, "\n");
    return renderBlocks(source.split("\n"));
  }

  global.AcademyMarkdown = {
    render: render,
    escapeHtml: escapeHtml,
    highlightCode: highlightCode
  };
})(typeof window !== "undefined" ? window : globalThis);
