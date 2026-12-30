(function () {
  "use strict";

  var A = window.Academy;
  var root = document.getElementById("curriculum-root");
  var summary = document.getElementById("curriculum-summary");
  if (!A || !root) return;

  function plural(count, singular, pluralWord) {
    return count === 1 ? singular : (pluralWord || singular + "s");
  }

  function renderSummary(programme, weeks) {
    if (!summary) return;
    var ready = weeks.filter(function (week) { return week.status === "ready"; }).length;
    var outline = weeks.length - ready;
    var available = weeks.reduce(function (sum, week) {
      return sum + Number((week.progress && week.progress.available) || 0);
    }, 0);
    var completed = weeks.reduce(function (sum, week) {
      return sum + Number((week.progress && week.progress.completed) || 0);
    }, 0);
    var percent = available > 0 ? Math.round((completed * 100) / available) : 0;

    summary.innerHTML =
      '<span class="summary-pill"><strong>' + A.formatNumber(weeks.length) + "</strong> weeks total</span>" +
      '<span class="summary-pill"><strong>' + A.formatNumber(ready) + "</strong> ready</span>" +
      '<span class="summary-pill"><strong>' + A.formatNumber(outline) + "</strong> outline</span>" +
      '<span class="summary-pill"><strong>' + A.formatNumber(completed) + " / " + A.formatNumber(available) + "</strong> ready activities completed</span>" +
      '<span class="summary-pill"><strong>' + A.formatNumber(percent) + "%</strong> overall progress</span>";
  }

  function renderWeekCard(week) {
    var isReady = week.status === "ready";
    var progress = week.progress || { completed: 0, available: 0, total: 0, percent: 0 };
    var title = A.escapeHtml(week.title);
    var theme = A.escapeHtml(week.theme || "");
    var weekLabel = "Week " + String(week.week).padStart(2, "0");
    var dayRange = "Days " + week.day_start + "–" + week.day_end;
    var activityText = isReady
      ? A.formatNumber(progress.total) + " " + plural(progress.total, "activity", "activities")
      : A.formatNumber(progress.total) + " planned " + plural(progress.total, "activity", "activities");

    if (!isReady) {
      return (
        '<article class="week-card week-card--outline" aria-label="Week ' + week.week + " outline, not yet available\">" +
        '<div class="week-card-top"><span class="week-number">' + weekLabel + '</span><span class="status-pill status-pill--outline">Outline</span></div>' +
        "<h2>" + title + "</h2>" +
        '<p class="week-theme">' + theme + "</p>" +
        '<div class="week-card-meta"><span>' + dayRange + "</span><span>" + activityText + "</span></div>" +
        '<div class="week-card-outline-note">' + A.icon("lock", "icon-sm") + " Content not yet authored</div>" +
        "</article>"
      );
    }

    return (
      '<a class="week-card week-card--ready" href="/weeks/' + week.week + '" aria-label="Open Week ' + week.week + ": " + title + '">' +
      '<div class="week-card-top"><span class="week-number">' + weekLabel + '</span><span class="status-pill status-pill--ready">Ready</span></div>' +
      "<h2>" + title + "</h2>" +
      '<p class="week-theme">' + theme + "</p>" +
      '<div class="week-card-meta"><span>' + dayRange + "</span><span>" + activityText + "</span></div>" +
      '<div class="progress-wrap">' +
      '<div class="progress-row"><span>Week progress</span><strong>' + A.formatNumber(progress.percent || 0) + "%</strong></div>" +
      A.progressBar(progress.percent || 0, { thin: true, label: "Week " + week.week + " progress", variant: "lavender" }) +
      "</div>" +
      '<div class="week-card-footer"><span>' + A.formatNumber(progress.completed) + " of " + A.formatNumber(progress.available) + ' completed</span><span class="link-arrow">Open week →</span></div>' +
      "</a>"
    );
  }

  async function loadCurriculum() {
    A.setLoading(root, "Loading your curriculum…");
    if (summary) summary.innerHTML = "";
    try {
      var programmes = await A.api.get("/api/programmes");
      if (!programmes.programmes || !programmes.programmes.length) {
        root.innerHTML = A.emptyStateHtml({
          icon: "book",
          title: "No curriculum assigned",
          message: "Ask an administrator to assign a curriculum to this account."
        });
        if (summary) summary.innerHTML = "";
        return;
      }
      if (!programmes.programmes.some(function (item) { return item.id === A.getActiveProgrammeId(); })) {
        root.innerHTML = A.emptyStateHtml({
          icon: "book",
          title: "Choose a curriculum",
          message: "Select your programme above or open it from the dashboard."
        });
        return;
      }
      var programme = await A.api.get("/api/programme?view=summary");
      var weeks = Array.isArray(programme.weeks) ? programme.weeks : [];
      renderSummary(programme, weeks);
      if (!weeks.length) {
        root.innerHTML = A.emptyStateHtml({
          icon: "book",
          title: "No weeks available",
          message: "This curriculum has no published weeks yet."
        });
        return;
      }
      root.innerHTML = '<div class="week-grid">' + weeks.map(renderWeekCard).join("") + "</div>";
    } catch (error) {
      if (summary) summary.innerHTML = "";
      root.innerHTML = A.errorStateHtml({
        title: "Curriculum could not be loaded",
        message: error && error.message ? error.message : "The curriculum API did not respond.",
        retry: true,
        backHref: "/",
        backLabel: "Back to dashboard"
      });
    }
  }

  root.addEventListener("click", function (event) {
    var retry = event.target.closest ? event.target.closest("[data-retry]") : null;
    if (retry) loadCurriculum();
  });

  loadCurriculum();
})();
