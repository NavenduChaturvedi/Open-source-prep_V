(function () {
  "use strict";

  var A = window.Academy;
  var root = document.getElementById("activity-root");
  if (!A || !root) return;

  var activityId = document.body.dataset.activityId || "";
  var state = {
    activity: null,
    week: null,
    day: null,
    project: null,
    projectError: null,
    busy: false
  };

  function normalizeHeading(value) {
    return String(value || "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, " ")
      .trim();
  }

  function removeDuplicateHeading(container, activity, day) {
    var first = container.firstElementChild;
    if (!first || first.tagName !== "H1") return;
    var heading = normalizeHeading(first.textContent);
    if (!heading) return;
    var title = normalizeHeading(activity.title);
    var dayTitle = normalizeHeading(day ? day.title : "");
    var expectedDay = normalizeHeading("Day " + activity.day + " " + (day ? day.title : ""));
    if (
      (title && heading === title) ||
      (dayTitle && heading.indexOf(dayTitle) !== -1) ||
      (expectedDay && heading === expectedDay)
    ) {
      first.remove();
    }
  }

  function foldAnswers(container) {
    container.querySelectorAll("h3").forEach(function (heading) {
      if (!["If you get stuck", "Check your work", "Answer"].includes(heading.textContent.trim())) return;
      var panel = document.createElement("details");
      var label = document.createElement("summary");
      label.textContent = heading.textContent;
      panel.appendChild(label);
      heading.replaceWith(panel);
      while (panel.nextElementSibling && !panel.nextElementSibling.matches("h1,h2,h3")) {
        panel.appendChild(panel.nextElementSibling);
      }
    });
  }

  function findActivityContext(week, activity) {
    if (!week) return { day: null, currentIndex: -1 };
    var day = null;
    var flat = [];
    (week.days || []).forEach(function (weekDay) {
      if (weekDay.day === activity.day) day = weekDay;
      (weekDay.activities || []).forEach(function (item) {
        flat.push(item);
      });
    });
    var currentIndex = flat.findIndex(function (item) { return item.id === activity.id; });
    return { day: day, currentIndex: currentIndex };
  }

  function getFlatActivities(week) {
    var flat = [];
    (week.days || []).forEach(function (weekDay) {
      (weekDay.activities || []).forEach(function (item) {
        flat.push(item);
      });
    });
    return flat;
  }

  function renderDaySidebar(day, activity) {
    if (!day) return "";
    var activities = (day.activities || []).map(function (item) {
      if (item.id === activity.id) {
        return (
          '<span class="sidebar-activity is-current" aria-current="true">' +
          '<span class="sidebar-current-dot" aria-hidden="true"></span>' +
          '<span class="sidebar-activity-title">' + A.escapeHtml(item.title) + "</span>" +
          "</span>"
        );
      }
      if (!item.available) {
        return (
          '<span class="sidebar-activity" aria-disabled="true">' +
          '<span class="activity-status">' + A.icon("lock") + "</span>" +
          '<span class="sidebar-activity-title">' + A.escapeHtml(item.title) + "</span>" +
          "</span>"
        );
      }
      return (
        '<a class="sidebar-activity" href="' + A.activityUrl(item) + '">' +
        '<span class="activity-status' + (item.completed ? " is-done" : "") + '">' + (item.completed ? A.icon("check") : "") + "</span>" +
        '<span class="sidebar-activity-title">' + A.escapeHtml(item.title) + "</span>" +
        "</a>"
      );
    }).join("");

    return (
      '<section class="aside-card" aria-label="Activities for this day">' +
      "<h2>Day " + day.day + "</h2>" +
      '<p style="color:var(--ink-soft);font-weight:650;font-size:13px;margin-top:8px">' + A.escapeHtml(day.title) + "</p>" +
      (day.goal ? "<p>" + A.escapeHtml(day.goal) + "</p>" : "") +
      '<div class="sidebar-activity-list">' + activities + "</div>" +
      "</section>"
    );
  }

  function renderWeekSidebar(week) {
    if (!week) return "";
    var progress = week.progress || { completed: 0, available: 0, percent: 0 };
    return (
      '<section class="aside-card" aria-label="Week context">' +
      "<h2>Week " + week.week + "</h2>" +
      '<p style="color:var(--ink-soft);font-weight:650;font-size:13px;margin-top:8px">' + A.escapeHtml(week.title) + "</p>" +
      '<div class="progress-wrap">' +
      '<div class="progress-row"><span>Week progress</span><strong>' + A.formatNumber(progress.completed) + " / " + A.formatNumber(progress.available) + "</strong></div>" +
      A.progressBar(progress.percent || 0, { thin: true, label: "Week " + week.week + " progress", variant: "lavender" }) +
      "</div>" +
      '<p style="margin-top:12px"><a href="/weeks/' + week.week + '">Week overview →</a></p>' +
      "</section>"
    );
  }

  function renderProjectSidebar(activity) {
    if (!activity.project_id) return "";
    if (state.projectError) {
      return (
        '<section class="aside-card" aria-label="Project milestone"><h2>Project milestone</h2>' +
        '<div class="notice notice--warning" style="margin-top:10px">Project details could not be loaded.</div>' +
        '<p style="margin-top:10px"><a href="/progress#projects">View projects →</a></p></section>'
      );
    }
    if (!state.project) return "";
    var project = state.project;
    var milestone = null;
    (project.milestones || []).forEach(function (item) {
      if (item.id === activity.milestone_id) milestone = item;
    });
    var progress = project.progress || { completed: 0, total: 0, percent: 0 };
    return (
      '<section class="aside-card" aria-label="Project milestone">' +
      "<h2>Project milestone</h2>" +
      '<p style="color:var(--ink-soft);font-weight:650;font-size:13px;margin-top:8px">' + A.escapeHtml(project.title) + "</p>" +
      (milestone ? "<p>" + A.escapeHtml(milestone.title) + " · Week " + milestone.week + ", Day " + milestone.day + "</p>" : "") +
      '<div class="progress-wrap">' +
      '<div class="progress-row"><span>Project progress</span><strong>' + A.formatNumber(progress.percent || 0) + "%</strong></div>" +
      A.progressBar(progress.percent || 0, { thin: true, label: project.title + " progress", variant: "sage" }) +
      "</div>" +
      '<p style="margin-top:12px"><a href="/progress#projects">View project progress →</a></p>' +
      "</section>"
    );
  }

  function renderAvailableActivity(activity, week, day, currentIndex, flat) {
    var completed = Boolean(activity.completed);
    var projectLink = activity.project_id
      ? '<span class="chip chip--project">Project milestone</span>'
      : "";
    var dayTitle = day ? day.title : "";
    var backLabel = "Week " + activity.week + (dayTitle ? " · " + dayTitle : "");

    var controls =
      '<div class="completion-controls">' +
      '<button type="button" id="completion-button" class="btn ' + (completed ? "btn-success" : "btn-primary") + '" aria-pressed="' + (completed ? "true" : "false") + '">' +
      A.icon(completed ? "checkCircle" : "check") +
      "<span>" + (completed ? "Completed · Undo" : "Mark complete") + "</span>" +
      "</button>" +
      '<span class="completion-status" id="completion-status" aria-live="polite">' +
      (completed && activity.completed_at ? "Completed " + A.escapeHtml(A.formatDateTime(activity.completed_at)) : "Not completed yet") +
      "</span>" +
      '<span class="inline-message inline-message--error" id="completion-error" role="alert" hidden></span>' +
      "</div>";

    var meta = [];
    meta.push('<span class="chip">' + A.escapeHtml(A.formatMinutes(activity.minutes) || "Self-paced") + "</span>");
    meta.push('<span class="chip">' + A.typeLabel(activity.type) + "</span>");
    if (projectLink) meta.push(projectLink);

    var header =
      '<a class="back-link" href="/weeks/' + activity.week + '">← ' + A.escapeHtml(backLabel) + "</a>" +
      '<section class="card reader-header">' +
      '<div class="reader-header-top">' +
      '<div class="reader-header-copy">' +
      '<div class="reader-topline">' +
      A.typeChip(activity.type) +
      '<span class="chip">Week ' + activity.week + "</span>" +
      '<span class="chip">Day ' + activity.day + "</span>" +
      '<span class="status-pill ' + (completed ? "status-pill--completed" : "status-pill--neutral") + '" id="reader-completion-pill">' +
      (completed ? "Completed" : "Not completed") + "</span>" +
      "</div>" +
      "<h1>" + A.escapeHtml(activity.title) + "</h1>" +
      '<div class="reader-submeta">' + meta.join('<span class="meta-dot" aria-hidden="true"></span>') + "</div>" +
      "</div>" +
      controls +
      "</div>" +
      "</section>";

    var pager = "";
    if (flat && flat.length) {
      var previous = currentIndex > 0 ? flat[currentIndex - 1] : null;
      var next = currentIndex >= 0 && currentIndex < flat.length - 1 ? flat[currentIndex + 1] : null;
      pager =
        '<nav class="pager-nav" aria-label="Activity navigation">' +
        (previous
          ? '<a class="pager-link" href="' + A.activityUrl(previous) + '"><span>Previous</span><strong>← ' + A.escapeHtml(previous.title) + "</strong></a>"
          : '<span class="pager-link is-disabled" aria-hidden="true"></span>') +
        (next
          ? '<a class="pager-link pager-link--next" href="' + A.activityUrl(next) + '"><span>Next</span><strong>' + A.escapeHtml(next.title) + " →</strong></a>"
          : '<span class="pager-link is-disabled" aria-hidden="true"></span>') +
        "</nav>";
    }

    var aside =
      '<aside class="reader-aside" aria-label="Activity context">' +
      renderDaySidebar(day, activity) +
      renderWeekSidebar(week) +
      renderProjectSidebar(activity) +
      "</aside>";

    root.innerHTML =
      header +
      '<div class="reader-layout">' +
      '<div class="reader-main">' +
      '<article class="card reader-content-card prose" id="lesson-content"></article>' +
      pager +
      "</div>" +
      aside +
      "</div>";

    var contentEl = document.getElementById("lesson-content");
    var markdown = window.AcademyMarkdown;
    if (markdown && typeof markdown.render === "function") {
      contentEl.innerHTML = markdown.render(activity.content || "");
      removeDuplicateHeading(contentEl, activity, day);
      if (activity.guided_practice) foldAnswers(contentEl);
    } else {
      contentEl.innerHTML = A.emptyStateHtml({
        icon: "alert",
        title: "Markdown renderer unavailable",
        message: "The lesson content could not be displayed."
      });
    }

    var button = document.getElementById("completion-button");
    if (button) {
      button.addEventListener("click", function () {
        toggleCompletion();
      });
    }
  }

  function syncLocalProgress(updated) {
    var activity = state.activity;
    if (!activity) return;

    function applyCompletion(item) {
      item.completed = Boolean(updated.completed);
      item.completed_at = updated.completed_at || null;
    }

    if (state.day) {
      var dayActivities = state.day.activities || [];
      dayActivities.forEach(function (item) {
        if (item.id === activity.id) applyCompletion(item);
      });
      var dayCompleted = 0;
      var dayAvailable = 0;
      dayActivities.forEach(function (item) {
        if (item.completed) dayCompleted += 1;
        if (item.available !== false) dayAvailable += 1;
      });
      state.day.progress = {
        completed: dayCompleted,
        available: dayAvailable,
        total: dayActivities.length,
        percent: dayActivities.length > 0 ? Math.round((dayCompleted * 100) / dayActivities.length) : 0
      };
    }

    if (state.week) {
      var weekTotal = 0;
      var weekCompleted = 0;
      var weekAvailable = 0;
      (state.week.days || []).forEach(function (weekDay) {
        (weekDay.activities || []).forEach(function (item) {
          weekTotal += 1;
          if (item.completed) weekCompleted += 1;
          if (item.available !== false) weekAvailable += 1;
        });
      });
      state.week.progress = {
        completed: weekCompleted,
        available: weekAvailable,
        total: weekTotal,
        percent: weekTotal > 0 ? Math.round((weekCompleted * 100) / weekTotal) : 0
      };
    }

    if (state.project && activity.project_id === state.project.id) {
      var milestones = state.project.milestones || [];
      var projectCompleted = 0;
      var projectAvailable = 0;
      milestones.forEach(function (milestone) {
        if (milestone.id === activity.milestone_id) applyCompletion(milestone);
        if (milestone.completed) projectCompleted += 1;
        if (milestone.available) projectAvailable += 1;
      });
      state.project.progress = {
        completed: projectCompleted,
        available: projectAvailable,
        total: milestones.length,
        percent: milestones.length > 0 ? Math.round((projectCompleted * 100) / milestones.length) : 0
      };
    }

    var aside = root.querySelector(".reader-aside");
    if (aside) {
      aside.innerHTML =
        renderDaySidebar(state.day, activity) +
        renderWeekSidebar(state.week) +
        renderProjectSidebar(activity);
    }
  }

  function updateCompletionUi() {
    var activity = state.activity;
    if (!activity) return;
    var completed = Boolean(activity.completed);
    var button = document.getElementById("completion-button");
    var pill = document.getElementById("reader-completion-pill");
    var status = document.getElementById("completion-status");

    if (button) {
      button.disabled = Boolean(state.busy);
    }
    if (button && !state.busy) {
      button.className = "btn " + (completed ? "btn-success" : "btn-primary");
      button.setAttribute("aria-pressed", completed ? "true" : "false");
      button.innerHTML =
        A.icon(completed ? "checkCircle" : "check") +
        "<span>" + (completed ? "Completed · Undo" : "Mark complete") + "</span>";
    }
    if (pill) {
      pill.className = "status-pill " + (completed ? "status-pill--completed" : "status-pill--neutral");
      pill.textContent = completed ? "Completed" : "Not completed";
    }
    if (status) {
      status.textContent = completed && activity.completed_at
        ? "Completed " + A.formatDateTime(activity.completed_at)
        : "Not completed yet";
    }
  }

  async function toggleCompletion() {
    if (state.busy || !state.activity) return;
    var activity = state.activity;
    var button = document.getElementById("completion-button");
    var errorEl = document.getElementById("completion-error");
    var statusEl = document.getElementById("completion-status");

    state.busy = true;
    if (errorEl) {
      errorEl.hidden = true;
      errorEl.textContent = "";
    }
    if (button) {
      button.disabled = true;
      button.innerHTML = '<span class="spinner" aria-hidden="true"></span><span>Saving…</span>';
    }
    if (statusEl) statusEl.textContent = "Saving completion…";

    try {
      var path = "/api/activities/" + encodeURIComponent(activity.id) + "/complete";
      var updated;
      if (activity.completed) {
        updated = await A.api.del(path);
      } else {
        updated = await A.api.post(path);
      }
      state.activity = Object.assign({}, activity, updated);
      state.busy = false;
      syncLocalProgress(updated);
      updateCompletionUi();
      A.showToast(
        state.activity.completed ? "Activity marked complete." : "Completion undone.",
        state.activity.completed ? "success" : "info"
      );
    } catch (error) {
      state.busy = false;
      updateCompletionUi();
      var message = error && error.message ? error.message : "The completion update failed.";
      if (errorEl) {
        errorEl.hidden = false;
        errorEl.textContent = message;
      }
      if (statusEl) {
        statusEl.textContent = activity.completed
          ? "Completed " + A.formatDateTime(activity.completed_at)
          : "Not completed yet";
      }
      A.showToast(message, "error");
    }
  }

  function renderUnavailableActivity(activity) {
    var title = activity.available === false ? "This activity is not available yet" : "No lesson content";
    var message = activity.available === false
      ? "Week " + activity.week + " is still an outline. Lessons, exercises and quizzes for this week have not been authored yet, so activities cannot be opened or completed."
      : "The curriculum API returned this activity without readable Markdown content.";

    document.title = activity.title + " · LUMORA";
    var planLink = activity.available === false
      ? '<a class="btn btn-secondary" href="/weeks/' + activity.week + '">Back to Week ' + activity.week + "</a>"
      : '<a class="btn btn-secondary" href="/curriculum">Back to curriculum</a>';

    root.innerHTML =
      '<a class="back-link" href="/weeks/' + activity.week + '">← Week ' + activity.week + "</a>" +
      '<section class="card card-padded" aria-label="Activity unavailable">' +
      '<div class="chip-row" style="margin-bottom:10px">' +
      A.typeChip(activity.type) +
      '<span class="chip">Week ' + activity.week + "</span>" +
      '<span class="chip">Day ' + activity.day + "</span></div>" +
      '<h1 style="font-size:26px;letter-spacing:-0.03em">' + A.escapeHtml(activity.title) + "</h1>" +
      '<div style="margin-top:18px">' +
      A.emptyStateHtml({
        icon: "lock",
        title: title,
        message: message,
        actionHtml: planLink
      }) +
      "</div>" +
      "</section>";
  }

  async function loadActivity() {
    if (!activityId) {
      root.innerHTML = A.errorStateHtml({
        title: "Activity not found",
        message: "No activity was specified in the address.",
        retry: false,
        backHref: "/curriculum",
        backLabel: "Back to curriculum"
      });
      return;
    }

    A.setLoading(root, "Opening activity…");
    try {
      var activity = await A.api.get("/api/activities/" + encodeURIComponent(activityId) + "?context=week");

      if (activity.available && activity.quiz && activity.quiz.id) {
        root.innerHTML =
          '<div class="loading-state" role="status"><span class="spinner" aria-hidden="true"></span><span>Opening quiz…</span></div>';
        window.location.replace("/quizzes/" + encodeURIComponent(activity.quiz.id));
        return;
      }

      if (!activity.available || activity.content == null) {
        renderUnavailableActivity(activity);
        return;
      }

      var requests = [activity.week_context || A.api.get("/api/weeks/" + activity.week)];
      if (activity.project_id) {
        requests.push(A.api.get("/api/projects/" + encodeURIComponent(activity.project_id)));
      } else {
        requests.push(Promise.resolve(null));
      }
      var results = await Promise.allSettled(requests);
      var week = results[0].status === "fulfilled" ? results[0].value : null;
      var project = results[1].status === "fulfilled" ? results[1].value : null;
      var projectError = results[1].status === "rejected" ? results[1].reason : null;

      var context = findActivityContext(week, activity);
      state = {
        activity: activity,
        week: week,
        day: context.day,
        project: project,
        projectError: projectError,
        busy: false
      };

      document.title = activity.title + " · Week " + activity.week + " · LUMORA";
      renderAvailableActivity(
        activity,
        week,
        context.day,
        context.currentIndex,
        week ? getFlatActivities(week) : []
      );
    } catch (error) {
      state = { activity: null, week: null, day: null, project: null, projectError: null, busy: false };
      var isNotFound = error && error.status === 404;
      root.innerHTML = A.errorStateHtml({
        title: isNotFound ? "Activity not found" : "Activity could not be opened",
        message: error && error.message ? error.message : "The requested activity could not be loaded.",
        retry: !isNotFound,
        backHref: "/curriculum",
        backLabel: "Back to curriculum"
      });
    }
  }

  root.addEventListener("click", function (event) {
    var retry = event.target.closest ? event.target.closest("[data-retry]") : null;
    if (retry) loadActivity();
  });

  loadActivity();
})();
