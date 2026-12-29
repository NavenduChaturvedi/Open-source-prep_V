(function () {
  "use strict";

  var A = window.Academy;
  var root = document.getElementById("week-root");
  if (!A || !root) return;

  var weekNumber = Number(document.body.dataset.week);

  function plural(count, singular, pluralWord) {
    return count === 1 ? singular : (pluralWord || singular + "s");
  }

  function renderDay(day, week) {
    var isReady = week.is_ready && day.week_status === "ready";
    var progress = day.progress || { completed: 0, available: 0, total: 0, percent: 0 };
    var activities = day.activities && day.activities.length
      ? day.activities.map(function (activity) {
          return A.activityRow(activity, { unavailableLabel: "Outline" });
        }).join("")
      : A.emptyStateHtml({
          icon: "list",
          title: "No activities planned",
          message: "This day has no scheduled activities."
        });

    var meta = [];
    if (day.planned_minutes > 0) {
      meta.push('<span class="chip">' + A.escapeHtml(A.formatMinutes(day.planned_minutes) + " planned") + "</span>");
    }
    meta.push('<span class="chip">' + A.formatNumber((day.activities || []).length) + " " + plural((day.activities || []).length, "activity", "activities") + "</span>");
    if (!isReady) {
      meta.push('<span class="chip chip--review">Outline</span>');
    }

    var progressHtml = "";
    if (isReady) {
      progressHtml =
        '<div class="day-progress">' +
        '<div class="day-progress-row"><span>Daily progress</span><span>' +
        A.formatNumber(progress.completed) + " of " + A.formatNumber(progress.available) +
        " complete · " + A.formatNumber(progress.percent || 0) + "%</span></div>" +
        A.progressBar(progress.percent || 0, {
          thin: true,
          label: "Day " + day.day + " progress",
          variant: progress.percent >= 100 ? "sage" : "lavender"
        }) +
        "</div>";
    }

    return (
      '<section class="day-card' + (isReady ? "" : " day-card--outline") + '" aria-labelledby="day-' + day.day + '-title">' +
      '<div class="day-card-head">' +
      '<div class="day-badge"><span>Day</span><strong>' + day.day + "</strong></div>" +
      '<div class="day-card-copy">' +
      '<h3 id="day-' + day.day + '-title">' + A.escapeHtml(day.title) + "</h3>" +
      '<p class="day-goal">' + A.escapeHtml(day.goal || "") + "</p>" +
      '<div class="day-meta">' + meta.join("") + "</div>" +
      "</div>" +
      "</div>" +
      progressHtml +
      '<div class="day-activities"><div class="activity-list">' + activities + "</div></div>" +
      "</section>"
    );
  }

  function renderQuizAside(days) {
    var quizActivity = null;
    var quizDay = null;
    days.forEach(function (day) {
      (day.activities || []).forEach(function (activity) {
        if (!quizActivity && activity.type === "quiz" && activity.quiz && activity.available) {
          quizActivity = activity;
          quizDay = day;
        }
      });
    });
    if (!quizActivity) return "";

    var quiz = quizActivity.quiz;
    return (
      '<section class="aside-card" aria-label="Weekly quiz">' +
      "<h2>Weekly quiz</h2>" +
      '<p style="color:var(--ink-soft);font-weight:650;font-size:13px;margin-top:10px">' + A.escapeHtml(quiz.title) + "</p>" +
      '<p>' + A.formatNumber(quiz.question_count) + " " + plural(quiz.question_count, "question") +
      " · pass mark " + A.formatNumber(quiz.pass_percentage) + "%</p>" +
      '<p style="margin-top:4px">Day ' + quizDay.day + " · " + (quizActivity.completed ? "Completed — retake any time." : "Complete it by submitting an attempt.") + "</p>" +
      '<div style="margin-top:12px"><a class="btn btn-secondary btn-sm" href="/quizzes/' + encodeURIComponent(quiz.id) + '">' +
      A.icon("arrowUpRight", "icon-sm") + " Open quiz</a></div>" +
      "</section>"
    );
  }

  function renderProjectsAside(week, projects, projectsError) {
    var related = [];
    (projects || []).forEach(function (project) {
      var weekMilestones = (project.milestones || []).filter(function (milestone) {
        return milestone.week === week.week;
      });
      if (weekMilestones.length) {
        related.push({ project: project, milestones: weekMilestones });
      }
    });

    if (projectsError) {
      return (
        '<section class="aside-card"><h2>Related projects</h2>' +
        '<div class="notice notice--warning" style="margin-top:10px">Project milestones could not be loaded.</div>' +
        "</section>"
      );
    }

    if (!related.length) return "";

    return (
      '<section class="aside-card" aria-label="Related projects"><h2>Related projects</h2>' +
      related.map(function (item) {
        var project = item.project;
        var progress = project.progress || { completed: 0, total: 0, percent: 0 };
        var milestones = item.milestones.map(function (milestone) {
          if (milestone.available) {
            return (
              '<a class="sidebar-activity" href="/activities/' + encodeURIComponent(milestone.activity_id) + '">' +
              '<span class="activity-status' + (milestone.completed ? " is-done" : "") + '">' + (milestone.completed ? A.icon("check") : "") + "</span>" +
              '<span class="sidebar-activity-title">' + A.escapeHtml(milestone.title) + "</span>" +
              "</a>"
            );
          }
          return (
            '<span class="sidebar-activity" aria-disabled="true">' +
            '<span class="activity-status">' + A.icon("lock") + "</span>" +
            '<span class="sidebar-activity-title">' + A.escapeHtml(milestone.title) + " (outline)</span>" +
            "</span>"
          );
        }).join("");

        return (
          '<div class="related-project">' +
          "<strong>" + A.escapeHtml(project.title) + "</strong>" +
          '<div class="progress-row"><span>' + A.formatNumber(progress.completed) + " of " + A.formatNumber(progress.total) + ' milestones</span><span>' + A.formatNumber(progress.percent || 0) + "%</span></div>" +
          A.progressBar(progress.percent || 0, { thin: true, label: project.title + " progress", variant: "sage" }) +
          '<div class="sidebar-activity-list">' + milestones + "</div>" +
          "</div>"
        );
      }).join("") +
      '<p style="margin-top:12px"><a href="/progress#projects">All project progress →</a></p>' +
      "</section>"
    );
  }

  function renderResourcesAside(week) {
    var markdown = week && typeof week.resources_markdown === "string"
      ? week.resources_markdown.trim()
      : "";
    var markdownRenderer = window.AcademyMarkdown;
    var body;
    if (markdown && markdownRenderer && typeof markdownRenderer.render === "function") {
      body = '<div class="prose resource-library">' + markdownRenderer.render(markdown) + "</div>";
    } else {
      body = "<p>Curated reading links are included inside each daily lesson. Open an activity to read them alongside the session notes.</p>";
    }
    return (
      '<section class="aside-card resources-card" aria-label="Week resources">' +
      "<h2>Resources &amp; links</h2>" +
      body +
      "</section>"
    );
  }

  function renderWeek(week, projects, projectsError) {
    var isReady = Boolean(week.is_ready);
    var progress = week.progress || { completed: 0, available: 0, total: 0, percent: 0 };
    var plannedMinutes = (week.days || []).reduce(function (sum, day) {
      return sum + Number(day.planned_minutes || 0);
    }, 0);
    var dayStart = week.days && week.days.length ? week.days[0].day : "";
    var dayEnd = week.days && week.days.length ? week.days[week.days.length - 1].day : "";
    var activityCount = (week.days || []).reduce(function (sum, day) {
      return sum + Number((day.activities || []).length);
    }, 0);

    document.title = "Week " + week.week + " · " + week.title + " · GSoC Academy";

    var header =
      '<a class="back-link" href="/curriculum">← All weeks</a>' +
      '<section class="card week-hero">' +
      '<div class="week-hero-top">' +
      '<div class="week-hero-copy">' +
      '<div class="chip-row"><span class="eyebrow">Week ' + String(week.week).padStart(2, "0") + "</span>" +
      '<span class="status-pill ' + (isReady ? "status-pill--ready" : "status-pill--outline") + '">' + (isReady ? "Ready" : "Outline") + "</span></div>" +
      "<h1>" + A.escapeHtml(week.title) + "</h1>" +
      '<p class="week-theme">' + A.escapeHtml(week.theme) + "</p>" +
      "</div>" +
      '<div class="week-hero-progress">' +
      (isReady
        ? '<div class="progress-value"><strong>' + A.formatNumber(progress.percent || 0) + "%</strong><span>" +
          A.formatNumber(progress.completed) + " / " + A.formatNumber(progress.available) + " complete</span></div>" +
          A.progressBar(progress.percent || 0, { thin: true, label: "Week " + week.week + " progress", variant: "lavender" }) +
          '<p class="progress-caption">' + A.formatNumber(progress.total) + " " + plural(progress.total, "activity", "activities") + " this week</p>"
        : '<div class="progress-value"><strong>Outline</strong><span>Not available</span></div>' +
          '<p class="progress-caption">Planned for later. Content is not yet authored.</p>') +
      "</div>" +
      "</div>" +
      "</section>";

    var notice = isReady
      ? ""
      : '<div class="notice notice--warning" role="note" style="margin-bottom:20px"><div><strong>Outline week.</strong> The days below are planned placeholders. Lessons, exercises and quizzes for this week are not available yet, and activities cannot be completed.</div></div>';

    var objectives = (week.objectives || []).length
      ? '<ul class="objectives-list">' + week.objectives.map(function (objective) {
          return "<li>" + A.escapeHtml(objective) + "</li>";
        }).join("") + "</ul>"
      : '<p style="color:var(--muted);font-size:13px">No learning objectives are listed for this week yet.</p>';

    var overview =
      '<section class="card week-overview">' +
      "<div><h2>Learning objectives</h2>" + objectives + "</div>" +
      "<div><h2>Week at a glance</h2>" +
      '<div class="week-facts">' +
      '<div class="week-fact"><span>Status</span><strong>' + (isReady ? "Ready to study" : "Outline placeholder") + "</strong></div>" +
      '<div class="week-fact"><span>Schedule</span><strong>' + (dayStart !== "" ? "Days " + dayStart + "–" + dayEnd : "7 days") + "</strong></div>" +
      '<div class="week-fact"><span>Activities</span><strong>' + A.formatNumber(activityCount) + (isReady ? "" : " planned") + "</strong></div>" +
      '<div class="week-fact"><span>Estimated time</span><strong>' + A.escapeHtml(A.formatMinutes(plannedMinutes) || "—") + "</strong></div>" +
      '<div class="week-fact"><span>Completed</span><strong>' + (isReady ? A.formatNumber(progress.completed) + " of " + A.formatNumber(progress.available) : "Not available yet") + "</strong></div>" +
      "</div></div>" +
      "</section>";

    var daysHtml = (week.days || []).map(function (day) {
      return renderDay(day, week);
    }).join("");

    var previousLink = week.week > 1
      ? '<a class="week-nav-link" href="/weeks/' + (week.week - 1) + '"><span>Previous week</span><strong>← Week ' + (week.week - 1) + "</strong></a>"
      : '<span class="week-nav-link is-disabled" aria-hidden="true"></span>';
    var nextLink = week.week < week.total_weeks
      ? '<a class="week-nav-link week-nav-link--next" href="/weeks/' + (week.week + 1) + '"><span>Next week</span><strong>Week ' + (week.week + 1) + " →</strong></a>"
      : "";
    var navFooter = '<nav class="week-nav-footer" aria-label="Week navigation">' + previousLink + nextLink + "</nav>";

    var aside =
      '<aside class="week-aside" aria-label="Week resources">' +
      renderQuizAside(week.days || []) +
      renderProjectsAside(week, projects, projectsError) +
      renderResourcesAside(week) +
      "</aside>";

    root.innerHTML =
      header +
      notice +
      overview +
      '<div class="week-layout">' +
      '<div class="week-days">' + daysHtml + navFooter + "</div>" +
      aside +
      "</div>";
  }

  async function loadWeek() {
    if (!Number.isInteger(weekNumber) || weekNumber < 1) {
      root.innerHTML = A.errorStateHtml({
        title: "Week not found",
        message: "The week number in this address is not valid.",
        retry: false,
        backHref: "/curriculum",
        backLabel: "Back to curriculum"
      });
      return;
    }

    A.setLoading(root, "Loading week " + weekNumber + "…");
    try {
      var results = await Promise.allSettled([
        A.api.get("/api/weeks/" + weekNumber),
        A.api.get("/api/projects")
      ]);
      if (results[0].status !== "fulfilled") throw results[0].reason;

      var week = results[0].value;
      var projects = [];
      var projectsError = null;
      if (results[1].status === "fulfilled") {
        projects = Array.isArray(results[1].value.projects) ? results[1].value.projects : [];
      } else {
        projectsError = results[1].reason;
      }
      renderWeek(week, projects, projectsError);
    } catch (error) {
      var isNotFound = error && error.status === 404;
      root.innerHTML = A.errorStateHtml({
        title: isNotFound ? "Week not found" : "Week could not be loaded",
        message: error && error.message ? error.message : "The requested week could not be loaded.",
        retry: !isNotFound,
        backHref: "/curriculum",
        backLabel: "Back to curriculum"
      });
    }
  }

  root.addEventListener("click", function (event) {
    var retry = event.target.closest ? event.target.closest("[data-retry]") : null;
    if (retry) loadWeek();
  });

  loadWeek();
})();
