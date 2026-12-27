(function () {
  "use strict";

  var A = window.Academy;
  var root = document.getElementById("shared-root");
  var stateEl = document.getElementById("shared-state");
  var dashboardEl = document.getElementById("shared-dashboard");
  if (!A || !root || !stateEl || !dashboardEl) return;

  function escape(value) { return A.escapeHtml(value); }

  function formatTimestamp(value) {
    if (!value) return "Time unavailable";
    var date = new Date(value);
    if (isNaN(date.getTime())) return escape(value);
    return date.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
  }

  function learnerCard(learner) {
    var today = learner.today || {};
    var week = learner.week || {};
    var overall = learner.overall || {};
    return '<article class="shared-learner-card">' +
      '<div class="shared-learner-head"><div><span class="eyebrow">' + (learner.is_current_learner ? "You" : "Connected learner") + '</span>' +
      '<h2>' + escape(learner.display_name || "Learner") + '</h2></div><span class="shared-timezone">' + escape(learner.timezone || "UTC") + '</span></div>' +
      '<div class="shared-stat-grid">' +
      '<div><span>Streak</span><strong>' + escape(learner.streak == null ? 0 : learner.streak) + ' days</strong></div>' +
      '<div><span>Active days</span><strong>' + escape(week.active_days == null ? 0 : week.active_days) + '/7</strong></div>' +
      '<div><span>Completed today</span><strong>' + escape(today.completed == null ? 0 : today.completed) + '</strong></div>' +
      '<div><span>Overall shared</span><strong>' + escape(overall.percent == null ? 0 : overall.percent) + '%</strong></div>' +
      '</div>' +
      '<div class="shared-overall-line"><span>' + escape(overall.completed == null ? 0 : overall.completed) + ' of ' + escape(overall.total == null ? 0 : overall.total) + ' activities/quizzes</span><span>' + escape(overall.estimated_minutes == null ? 0 : overall.estimated_minutes) + ' estimated min</span></div>' +
      '</article>';
  }

  function render(payload) {
    dashboardEl.hidden = false;
    stateEl.hidden = false;

    var stale = payload.stale === true;
    var cachedAt = payload.cached_at;
    var banner = stale
      ? '<div class="notice notice-warning" role="status">Offline or stale snapshot' + (cachedAt ? ' · last successful sync ' + escape(formatTimestamp(cachedAt)) : '') + '</div>'
      : '<div class="shared-sync-line"><span>Last successful sync</span><strong>' + escape(cachedAt ? formatTimestamp(cachedAt) : "Just now") + '</strong><button class="button button-secondary" id="shared-refresh" type="button">Refresh</button></div>';

    if (!payload.connection || payload.empty_reason === "no_active_connection") {
      stateEl.hidden = false;
      stateEl.innerHTML = banner + '<div class="empty-state"><h2>No active shared connection</h2><p>Accept a connection request in Settings to use the shared dashboard.</p></div>';
      dashboardEl.hidden = true;
      return;
    }

    if (payload.empty_reason === "no_shared_programmes" || !(payload.programmes || []).length) {
      stateEl.hidden = false;
      stateEl.innerHTML = banner + '<div class="empty-state"><h2>No shared programmes yet</h2><p>Share a programme with your connected learner in Settings.</p></div>';
      dashboardEl.hidden = true;
      return;
    }

    stateEl.hidden = true;
    var learners = (payload.learners || []).map(learnerCard).join("");
    var programmes = (payload.programmes || []).map(function (item) {
      var percent = item.percent == null ? 0 : item.percent;
      return '<article class="shared-programme-row"><div><h3>' + escape(item.title || "Programme") + '</h3><p>' + escape(item.completed == null ? 0 : item.completed) + ' of ' + escape(item.total == null ? 0 : item.total) + ' activities/quizzes</p></div><div class="shared-programme-progress">' + A.progressBar(percent, { thin: true, label: (item.title || "Programme") + " progress", variant: "sage" }) + '<span>' + escape(percent) + '%</span></div></article>';
    }).join("");
    var timeline = (payload.timeline || []).map(function (item) {
      return '<li class="shared-timeline-item"><div><strong>' + escape(item.activity_title || "Learning activity") + '</strong><p>' + escape(item.programme_title || "Programme") + ' · ' + escape(item.event_type || "update") + '</p></div><time>' + escape(formatTimestamp(item.occurred_at)) + '</time></li>';
    }).join("");

    dashboardEl.innerHTML = banner + '<section class="shared-overview"><h2>Learners</h2><div class="shared-learner-grid">' + learners + '</div></section>' +
      '<section class="shared-section"><h2>This week</h2><p>Active-day consistency compares both learners over Monday–Sunday without ranking or scoring.</p></section>' +
      '<section class="shared-section"><h2>Shared programme progress</h2><div class="shared-programme-list">' + programmes + '</div></section>' +
      '<section class="shared-section"><h2>Recent timeline</h2><ul class="shared-timeline">' + (timeline || '<li class="empty-inline">No shared activity yet.</li>') + '</ul></section>' +
      '<p class="shared-privacy">Read-only shared view. Private programmes and raw private records are not included.</p>';

    var refresh = document.getElementById("shared-refresh");
    if (refresh) refresh.addEventListener("click", load);
  }

  async function load() {
    if (stateEl.hidden === false && dashboardEl.hidden === true) stateEl.innerHTML = "Loading shared activity…";
    try {
      var payload = await A.api.get("/api/shared/dashboard");
      render(payload);
    } catch (error) {
      stateEl.hidden = false;
      dashboardEl.hidden = true;
      if (error.status === 401) {
        stateEl.innerHTML = '<div class="empty-state"><h2>Sign in to view shared activity</h2><p>Use Settings to sign in to the connected learner account.</p></div>';
      } else {
        stateEl.innerHTML = '<div class="notice notice-warning"><strong>Shared activity unavailable</strong><p>' + escape(error.message || "Try again when the cloud connection is available.") + '</p></div>';
      }
    }
  }

  load();
  document.addEventListener("visibilitychange", function () {
    if (!document.hidden) load();
  });
  window.setInterval(function () {
    if (!document.hidden) load();
  }, 60000);
})();
