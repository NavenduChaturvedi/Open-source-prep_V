(function () {
  "use strict";
  var A = window.Academy;
  var root = document.getElementById("question-bank-root");
  if (!A || !root) return;
  var bankId = root.getAttribute("data-bank-id");
  var initialWeek = root.getAttribute("data-week");
  var state = { bank: null, week: initialWeek ? Number(initialWeek) : null, index: 0, answers: {}, solved: {}, flags: {}, incorrect: {}, started: Date.now() };

  function md(value) {
    if (window.AcademyMarkdown && window.AcademyMarkdown.render) {
      return window.AcademyMarkdown.render(value || "");
    }
    return A.escapeHtml(value || "").replace(/\n/g, "<br>");
  }

  function currentQuestions() {
    var payload = state.bank;
    if (!payload) return [];
    var all = payload.questions || [];
    if (state.week == null) return all;
    return all.filter(function (q) { return Number(q.week) === Number(state.week); });
  }

  function renderWeekCards(payload) {
    var weeks = payload.weeks || [];
    root.innerHTML = '<section class="page-heading"><div><p class="eyebrow">Private question bank</p><h1>' + A.escapeHtml(payload.title) + '</h1><p>' + A.formatNumber(payload.question_count) + ' questions across ' + A.formatNumber(weeks.length) + ' weeks</p></div></section>' +
      '<div class="week-grid">' + weeks.map(function (week) {
        return '<button type="button" class="week-card" data-week="' + A.escapeHtml(week.week) + '"><div class="week-card-head"><span>Week ' + A.escapeHtml(week.week) + '</span><span class="chip">Practice</span></div><h2>Week ' + A.escapeHtml(week.week) + '</h2><p>' + A.formatNumber(week.count) + ' questions</p><span class="week-card-action">Open week →</span></button>';
      }).join("") + '</div>';

    root.querySelectorAll("[data-week]").forEach(function (button) {
      button.addEventListener("click", function () {
        var week = Number(button.getAttribute("data-week"));
        state.week = week;
        state.index = 0;
        history.pushState({ week: week }, "", "/question-banks/" + encodeURIComponent(bankId) + "/week-" + week);
        load("week=" + encodeURIComponent(String(week)));
      });
    });
  }

  function renderOption(question, option, index) {
    var letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    var key = option.id;
    var selected = (state.answers[question.question_id] || []).indexOf(key) !== -1;
    return '<label class="qb-option' + (selected ? ' is-selected' : '') + '" data-option="' + A.escapeHtml(key) + '"><input type="' + (question.type === "msq" ? "checkbox" : "radio") + '" name="answer-' + A.escapeHtml(question.question_id) + '" value="' + A.escapeHtml(key) + '"' + (selected ? ' checked' : '') + '><span class="qb-letter">' + letters.charAt(index) + '</span><span class="qb-option-text">' + md(option.text_md) + '</span></label>';
  }

  function renderPractice() {
    var questions = currentQuestions();
    if (!questions.length) {
      root.innerHTML = A.emptyStateHtml({ icon: "book", title: "No questions in this week", message: "Choose another week." });
      return;
    }
    var question = questions[state.index];
    var optionHtml = question.options ? '<div class="qb-options">' + question.options.map(function (option, index) { return renderOption(question, option, index); }).join("") + '</div>' : '';
    var answered = state.answers[question.question_id];
    var solved = state.solved[question.question_id];

    root.innerHTML = '<div class="qb-practice-head"><button type="button" class="button button-secondary" id="qb-back">← All weeks</button><div><p class="eyebrow">' + A.escapeHtml(state.bank.title) + '</p><h1>Week ' + A.escapeHtml(state.week) + '</h1></div><button type="button" class="button button-secondary" id="qb-bookmark">Bookmark</button></div>' +
      '<div class="qb-layout"><div class="qb-main">' +
      '<p class="qb-counter">Question ' + A.formatNumber(state.index + 1) + ' of ' + A.formatNumber(questions.length) + '</p>' +
      '<article class="qb-card"><div class="qb-card-head"><span class="qb-status">' + A.escapeHtml(question.type) + '</span><span>' + A.escapeHtml(question.difficulty || "") + '</span></div>' +
      '<div class="qb-prompt">' + md(question.prompt) + '</div>' + optionHtml +
      (question.type === "nat" ? '<label class="qb-text-answer">Numeric answer<input id="qb-numeric" class="form-control" type="text" inputmode="decimal"></label>' : '') +
      (question.type === "sql" ? '<label class="qb-text-answer">SQL query<textarea id="qb-sql" class="form-control" rows="5"></textarea></label>' : '') +
      '<div id="qb-feedback" class="qb-feedback" hidden></div>' +
      '<div class="qb-actions"><button type="button" class="button button-primary" id="qb-check">Check</button><button type="button" class="button button-secondary" id="qb-hint">Hint</button><button type="button" class="button button-secondary" id="qb-solution">Show solution</button></div>' +
      '<details class="qb-detail"><summary>Hint</summary><div>' + md(question.hint || "No hint provided.") + '</div></details>' +
      '<details class="qb-detail"><summary>Explanation</summary><div>' + md(question.explanation || "No explanation provided.") + '</div></details>' +
      '</article><div class="qb-pager"><button type="button" class="button button-secondary" id="qb-prev"' + (state.index === 0 ? ' disabled' : '') + '>← Previous</button><button type="button" class="button button-primary" id="qb-next"' + (state.index >= questions.length - 1 ? ' disabled' : '') + '>Next →</button></div></div>' +
      '<aside class="qb-side"><div class="qb-side-card"><div class="qb-stats"><div><strong>' + A.formatNumber(Object.keys(state.solved).length) + '</strong><span>solved</span></div><div><strong>' + A.formatNumber(state.index + 1) + '/' + A.formatNumber(questions.length) + '</strong><span>position</span></div></div><div class="qb-map">' + questions.map(function (item, index) {
        var className = index === state.index ? ' is-current' : state.solved[item.question_id] ? ' is-solved' : state.incorrect && state.incorrect[item.question_id] ? ' is-wrong' : '';
        return '<button type="button" class="qb-map-cell' + className + '" data-index="' + index + '">' + (index + 1) + '</button>';
      }).join("") + '</div></aside></div>';

    document.getElementById("qb-back").addEventListener("click", function () { state.week = null; state.index = 0; history.pushState({}, "", "/question-banks/" + encodeURIComponent(bankId)); load(); });
    document.getElementById("qb-prev").addEventListener("click", function () { if (state.index > 0) { state.index -= 1; renderPractice(); } });
    document.getElementById("qb-next").addEventListener("click", function () { if (state.index < questions.length - 1) { state.index += 1; renderPractice(); } });
    document.getElementById("qb-bookmark").addEventListener("click", function () { state.flags[question.question_id] = !state.flags[question.question_id]; });

    root.querySelectorAll("[data-index]").forEach(function (cell) {
      cell.addEventListener("click", function () { state.index = Number(cell.getAttribute("data-index")); renderPractice(); });
    });

    root.querySelectorAll(".qb-option").forEach(function (label) {
      label.addEventListener("change", function () {
        var inputs = root.querySelectorAll('.qb-option input[name="answer-' + question.question_id + '"]:checked');
        var values = Array.prototype.map.call(inputs, function (input) { return input.value; });
        state.answers[question.question_id] = values;
      });
    });

    document.getElementById("qb-hint").addEventListener("click", function () {
      var details = root.querySelectorAll(".qb-detail")[0];
      if (details) details.open = true;
    });
    document.getElementById("qb-solution").addEventListener("click", function () {
      var details = root.querySelectorAll(".qb-detail")[1];
      if (details) details.open = true;
    });
    document.getElementById("qb-check").addEventListener("click", function () { checkQuestion(question); });
  }

  function payloadSafe() { return state.bank; }

  function checkQuestion(question) {
    var response;
    var numeric = document.getElementById("qb-numeric");
    var sql = document.getElementById("qb-sql");
    if (numeric) response = numeric.value;
    else if (sql) response = sql.value;
    else response = state.answers[question.question_id] || [];

    A.api.post("/api/question-banks/check", {
      bank_id: bankId,
      question_id: question.question_id,
      response: response
    }).then(function (result) {
      if (result.correct) state.solved[question.question_id] = true;
      else state.incorrect = state.incorrect || {};
      if (!result.correct) state.incorrect[question.question_id] = true;
      var feedback = document.getElementById("qb-feedback");
      feedback.hidden = false;
      feedback.className = "qb-feedback " + (result.correct ? "is-correct" : "is-wrong");
      feedback.textContent = result.correct ? "Correct" : "Not quite. Review the hint or explanation.";
      if (result.correct) {
        var card = root.querySelector(".qb-card");
        if (card) card.classList.add("is-solved");
      }
    }).catch(function (error) { A.showToast(error.message || "Could not check answer", "error"); });
  }

  async function load() {
    root.innerHTML = '<div class="loading-state"><span class="spinner"></span><span>Loading questions…</span></div>';
    try {
      var payload = await A.api.get("/api/question-banks/" + encodeURIComponent(bankId));
      render(payload);
    } catch (error) {
      root.innerHTML = '<div class="notice notice-warning"><strong>Question bank unavailable</strong><p>' + A.escapeHtml(error.message || "Try again.") + '</p></div>';
    }
  }

  function render(payload) {
    state.bank = payload;
    if (state.week != null) renderPractice();
    else renderWeekCards(payload);
  }

  load();
})();
