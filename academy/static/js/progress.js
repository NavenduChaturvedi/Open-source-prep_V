(function () {
  "use strict";

  var A = window.Academy;
  var root = document.getElementById("progress-root");
  if (!A || !root) return;

  function plural(count, singular, pluralWord) {
    return count === 1 ? singular : (pluralWord || singular + "s");
  }

  function statCard(options) {
    var darkClass = options.dark ? " stat-card--dark" : "";
    var progress = options.percent != null
      ? '<div class="progress-wrap">' + A.progressBar(options.percent, { thin: true, label: options.label + " progress", variant: options.variant || "sage" }) + "</div>"
      : "";
    return (
      '<article class="stat-card' + darkClass + '">' +
      '<div class="stat-card-top"><span class="stat-label">' + A.escapeHtml(options.label) + '</span><span class="stat-icon">' + A.icon(options.icon) + "</span></div>" +
      '<div class="stat-value">' + options.value + "</div>" +
      '<div class="stat-meta">' + A.escapeHtml(options.meta) + "</div>" +
      progress +
      "</article>"
    );
  }

  function renderWeeks(programme) {
    var rows = (programme.weeks || []).map(function (week) {
      var isReady = week.status === "ready";
      var progress = week.progress || { completed: 0, available: 0, total: 0, percent: 0 };
      var titleHtml = isReady
        ? '<a href="/weeks/' + week.week + '">' + A.escapeHtml(week.title) + "</a>"
        : A.escapeHtml(week.title);
      var barCell = isReady
        ? A.progressBar(progress.percent || 0, { thin: true, label: "Week " + week.week + " progress", variant: progress.percent >= 100 ? "sage" : "lavender" })
        : '<span class="week-progress-empty">Not available yet</span>';
      var countCell = isReady
        ? "<strong>" + A.formatNumber(progress.percent || 0) + "%</strong> · " + A.formatNumber(progress.completed) + " / " + A.formatNumber(progress.available)
        : "Outline";

      return (
        '<div class="week-progress-row' + (isReady ? "" : " week-progress-row--outline") + '" role="listitem">' +
        '<span class="week-progress-index">' + String(week.week).padStart(2, "0") + "</span>" +
        '<div class="week-progress-info"><strong>' + titleHtml + "</strong><span>" + A.escapeHtml(week.theme || "") + "</span></div>" +
        '<div class="week-progress-status"><span class="status-pill ' + (isReady ? "status-pill--ready" : "status-pill--outline") + '">' + (isReady ? "Ready" : "Outline") + "</span></div>" +
        '<div class="week-progress-bar">' + barCell + "</div>" +
        '<div class="week-progress-count">' + countCell + "</div>" +
        "</div>"
      );
    }).join("");

    return (
      '<section class="progress-section" aria-labelledby="week-progress-title">' +
      '<div class="section-heading"><div><h2 id="week-progress-title">Week-by-week progress</h2>' +
      "<p>Completion across the curriculum roadmap. Outline weeks are visible but not yet available.</p></div>" +
      '<a href="/curriculum">Open curriculum</a></div>' +
      '<div class="week-progress-card" role="list" aria-label="Week-by-week progress">' + rows + "</div>" +
      "</section>"
    );
  }

  function renderCompletionRow(activity, day, week) {
    var completed = Boolean(activity.completed);
    var available = activity.available !== false;
    var status =
      '<span class="activity-status' + (completed ? " is-done" : "") + '">' +
      (completed ? A.icon("check") : "") +
      "</span>";
    var meta =
      '<span class="completion-row-meta">' +
      "<span>Day " + day.day + "</span>" +
      "<span>" + A.escapeHtml(A.formatMinutes(activity.minutes) || "") + "</span>" +
      A.typeChip(activity.type) +
      "</span>";
    var inner =
      status +
      '<span class="completion-row-title">' + A.escapeHtml(activity.title) + "</span>" +
      meta;
    if (available) {
      return (
        '<a class="completion-row" href="' + A.activityUrl(activity) + '" title="Week ' + week.week + " · Day " + day.day + '">' +
        inner +
        "</a>"
      );
    }
    return '<span class="completion-row" aria-disabled="true">' + inner + "</span>";
  }

  function renderCompletion(weekDetails, weekErrors) {
    var warning = "";
    if (weekErrors && weekErrors.length) {
      warning =
        '<div class="notice notice--warning" style="margin-bottom:12px">' +
        A.escapeHtml(String(weekErrors.length)) + " ready " + plural(weekErrors.length, "week") + " could not be loaded in detail, so the checklist below may be incomplete. Summary progress above still comes from the programme endpoint." +
        "</div>";
    }

    if (!weekDetails.length) {
      return (
        '<section class="progress-section" aria-labelledby="completion-title">' +
        '<div class="section-heading"><div><h2 id="completion-title">Activity completion</h2><p>Every activity in the ready weeks, grouped by week.</p></div></div>' +
        warning +
        A.emptyStateHtml({ icon: "list", title: "No ready activities loaded", message: "Ready-week activity details could not be loaded right now." }) +
        "</section>"
      );
    }

    var focusWeek = weekDetails.find(function (week) {
      var progress = week.progress || {};
      return Number(progress.completed) < Number(progress.available);
    }) || weekDetails[0];

    var weeksHtml = weekDetails.map(function (week) {
      var progress = week.progress || { completed: 0, available: 0, percent: 0 };
      var rows = [];
      (week.days || []).forEach(function (day) {
        (day.activities || []).forEach(function (activity) {
          rows.push(renderCompletionRow(activity, day, week));
        });
      });

      return (
        '<details class="completion-week"' + (week.week === focusWeek.week ? " open" : "") + ">" +
        "<summary>" +
        '<span class="completion-week-title">Week ' + week.week + " · " + A.escapeHtml(week.title) + "<span>" + A.escapeHtml(week.theme || "") + "</span></span>" +
        '<span class="completion-week-summary-bar">' + A.progressBar(progress.percent || 0, { thin: true, label: "Week " + week.week + " progress", variant: "sage" }) + "</span>" +
        '<span class="completion-week-count">' + A.formatNumber(progress.completed) + " / " + A.formatNumber(progress.available) + "</span>" +
        "</summary>" +
        '<div class="completion-week-list">' + rows.join("") + "</div>" +
        "</details>"
      );
    }).join("");

    return (
      '<section class="progress-section" aria-labelledby="completion-title">' +
      '<div class="section-heading"><div><h2 id="completion-title">Activity completion</h2>' +
      "<p>Every activity in the ready weeks, grouped by week. Expand a week to see its checklist.</p></div></div>" +
      warning +
      '<div class="completion-weeks">' + weeksHtml + "</div>" +
      "</section>"
    );
  }

  function renderQuizAttempts(quizList) {
    var content;
    if (!quizList.length) {
      content = A.emptyStateHtml({
        icon: "target",
        title: "No ready quizzes found",
        message: "Quiz attempts and results will appear here when ready-week quizzes are available."
      });
    } else {
      content =
        '<div class="quiz-progress-list">' +
        quizList.map(function (item) {
          var quiz = item.quiz;
          var attempts = item.attempts || [];
          var attemptError = item.attemptsError;
          var best = attempts.length
            ? attempts.reduce(function (highest, attempt) {
                return Number(attempt.percentage) > Number(highest.percentage) ? attempt : highest;
              }, attempts[0])
            : null;
          var passedAttempts = attempts.filter(function (attempt) { return attempt.passed; }).length;

          var statsHtml =
            '<div class="quiz-progress-stats">' +
            '<span class="chip">' + A.formatNumber(attempts.length) + " " + plural(attempts.length, "attempt") + "</span>" +
            (best
              ? '<span class="chip">Best ' + A.escapeHtml(A.formatNumber(best.percentage)) + "%</span>" +
                '<span class="chip">' + A.escapeHtml(A.formatNumber(passedAttempts)) + " passed</span>"
              : '<span class="chip">No attempts yet</span>') +
            "</div>";

          var body;
          if (attemptError) {
            body =
              '<div class="notice notice--warning" style="margin-top:13px">Attempts for this quiz could not be loaded. ' +
              A.escapeHtml(attemptError.message || "") +
              "</div>";
          } else if (!attempts.length) {
            body =
              '<p class="quiz-progress-empty">No attempts yet. <a href="/quizzes/' + encodeURIComponent(quiz.id) + '">Take this quiz →</a></p>';
          } else {
            var rows = attempts.map(function (attempt, index) {
              var passed = Boolean(attempt.passed);
              var attemptNumber = attempts.length - index;
              return (
                "<tr>" +
                "<td><strong>#" + A.formatNumber(attemptNumber) + "</strong></td>" +
                "<td>" + A.escapeHtml(A.formatDateTime(attempt.submitted_at)) + "</td>" +
                "<td>" + A.formatNumber(attempt.score) + " / " + A.formatNumber(attempt.max_score) +
                " (" + A.escapeHtml(A.formatNumber(attempt.percentage)) + "%)</td>" +
                '<td><span class="status-pill ' + (passed ? "status-pill--passed" : "status-pill--failed") + '">' + (passed ? "Passed" : "Not passed") + "</span></td>" +
                "</tr>"
              );
            }).join("");
            body =
              '<div class="data-table-wrap">' +
              '<table class="data-table">' +
              '<caption class="sr-only">Attempts for ' + A.escapeHtml(quiz.title) + "</caption>" +
              "<thead><tr><th>Attempt</th><th>Submitted</th><th>Score</th><th>Result</th></tr></thead>" +
              "<tbody>" + rows + "</tbody>" +
              "</table>" +
              "</div>";
          }

          return (
            '<article class="quiz-progress-card">' +
            '<div class="quiz-progress-head">' +
            '<div><p class="eyebrow">Week ' + item.week + " · Day " + item.day + "</p>" +
            '<h3><a href="/quizzes/' + encodeURIComponent(quiz.id) + '">' + A.escapeHtml(quiz.title) + "</a></h3>" +
            statsHtml +
            "</div>" +
            '<div class="quiz-progress-actions"><a class="btn btn-secondary btn-sm" href="/quizzes/' + encodeURIComponent(quiz.id) + '">Open quiz</a></div>' +
            "</div>" +
            body +
            "</article>"
          );
        }).join("") +
        "</div>";
    }

    return (
      '<section class="progress-section" aria-labelledby="quiz-progress-title">' +
      '<div class="section-heading"><div><h2 id="quiz-progress-title">Quiz attempts &amp; results</h2>' +
      "<p>Server-scored quiz submissions, kept newest first.</p></div></div>" +
      content +
      "</section>"
    );
  }

  function renderProjects(projects, projectsError) {
    var content;
    if (projectsError) {
      content = '<div class="notice notice--warning">Project milestones could not be loaded. ' + A.escapeHtml(projectsError.message || "") + "</div>";
    } else if (!projects.length) {
      content = A.emptyStateHtml({
        icon: "folder",
        title: "No project milestones configured",
        message: "This curriculum pack does not define projects yet. When projects are added, their milestone progress will appear here."
      });
    } else {
      content =
        '<div class="project-list">' +
        projects.map(function (project) {
          var progress = project.progress || { completed: 0, total: 0, available: 0, percent: 0 };
          var milestones = Array.isArray(project.milestones) ? project.milestones : [];
          var chips = [];
          if (project.difficulty) {
            chips.push('<span class="chip">' + A.escapeHtml(String(project.difficulty)) + "</span>");
          }
          (project.technologies || []).forEach(function (technology) {
            chips.push('<span class="chip chip--project">' + A.escapeHtml(technology) + "</span>");
          });

          var milestoneHtml = milestones.length
            ? milestones.map(function (milestone) {
                var completed = Boolean(milestone.completed);
                var available = Boolean(milestone.available);
                var status =
                  '<span class="activity-status' + (completed ? " is-done" : "") + (available ? "" : " is-locked") + '">' +
                  (completed ? A.icon("check") : (available ? "" : A.icon("lock"))) +
                  "</span>";
                var meta =
                  '<span class="milestone-meta">Week ' + milestone.week + " · Day " + milestone.day +
                  (available ? "" : " · Outline") + "</span>";
                var inner =
                  status +
                  '<span class="milestone-title">' + A.escapeHtml(milestone.title) + "</span>" +
                  meta;
                if (available) {
                  return (
                    '<li><a class="milestone-row" href="/activities/' + encodeURIComponent(milestone.activity_id) + '">' +
                    inner +
                    "</a></li>"
                  );
                }
                return '<li><span class="milestone-row is-unavailable" aria-disabled="true">' + inner + "</span></li>";
              }).join("")
            : '<li><span class="milestone-row is-unavailable">No scheduled milestones for this project.</span></li>';

          return (
            '<article class="project-card">' +
            '<div class="project-head">' +
            "<div>" +
            "<h3>" + A.escapeHtml(project.title) + "</h3>" +
            (project.description ? "<p>" + A.escapeHtml(project.description) + "</p>" : "") +
            (chips.length ? '<div class="chip-row">' + chips.join("") + "</div>" : "") +
            "</div>" +
            '<div class="project-progress">' +
            '<div class="project-progress-row"><span>Milestones</span><strong>' + A.escapeHtml(A.formatNumber(progress.percent || 0)) + "%</strong></div>" +
            A.progressBar(progress.percent || 0, { thin: true, label: project.title + " progress", variant: "sage" }) +
            '<div class="progress-row" style="margin-top:7px;margin-bottom:0"><span>' + A.formatNumber(progress.completed) + " of " + A.formatNumber(progress.total) + " complete</span><span>" + A.formatNumber(progress.available) + " available</span></div>" +
            "</div>" +
            "</div>" +
            '<ul class="milestone-list">' + milestoneHtml + "</ul>" +
            "</article>"
          );
        }).join("") +
        "</div>";
    }

    return (
      '<section class="progress-section" id="projects" aria-labelledby="projects-title">' +
      '<div class="section-heading"><div><h2 id="projects-title">Project milestones</h2>' +
      "<p>Milestone progress across the projects defined in this curriculum pack.</p></div></div>" +
      content +
      "</section>"
    );
  }

  function renderPage(data) {
    var programme = data.programme;
    var weeks = programme.weeks || [];
    var completed = weeks.reduce(function (sum, week) { return sum + Number((week.progress && week.progress.completed) || 0); }, 0);
    var available = weeks.reduce(function (sum, week) { return sum + Number((week.progress && week.progress.available) || 0); }, 0);
    var percent = available > 0 ? Math.round((completed * 100) / available) : 0;

    var totalAttempts = 0;
    var passedQuizzes = 0;
    var attemptsUnavailable = 0;
    data.quizList.forEach(function (item) {
      totalAttempts += (item.attempts || []).length;
      if ((item.attempts || []).some(function (attempt) { return attempt.passed; })) passedQuizzes += 1;
      if (item.attemptsError) attemptsUnavailable += 1;
    });

    var quizMeta = data.quizList.length
      ? A.formatNumber(totalAttempts) + " " + plural(totalAttempts, "attempt") + " across " + A.formatNumber(data.quizList.length) + " " +
        plural(data.quizList.length, "quiz", "quizzes") + " · " + A.formatNumber(passedQuizzes) + " passed" +
        (attemptsUnavailable ? " · " + attemptsUnavailable + " history unavailable" : "")
      : "No ready quizzes found";

    var stats =
      '<section class="stats-grid stats-grid--three" aria-label="Progress summary">' +
      statCard({
        label: "Overall completion",
        icon: "chart",
        dark: true,
        value: A.escapeHtml(A.formatNumber(percent)) + "%",
        meta: A.formatNumber(completed) + " of " + A.formatNumber(available) + " ready activities completed",
        percent: percent,
        variant: "sage"
      }) +
      statCard({
        label: "Activities completed",
        icon: "checkCircle",
        value: A.formatNumber(completed),
        meta: "of " + A.formatNumber(available) + " across " + A.formatNumber(weeks.filter(function (week) { return week.status === "ready"; }).length) + " ready " + plural(weeks.filter(function (week) { return week.status === "ready"; }).length, "week")
      }) +
      statCard({
        label: "Quiz practice",
        icon: "target",
        value: A.formatNumber(totalAttempts),
        meta: quizMeta
      }) +
      "</section>";

    root.innerHTML =
      stats +
      renderWeeks(programme) +
      renderCompletion(data.weekDetails, data.weekErrors) +
      renderQuizAttempts(data.quizList) +
      renderProjects(data.projects, data.projectsError);
  }

  async function loadProgress() {
    A.setLoading(root, "Loading your progress…");
    try {
      var resourceList = await A.api.get("/api/programmes");
      if (!resourceList.programmes || !resourceList.programmes.length) {
        root.innerHTML = A.emptyStateHtml({
          icon: "chart",
          title: "No progress to show",
          message: "No personal curriculum is assigned yet."
        });
        return;
      }
      var topResults = await Promise.allSettled([
        A.api.get("/api/programme"),
        A.api.get("/api/projects")
      ]);
      if (topResults[0].status !== "fulfilled") throw topResults[0].reason;

      var programme = topResults[0].value;
      var projects = [];
      var projectsError = null;
      if (topResults[1].status === "fulfilled") {
        projects = Array.isArray(topResults[1].value.projects) ? topResults[1].value.projects : [];
      } else {
        projectsError = topResults[1].reason;
      }

      var readyWeeks = (programme.weeks || []).filter(function (week) { return week.status === "ready"; });
      var weekResults = await Promise.allSettled(readyWeeks.map(function (week) {
        return A.api.get("/api/weeks/" + week.week);
      }));

      var weekDetails = [];
      var weekErrors = [];
      weekResults.forEach(function (result, index) {
        if (result.status === "fulfilled") weekDetails.push(result.value);
        else weekErrors.push({ week: readyWeeks[index], error: result.reason });
      });
      weekDetails.sort(function (a, b) { return a.week - b.week; });

      var quizList = [];
      var quizIds = Object.create(null);
      weekDetails.forEach(function (week) {
        (week.days || []).forEach(function (day) {
          (day.activities || []).forEach(function (activity) {
            if (activity.type === "quiz" && activity.quiz && !quizIds[activity.quiz.id]) {
              quizIds[activity.quiz.id] = true;
              quizList.push({
                quizId: activity.quiz.id,
                quiz: activity.quiz,
                week: week.week,
                day: day.day,
                activity: activity,
                attempts: [],
                attemptsError: null
              });
            }
          });
        });
      });
      quizList.sort(function (a, b) { return a.week - b.week || a.day - b.day; });

      var attemptResults = await Promise.allSettled(quizList.map(function (item) {
        return A.api.get("/api/quizzes/" + encodeURIComponent(item.quizId) + "/attempts");
      }));
      attemptResults.forEach(function (result, index) {
        if (result.status === "fulfilled") {
          quizList[index].attempts = Array.isArray(result.value.attempts) ? result.value.attempts : [];
        } else {
          quizList[index].attemptsError = result.reason;
        }
      });

      renderPage({
        programme: programme,
        projects: projects,
        projectsError: projectsError,
        weekDetails: weekDetails,
        weekErrors: weekErrors,
        quizList: quizList
      });
    } catch (error) {
      root.innerHTML = A.errorStateHtml({
        title: "Progress could not be loaded",
        message: error && error.message ? error.message : "The progress data could not be loaded.",
        retry: true,
        backHref: "/",
        backLabel: "Back to dashboard"
      });
    }
  }

  root.addEventListener("click", function (event) {
    var retry = event.target.closest ? event.target.closest("[data-retry]") : null;
    if (retry) loadProgress();
  });

  loadProgress().then(function () {
    if (window.location.hash === "#projects") {
      var target = document.getElementById("projects");
      if (target) {
        try {
          target.scrollIntoView({ block: "start" });
        } catch (_error) {
          target.scrollIntoView();
        }
      }
    }
  });
})();
