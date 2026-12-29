(function () {
  "use strict";

  var A = window.Academy;
  var root = document.getElementById("quiz-root");
  if (!A || !root) return;

  var state = {
    quiz: null,
    attempts: [],
    attemptsError: null,
    submitting: false,
    locked: false,
    pendingSubmissionId: null
  };

  function plural(count, singular, pluralWord) {
    return count === 1 ? singular : (pluralWord || singular + "s");
  }

  function createSubmissionId() {
    if (window.crypto && typeof window.crypto.randomUUID === "function") {
      return window.crypto.randomUUID();
    }
    return "submission-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 10);
  }

  function questionTypeLabel(type) {
    if (type === "single_choice") return "Single choice";
    if (type === "multi_choice") return "Multiple choice";
    if (type === "true_false") return "True / false";
    if (type === "numeric") return "Numeric answer";
    if (type === "sql") return "SQL · self-review";
    if (type === "short_answer") return "Short answer";
    return String(type || "Question").replace(/_/g, " ");
  }

  function optionLetter(index) {
    return String.fromCharCode(65 + index);
  }

  function getQuizQuestion(questionId) {
    if (!state.quiz || !Array.isArray(state.quiz.questions)) return null;
    for (var i = 0; i < state.quiz.questions.length; i += 1) {
      if (state.quiz.questions[i].id === questionId) return state.quiz.questions[i];
    }
    return null;
  }

  function formatOptionLabel(quizQuestion, optionId) {
    if (!quizQuestion || !Array.isArray(quizQuestion.options)) return String(optionId);
    for (var i = 0; i < quizQuestion.options.length; i += 1) {
      if (quizQuestion.options[i].id === optionId) {
        return optionLetter(i) + ". " + quizQuestion.options[i].text;
      }
    }
    return String(optionId);
  }

  function formatChoiceList(quizQuestion, values) {
    if (!Array.isArray(values)) return "";
    var selected = values.slice();
    if (quizQuestion && Array.isArray(quizQuestion.options)) {
      var ordered = [];
      quizQuestion.options.forEach(function (option) {
        if (selected.indexOf(option.id) !== -1) {
          ordered.push(formatOptionLabel(quizQuestion, option.id));
        }
      });
      if (ordered.length) return ordered.join(" · ");
    }
    return selected.map(function (value) {
      return formatOptionLabel(quizQuestion, value);
    }).join(" · ");
  }

  function formatSubmittedAnswer(result, quizQuestion) {
    if (!result.answered) return '<span class="answer-empty">Not answered</span>';
    if (result.type === "single_choice") {
      return A.escapeHtml(formatOptionLabel(quizQuestion, result.submitted_answer));
    }
    if (result.type === "multi_choice") {
      var choices = formatChoiceList(quizQuestion, result.submitted_answer);
      return choices ? A.escapeHtml(choices) : '<span class="answer-empty">Not answered</span>';
    }
    if (result.type === "true_false") {
      return A.escapeHtml(result.submitted_answer === true ? "True" : "False");
    }
    if (result.type === "short_answer") {
      return A.escapeHtml(String(result.submitted_answer == null ? "" : result.submitted_answer));
    }
    return A.escapeHtml(String(result.submitted_answer == null ? "" : result.submitted_answer));
  }

  function formatCorrectAnswer(result, quizQuestion) {
    if (result.type === "numeric" || result.type === "sql") {
      return A.escapeHtml(String(result.correct_answer));
    }
    if (result.type === "single_choice") {
      return A.escapeHtml(formatOptionLabel(quizQuestion, result.correct_answer));
    }
    if (result.type === "multi_choice") {
      var choices = formatChoiceList(quizQuestion, result.correct_answer);
      return choices ? A.escapeHtml(choices) : "—";
    }
    if (result.type === "true_false") {
      return A.escapeHtml(result.correct_answer === true ? "True" : "False");
    }
    if (result.type === "short_answer") {
      var accepted = Array.isArray(result.accepted_answers) ? result.accepted_answers : [];
      if (!accepted.length) return "—";
      return accepted.map(function (item) { return A.escapeHtml(String(item)); }).join(" · ");
    }
    return "—";
  }

  function renderQuestionReviews(questions) {
    if (!Array.isArray(questions) || !questions.length) {
      return '<p style="margin-top:12px;color:var(--muted);font-size:12.5px">No question details were stored for this attempt.</p>';
    }
    return questions.map(function (result, index) {
      var quizQuestion = getQuizQuestion(result.id);
      var badge = result.manual ? '<span class="review-badge">Self-review</span>' : result.correct
        ? '<span class="review-badge review-badge--correct">' + A.icon("check") + " Correct</span>"
        : '<span class="review-badge review-badge--incorrect">' + A.icon("alert") + " " + (result.answered ? "Incorrect" : "Not answered") + "</span>";
      var yourAnswer = formatSubmittedAnswer(result, quizQuestion);
      var correctLabel = result.type === "short_answer" ? "Accepted answers" : "Correct answer";
      var pointsText =
        A.formatNumber(result.points_awarded) +
        " / " +
        A.formatNumber(result.points_possible) +
        " " +
        plural(Number(result.points_possible), "point");

      return (
        '<article class="review-item">' +
        '<div class="review-head">' +
        badge +
        '<span class="review-meta">Question ' + (index + 1) + " · " + A.escapeHtml(questionTypeLabel(result.type)) + "</span>" +
        '<span class="review-meta review-points">' + A.escapeHtml(pointsText) + "</span>" +
        "</div>" +
        "<h3>" + A.escapeHtml(result.prompt) + "</h3>" +
        '<dl class="review-answers">' +
        '<div><dt>Your answer</dt><dd class="' +
        (result.answered ? (result.correct ? "answer-correct" : "answer-wrong") : "answer-empty") +
        '">' +
        yourAnswer +
        "</dd></div>" +
        '<div><dt>' + correctLabel + '</dt><dd class="answer-correct">' + formatCorrectAnswer(result, quizQuestion) + "</dd></div>" +
        "</dl>" +
        '<p class="question-explanation"><strong>Explanation:</strong> ' + A.escapeHtml(result.explanation || "No explanation was provided.") + "</p>" +
        "</article>"
      );
    }).join("");
  }

  function renderQuestion(question, index) {
    var name = "q_" + index;
    var promptId = "question-prompt-" + index;
    var points = Number(question.points) || 0;
    var head =
      '<div class="question-head">' +
      '<span class="question-number">Question ' + (index + 1) + "</span>" +
      '<span class="chip">' + A.escapeHtml(questionTypeLabel(question.type)) + "</span>" +
      '<span class="question-points">' + A.formatNumber(points) + " " + plural(points, "point") + "</span>" +
      "</div>";
    var prompt = '<div class="question-prompt markdown-body" id="' + promptId + '">' +
      window.AcademyMarkdown.render(question.prompt) + "</div>";
    var body = "";

    if (question.type === "single_choice") {
      var singleOptions = (question.options || []).map(function (option, optionIndex) {
        var inputId = "q-" + index + "-option-" + optionIndex;
        return (
          '<label class="option-item" for="' + inputId + '">' +
          '<input type="radio" id="' + inputId + '" name="' + name + '" value="' + A.escapeHtml(option.id) + '">' +
          '<span class="option-letter" aria-hidden="true">' + optionLetter(optionIndex) + "</span>" +
          '<span class="option-text">' + A.escapeHtml(option.text) + "</span>" +
          "</label>"
        );
      }).join("");
      body = '<div class="option-list">' + singleOptions + "</div>";
    } else if (question.type === "multi_choice") {
      var multiOptions = (question.options || []).map(function (option, optionIndex) {
        var inputId = "q-" + index + "-option-" + optionIndex;
        return (
          '<label class="option-item" for="' + inputId + '">' +
          '<input type="checkbox" id="' + inputId + '" name="' + name + '" value="' + A.escapeHtml(option.id) + '">' +
          '<span class="option-letter" aria-hidden="true">' + optionLetter(optionIndex) + "</span>" +
          '<span class="option-text">' + A.escapeHtml(option.text) + "</span>" +
          "</label>"
        );
      }).join("");
      body =
        '<p class="question-hint">Select all correct options. Partial selections do not earn points.</p>' +
        '<div class="option-list">' + multiOptions + "</div>";
    } else if (question.type === "true_false") {
      body =
        '<div class="option-list">' +
        '<label class="option-item" for="q-' + index + '-true">' +
        '<input type="radio" id="q-' + index + '-true" name="' + name + '" value="true">' +
        '<span class="option-text">True</span>' +
        "</label>" +
        '<label class="option-item" for="q-' + index + '-false">' +
        '<input type="radio" id="q-' + index + '-false" name="' + name + '" value="false">' +
        '<span class="option-text">False</span>' +
        "</label>" +
        "</div>";
    } else if (question.type === "sql") {
      body = '<textarea class="short-answer-input" rows="5" name="' + name +
        '" aria-label="SQL answer" placeholder="Compare with the reference query after submitting. No SQL is executed."></textarea>';
    } else if (question.type === "short_answer" || question.type === "numeric") {
      body =
        '<label class="sr-only" for="q-' + index + '-short">Your answer</label>' +
        '<input class="short-answer-input" id="q-' + index + '-short" name="' + name +
        '" type="text" autocomplete="off" spellcheck="true" placeholder="Type your answer">';
    } else {
      body = '<div class="notice notice--warning">This question type is not supported by the reader.</div>';
    }

    return (
      '<div class="question-card" role="group" aria-labelledby="' + promptId + '" data-question-index="' + index + '">' +
      head +
      prompt +
      body +
      "</div>"
    );
  }

  function renderAttemptSummary() {
    var container = document.getElementById("attempt-summary");
    if (!container) return;

    if (!state.attempts.length) {
      if (state.attemptsError) {
        container.innerHTML =
          '<div class="notice notice--warning" style="margin-top:10px">Attempt statistics are unavailable right now. ' +
          A.escapeHtml(state.attemptsError.message || "") +
          "</div>";
        return;
      }
      container.innerHTML =
        '<div class="quiz-stats">' +
        '<div class="quiz-stat"><span>Attempts</span><strong>0</strong></div>' +
        '<div class="quiz-stat"><span>Best score</span><strong>—</strong></div>' +
        '<div class="quiz-stat"><span>Latest score</span><strong>—</strong></div>' +
        '<div class="quiz-stat"><span>Pass mark</span><strong>' + A.formatNumber(state.quiz.pass_percentage) + "%</strong></div>" +
        "</div>" +
        '<p style="margin-top:10px">No attempts yet. Submit the quiz to record your first result.</p>';
      return;
    }

    var latest = state.attempts[0];
    var best = state.attempts.reduce(function (highest, attempt) {
      return Number(attempt.percentage) > Number(highest.percentage) ? attempt : highest;
    }, state.attempts[0]);

    container.innerHTML =
      '<div class="quiz-stats">' +
      '<div class="quiz-stat"><span>Attempts</span><strong>' + A.formatNumber(state.attempts.length) + "</strong></div>" +
      '<div class="quiz-stat"><span>Best score</span><strong>' + A.escapeHtml(A.formatNumber(best.percentage)) + "%</strong></div>" +
      '<div class="quiz-stat"><span>Latest score</span><strong>' + A.escapeHtml(A.formatNumber(latest.percentage)) + "%</strong></div>" +
      '<div class="quiz-stat"><span>Pass mark</span><strong>' + A.formatNumber(state.quiz.pass_percentage) + "%</strong></div>" +
      "</div>" +
      (best.passed
        ? '<p style="margin-top:10px">Best result: passed on attempt ' + (state.attempts.length - state.attempts.indexOf(best)) + ".</p>"
        : '<p style="margin-top:10px">Best result so far is below the pass mark. Review the explanations and try again.</p>');
  }

  function updateHeaderStatus() {
    var pill = document.getElementById("quiz-status-pill");
    var countChip = document.getElementById("quiz-attempt-count-chip");
    var count = state.attempts.length;
    if (pill) {
      pill.className = "status-pill " + (count ? "status-pill--completed" : "status-pill--neutral");
      pill.textContent = count ? "Attempted" : "Not yet attempted";
    }
    if (countChip) {
      countChip.textContent = A.formatNumber(count) + " " + plural(count, "attempt");
    }
  }

  function renderAttemptHistory() {
    var container = document.getElementById("attempt-history-body");
    if (!container) return;

    var warning = "";
    if (state.attemptsError) {
      warning =
        '<div class="notice notice--warning" style="margin-bottom:12px"><div>Attempt history could not be refreshed: ' +
        A.escapeHtml(state.attemptsError.message || "request failed") +
        ' <button type="button" class="btn btn-secondary btn-sm" data-action="refresh-attempts" style="margin-left:8px">Refresh</button></div></div>';
    }

    if (!state.attempts.length) {
      container.innerHTML =
        warning ||
        A.emptyStateHtml({
          icon: "list",
          title: "No attempts yet",
          message: "Your quiz results and answer reviews will appear here after your first submission."
        });
      return;
    }

    var cards = state.attempts.map(function (attempt, index) {
      var passed = Boolean(attempt.passed);
      var attemptNumber = state.attempts.length - index;
      return (
        '<article class="attempt-card">' +
        '<div class="attempt-summary">' +
        '<div class="attempt-identity"><strong>Attempt ' + attemptNumber + (index === 0 ? " · Latest" : "") + "</strong>" +
        "<span>" + A.escapeHtml(A.formatDateTime(attempt.submitted_at)) + "</span></div>" +
        '<div class="attempt-result">' +
        '<span class="attempt-score">' + A.escapeHtml(A.formatNumber(attempt.percentage)) + "%<span>" +
        A.formatNumber(attempt.score) + " / " + A.formatNumber(attempt.max_score) + " pts</span></span>" +
        '<span class="status-pill ' + (passed ? "status-pill--passed" : "status-pill--failed") + '">' + (passed ? "Passed" : "Not passed") + "</span>" +
        "</div>" +
        "</div>" +
        '<details class="attempt-details">' +
        "<summary>Review answers from this attempt</summary>" +
        '<div class="review-list">' + renderQuestionReviews(attempt.questions || []) + "</div>" +
        "</details>" +
        "</article>"
      );
    }).join("");

    container.innerHTML = warning + '<div class="attempt-list">' + cards + "</div>";
  }

  function updateSubmitButton() {
    var button = document.getElementById("quiz-submit-button");
    if (!button) return;
    button.disabled = state.submitting || state.locked;
    if (state.submitting) {
      button.innerHTML = '<span class="spinner" aria-hidden="true"></span><span>Submitting…</span>';
    } else if (state.locked) {
      button.innerHTML = A.icon("checkCircle") + "<span>Attempt submitted</span>";
    } else {
      button.innerHTML = A.icon("checkCircle") + "<span>Submit quiz</span>";
    }
  }

  function setControlsDisabled(disabled) {
    var form = document.getElementById("quiz-form");
    if (!form) return;
    var controls = form.querySelectorAll("input, textarea, button");
    for (var i = 0; i < controls.length; i += 1) {
      controls[i].disabled = disabled;
    }
  }

  function collectAnswers() {
    var form = document.getElementById("quiz-form");
    var answers = {};
    if (!form || !state.quiz) return answers;
    (state.quiz.questions || []).forEach(function (question, index) {
      var name = "q_" + index;
      if (question.type === "single_choice") {
        var single = form.querySelector('input[name="' + name + '"]:checked');
        if (single) answers[question.id] = single.value;
      } else if (question.type === "multi_choice") {
        var selected = Array.prototype.slice.call(
          form.querySelectorAll('input[name="' + name + '"]:checked')
        ).map(function (input) { return input.value; });
        if (selected.length) answers[question.id] = selected;
      } else if (question.type === "true_false") {
        var truth = form.querySelector('input[name="' + name + '"]:checked');
        if (truth) answers[question.id] = truth.value === "true";
      } else if (["short_answer", "numeric", "sql"].includes(question.type)) {
        var text = form.querySelector('[name="' + name + '"]');
        if (text && text.value.trim() !== "") answers[question.id] = text.value;
      }
    });
    return answers;
  }

  function updateAnsweredCount() {
    var counter = document.getElementById("answered-count");
    if (!counter || !state.quiz) return;
    var total = (state.quiz.questions || []).length;
    var count = Object.keys(collectAnswers()).length;
    counter.textContent = A.formatNumber(count) + " of " + A.formatNumber(total);
  }

  function showFormError(message) {
    var errorEl = document.getElementById("quiz-form-error");
    if (!errorEl) return;
    errorEl.hidden = false;
    errorEl.textContent = message;
  }

  function hideFormError() {
    var errorEl = document.getElementById("quiz-form-error");
    if (!errorEl) return;
    errorEl.hidden = true;
    errorEl.textContent = "";
  }

  function renderResult(attempt, attemptNumber) {
    var container = document.getElementById("quiz-result");
    if (!container) return;
    var passed = Boolean(attempt.passed);
    var heading = passed ? "You passed this quiz" : "Not passed yet";
    var subtext = passed
      ? "Your attempt was saved. Review the explanations below, or try again to improve your score."
      : "Your attempt was saved. Review the explanations and try again when ready.";
    var shownNumber = attemptNumber || state.attempts.length || 1;

    container.hidden = false;
    container.innerHTML =
      '<section class="result-card' + (passed ? "" : " result-card--fail") + '" tabindex="-1" aria-labelledby="quiz-result-title">' +
      '<div class="result-header">' +
      "<div>" +
      '<p class="eyebrow">Attempt ' + shownNumber + " · " + A.escapeHtml(A.formatDateTime(attempt.submitted_at)) + "</p>" +
      '<h2 id="quiz-result-title">' + heading + "</h2>" +
      "<p>" + subtext + "</p>" +
      "</div>" +
      '<div class="result-score">' +
      '<div class="score-big">' + A.escapeHtml(A.formatNumber(attempt.percentage)) + "%</div>" +
      '<div class="score-points">' + A.formatNumber(attempt.score) + " / " + A.formatNumber(attempt.max_score) + " points</div>" +
      '<span class="status-pill ' + (passed ? "status-pill--passed" : "status-pill--failed") + '">' + (passed ? "Passed" : "Not passed") + "</span>" +
      "</div>" +
      "</div>" +
      '<div class="result-progress">' +
      '<div class="result-progress-row"><span>Score against pass mark</span><span>Pass mark: ' + A.formatNumber(attempt.pass_percentage) + "%</span></div>" +
      A.progressBar(attempt.percentage, { thin: true, label: "Quiz score", variant: passed ? "sage" : "peach" }) +
      "</div>" +
      '<div class="result-actions">' +
      '<button type="button" class="btn btn-primary" data-action="try-again">' + A.icon("refresh") + " Try another attempt</button>" +
      '<a class="btn btn-secondary" href="/weeks/' + state.quiz.week + '">Back to Week ' + state.quiz.week + "</a>" +
      "</div>" +
      '<div class="review-list">' + renderQuestionReviews(attempt.questions || []) + "</div>" +
      "</section>";

    var card = container.firstElementChild;
    if (card) {
      try {
        card.scrollIntoView({ block: "start" });
        card.focus({ preventScroll: true });
      } catch (_error) {
        card.focus();
      }
    }
  }

  function startNewAttempt() {
    if (state.submitting) return;
    var form = document.getElementById("quiz-form");
    if (!form) return;
    state.locked = false;
    state.pendingSubmissionId = null;
    form.reset();
    form.removeAttribute("aria-busy");
    hideFormError();
    var resultEl = document.getElementById("quiz-result");
    if (resultEl) {
      resultEl.hidden = true;
      resultEl.innerHTML = "";
    }
    setControlsDisabled(false);
    updateSubmitButton();
    updateAnsweredCount();
    try {
      form.scrollIntoView({ block: "start" });
    } catch (_error) {
      /* Older browsers: focus still moves the form into view. */
    }
    var firstInput = form.querySelector("input, button");
    if (firstInput) firstInput.focus({ preventScroll: true });
  }

  async function refreshAttempts(showErrorToast) {
    if (!state.quiz) return;
    try {
      var data = await A.api.get("/api/quizzes/" + encodeURIComponent(state.quiz.id) + "/attempts");
      state.attempts = Array.isArray(data.attempts) ? data.attempts : [];
      state.attemptsError = null;
      updateHeaderStatus();
      renderAttemptSummary();
      renderAttemptHistory();
    } catch (error) {
      state.attemptsError = error;
      renderAttemptSummary();
      renderAttemptHistory();
      if (showErrorToast) {
        A.showToast(error && error.message ? error.message : "Attempt history could not be refreshed.", "error");
      }
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (state.submitting || state.locked || !state.quiz) return;

    var form = document.getElementById("quiz-form");
    if (!form) return;
    hideFormError();

    var answers = collectAnswers();
    if (!state.pendingSubmissionId) state.pendingSubmissionId = createSubmissionId();
    var submissionId = state.pendingSubmissionId;

    state.submitting = true;
    setControlsDisabled(true);
    form.setAttribute("aria-busy", "true");
    updateSubmitButton();

    try {
      var attempt = await A.api.post(
        "/api/quizzes/" + encodeURIComponent(state.quiz.id) + "/attempts",
        { answers: answers, submission_id: submissionId },
        { headers: { "Idempotency-Key": submissionId } }
      );

      state.pendingSubmissionId = null;
      state.submitting = false;
      state.locked = true;
      state.attempts = [attempt].concat(state.attempts.filter(function (item) {
        return item.id !== attempt.id;
      }));
      state.attempts.sort(function (a, b) {
        var timeDifference = new Date(b.submitted_at).getTime() - new Date(a.submitted_at).getTime();
        return timeDifference !== 0 ? timeDifference : b.id - a.id;
      });
      state.attemptsError = null;

      form.removeAttribute("aria-busy");
      updateHeaderStatus();
      updateSubmitButton();
      var savedIndex = state.attempts.findIndex(function (item) {
        return item.id === attempt.id;
      });
      renderResult(attempt, savedIndex >= 0 ? state.attempts.length - savedIndex : state.attempts.length);
      renderAttemptSummary();
      renderAttemptHistory();
      A.showToast(
        attempt.passed ? "Quiz passed — attempt saved." : "Attempt saved. Review your answers or try again.",
        attempt.passed ? "success" : "info"
      );

      await refreshAttempts(false);
    } catch (error) {
      state.submitting = false;
      if (error && (error.status === 400 || error.status === 404 || error.status === 409)) {
        state.pendingSubmissionId = null;
      }
      form.removeAttribute("aria-busy");
      setControlsDisabled(false);
      updateSubmitButton();
      var message = error && error.message ? error.message : "The quiz could not be submitted. Please try again.";
      showFormError(message);
      A.showToast(message, "error");
    }
  }

  function renderQuizPage() {
    var quiz = state.quiz;
    var questions = Array.isArray(quiz.questions) ? quiz.questions : [];
    document.title = quiz.title + " · Quiz · GSoC Academy";

    var header =
      '<a class="back-link" href="/weeks/' + quiz.week + '">← Week ' + quiz.week + " · Day " + quiz.day + "</a>" +
      '<section class="card quiz-header">' +
      '<div class="quiz-header-top">' +
      "<div>" +
      '<div class="chip-row">' +
      '<span class="eyebrow">Week ' + quiz.week + " · Day " + quiz.day + "</span>" +
      '<span class="status-pill ' + (state.attempts.length ? "status-pill--completed" : "status-pill--neutral") + '" id="quiz-status-pill">' +
      (state.attempts.length ? "Attempted" : "Not yet attempted") + "</span>" +
      "</div>" +
      "<h1>" + A.escapeHtml(quiz.title) + "</h1>" +
      (quiz.endterm ? '<p>Generated practice · 70% study target. SQL is reviewed manually and excluded from the score.</p>' : "") +
      (quiz.minutes ? '<button class="btn btn-secondary" type="button" id="quiz-timer">Start ' + quiz.minutes + ' min timer</button>' : "") +
      '<p class="quiz-intro">Answer as many questions as you can, then submit. Scoring runs on the server, and correct answers and explanations are revealed only after an attempt is saved.</p>' +
      '<div class="quiz-meta">' +
      '<span class="chip">' + A.formatNumber(questions.length) + " " + plural(questions.length, "question") + "</span>" +
      '<span class="chip">' + A.formatNumber(quiz.max_score) + " points</span>" +
      '<span class="chip">Pass mark ' + A.formatNumber(quiz.pass_percentage) + "%</span>" +
      '<span class="chip" id="quiz-attempt-count-chip">' + A.formatNumber(state.attempts.length) + " " + plural(state.attempts.length, "attempt") + "</span>" +
      "</div>" +
      "</div>" +
      "</div>" +
      "</section>";

    var form =
      '<div class="quiz-main">' +
      '<div id="quiz-result" hidden></div>' +
      '<div id="quiz-form-error" class="notice notice--error quiz-inline-error" role="alert" hidden></div>' +
      '<form id="quiz-form" class="quiz-form" novalidate aria-describedby="quiz-form-note">' +
      questions.map(renderQuestion).join("") +
      '<div class="quiz-submit-bar">' +
      '<p id="quiz-form-note"><strong id="answered-count">0 of ' + A.formatNumber(questions.length) + "</strong> questions answered. Unanswered questions score zero.</p>" +
      '<div class="quiz-submit-actions">' +
      '<button type="button" class="btn btn-ghost" id="quiz-reset-button">Clear answers</button>' +
      '<button type="submit" class="btn btn-primary" id="quiz-submit-button">' + A.icon("checkCircle") + " Submit quiz</button>" +
      "</div>" +
      "</div>" +
      "</form>" +
      "</div>";

    var aside =
      '<aside class="quiz-aside" aria-label="Quiz information">' +
      '<section class="aside-card"><h2>Attempt summary</h2><div id="attempt-summary"></div></section>' +
      '<section class="aside-card"><h2>How scoring works</h2>' +
      '<ul class="rule-list">' +
      "<li>Scoring happens on the server after you submit.</li>" +
      "<li>Correct answers and explanations stay hidden until an attempt is saved.</li>" +
      "<li>Multiple-choice questions need every correct option selected; partial selections earn no points.</li>" +
      "<li>Short answers are checked with case, whitespace and Unicode normalization.</li>" +
      "<li>Submitting completes the quiz activity automatically. Each retake is saved separately.</li>" +
      "</ul></section>" +
      '<section class="aside-card"><h2>Week context</h2>' +
      '<p>This quiz belongs to Week ' + quiz.week + ", Day " + quiz.day + ". You can retake it as often as you like.</p>" +
      '<p><a href="/weeks/' + quiz.week + '">Back to Week ' + quiz.week + " →</a></p></section>" +
      "</aside>";

    var history =
      '<section class="attempt-history" aria-labelledby="attempt-history-title">' +
      '<div class="section-heading"><div><h2 id="attempt-history-title">Attempt history</h2>' +
      "<p>Every submission is stored with its score and answer review.</p></div></div>" +
      '<div id="attempt-history-body"></div>' +
      "</section>";

    root.innerHTML =
      header +
      '<div class="quiz-layout">' + form + aside + "</div>" +
      history;

    renderAttemptSummary();
    renderAttemptHistory();
    updateHeaderStatus();
    updateSubmitButton();

    var timer = document.getElementById("quiz-timer");
    if (timer) timer.addEventListener("click", function () {
      timer.disabled = true;
      var end = Date.now() + quiz.minutes * 60000;
      var handle = setInterval(function () {
        var n = Math.max(0, Math.ceil((end - Date.now()) / 1000));
        timer.textContent = n ? Math.floor(n / 60) + ":" + String(n % 60).padStart(2, "0") : "Time up · submit for review";
        if (!n || state.locked || !timer.isConnected) clearInterval(handle);
      }, 500);
    });
    var formEl = document.getElementById("quiz-form");
    if (formEl) {
      formEl.addEventListener("submit", handleSubmit);
      formEl.addEventListener("input", function () {
        if (state.locked || state.submitting) return;
        state.pendingSubmissionId = null;
        updateAnsweredCount();
      });
      formEl.addEventListener("change", function () {
        if (state.locked || state.submitting) return;
        state.pendingSubmissionId = null;
        updateAnsweredCount();
      });
    }
    var resetButton = document.getElementById("quiz-reset-button");
    if (resetButton) {
      resetButton.addEventListener("click", function () {
        if (state.locked || state.submitting || !formEl) return;
        formEl.reset();
        state.pendingSubmissionId = null;
        hideFormError();
        updateAnsweredCount();
      });
    }
    updateAnsweredCount();
  }

  async function loadQuiz() {
    var quizId = document.body.dataset.quizId || "";
    if (!quizId) {
      root.innerHTML = A.errorStateHtml({
        title: "Quiz not found",
        message: "No quiz was specified in the address.",
        retry: false,
        backHref: "/curriculum",
        backLabel: "Back to curriculum"
      });
      return;
    }

    A.setLoading(root, "Loading quiz…");
    try {
      var basePath = "/api/quizzes/" + encodeURIComponent(quizId);
      var results = await Promise.allSettled([
        A.api.get(basePath),
        A.api.get(basePath + "/attempts")
      ]);
      if (results[0].status !== "fulfilled") throw results[0].reason;

      state = {
        quiz: results[0].value,
        attempts: results[1].status === "fulfilled" && Array.isArray(results[1].value.attempts)
          ? results[1].value.attempts
          : [],
        attemptsError: results[1].status === "rejected" ? results[1].reason : null,
        submitting: false,
        locked: false,
        pendingSubmissionId: null
      };
      renderQuizPage();
    } catch (error) {
      var isNotFound = error && error.status === 404;
      root.innerHTML = A.errorStateHtml({
        title: isNotFound ? "Quiz not found" : "Quiz could not be loaded",
        message: error && error.message ? error.message : "The quiz could not be loaded.",
        retry: !isNotFound,
        backHref: "/curriculum",
        backLabel: "Back to curriculum"
      });
    }
  }

  root.addEventListener("click", function (event) {
    if (!event.target.closest) return;
    var retry = event.target.closest("[data-retry]");
    if (retry) {
      loadQuiz();
      return;
    }
    var actionEl = event.target.closest("[data-action]");
    if (!actionEl) return;
    var action = actionEl.getAttribute("data-action");
    if (action === "try-again") {
      startNewAttempt();
    } else if (action === "refresh-attempts") {
      refreshAttempts(true);
    }
  });

  loadQuiz();
})();
