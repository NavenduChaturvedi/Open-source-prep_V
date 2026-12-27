(function () {
  "use strict";
  var A = window.Academy;
  var root = document.getElementById("question-banks-root");
  if (!A || !root) return;

  async function load() {
    root.innerHTML = '<div class="loading-state"><span class="spinner"></span><span>Loading question banks…</span></div>';
    try {
      var payload = await A.api.get("/api/question-banks");
      var banks = payload.question_banks || [];
      if (!banks.length) {
        root.innerHTML = '<div class="empty-state"><h2>No question banks</h2><p>No private bank is registered in this workspace.</p></div>';
        return;
      }
      root.innerHTML = '<div class="question-bank-grid">' + banks.map(function (bank) {
        return '<article class="question-bank-card"><p class="eyebrow">Private bank</p><h2>' + A.escapeHtml(bank.title) + '</h2><p>' + A.formatNumber(bank.question_count) + ' questions</p><a class="button button-primary" href="/question-banks/' + encodeURIComponent(bank.id) + '">Browse</a></article>';
      }).join("") + '</div>';
    } catch (error) {
      root.innerHTML = '<div class="notice notice-warning"><strong>Question banks unavailable</strong><p>' + A.escapeHtml(error.message || "Try again.") + '</p></div>';
    }
  }
  load();
})();
