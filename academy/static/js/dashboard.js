(function () {
  "use strict";

  var A = window.Academy;
  var root = document.getElementById("dashboard-root");
  if (!A || !root) return;

  var dateEl = document.getElementById("dashboard-date");
  var greetingEl = document.getElementById("dashboard-greeting");
  var subtitleEl = document.getElementById("dashboard-subtitle");
  var ctaEl = document.getElementById("dashboard-primary-cta");
  var TOTAL_DAYS;

  function plural(count, singular, pluralWord) {
    return count === 1 ? singular : (pluralWord || singular + "s");
  }

  function headerDateText() {
    try {
      return new Intl.DateTimeFormat("en-GB", {
        weekday: "long",
        day: "numeric",
        month: "long",
        year: "numeric"
      }).format(new Date());
    } catch (_error) {
      return new Date().toDateString();
    }
  }

  function statCard(options) {
    var darkClass = options.dark ? " stat-card--dark" : "";
    var progress = options.percent != null
      ? '<div class="progress-wrap">' +
        A.progressBar(options.percent, { thin: true, label: options.label + " progress", variant: options.variant || "" }) +
        "</div>"
      : "";
    return (
      '<article class="stat-card' +
      darkClass +
      '">' +
      '<div class="stat-card-top"><span class="stat-label">' +
      A.escapeHtml(options.label) +
      '</span><span class="stat-icon">' +
      A.icon(options.icon) +
      "</span></div>" +
      '<div class="stat-value">' +
      options.value +
      "</div>" +
      '<div class="stat-meta">' +
      A.escapeHtml(options.meta) +
      "</div>" +
      progress +
      "</article>"
    );
  }

  function updateHeader(programme, aggregate, today) {
    if (dateEl) dateEl.textContent = headerDateText() + " · Personal learning workspace";
    if (greetingEl) {
      greetingEl.textContent = aggregate.completed > 0 ? "Welcome back" : "Welcome to GSoC Academy";
    }
    if (subtitleEl) subtitleEl.textContent = programme.description;
    if (!ctaEl) return;

    if (!programme.start_date) {
      ctaEl.href = "/settings";
      ctaEl.textContent = "Set start date";
      return;
    }
    if (today && today.status === "active" && today.day) {
      ctaEl.href = "/weeks/" + today.day.week;
      ctaEl.textContent = "Open Week " + today.day.week;
    } else if (today && today.status === "after_end") {
      ctaEl.href = "/progress";
      ctaEl.textContent = "Review progress";
    } else if (today && today.status === "before_start") {
      ctaEl.href = "/settings";
      ctaEl.textContent = "View schedule settings";
    } else {
      ctaEl.href = "/curriculum";
      ctaEl.textContent = "Browse curriculum";
    }
  }

  function renderToday(programme, today, todayError) {
    var heading =
      '<div class="section-heading"><div><h2>Today\'s schedule</h2><p>Your scheduled learning for today</p></div>' +
      (today && today.date ? '<span class="chip">' + A.escapeHtml(A.formatDateOnly(today.date)) + "</span>" : "") +
      "</div>";

    var body;
    if (!programme.start_date) {
      body = A.emptyStateHtml({
        icon: "calendar",
        title: "Set a start date to unlock your daily schedule",
        message: "Choose the day you want to begin. GSoC Academy will then show today's activities, upcoming days and catch-up items.",
        actionHtml: '<a class="btn btn-primary" href="/settings">Set start date</a>'
      });
      return '<section aria-label="Today\'s schedule">' + heading + '<div class="card card-padded">' + body + "</div></section>";
    }

    if (todayError) {
      body = A.errorStateHtml({
        title: "Today's schedule could not be loaded",
        message: todayError.message || "The schedule request failed.",
        retry: true
      });
      return '<section aria-label="Today\'s schedule">' + heading + '<div class="card card-padded">' + body + "</div></section>";
    }

    if (!today) {
      body = A.emptyStateHtml({
        icon: "calendar",
        title: "No schedule response",
        message: "Refresh the page to load today's schedule."
      });
      return '<section aria-label="Today\'s schedule">' + heading + '<div class="card card-padded">' + body + "</div></section>";
    }

    if (today.status === "before_start") {
      body =
        '<div class="empty-state">' +
        '<span class="empty-icon">' + A.icon("calendar") + "</span>" +
        "<h3>Your programme has not started yet</h3>" +
        "<p>Day 1 begins on " + A.escapeHtml(A.formatDateOnly(today.start_date)) +
        ". You can preview the first week until then.</p>" +
        '<a class="btn btn-secondary" href="/weeks/1">Preview Week 1</a>' +
        "</div>";
      return '<section aria-label="Today\'s schedule">' + heading + '<div class="card card-padded">' + body + "</div></section>";
    }

    if (today.status === "after_end") {
      body = A.emptyStateHtml({
        icon: "flag",
        title: "The study schedule has ended",
        message: "You can still revisit lessons, retake quizzes and review your progress. Use catch-up below if anything is unfinished.",
        actionHtml: '<a class="btn btn-secondary" href="/progress">Review progress</a>'
      });
      return '<section aria-label="Today\'s schedule">' + heading + '<div class="card card-padded">' + body + "</div></section>";
    }

    var day = today.day;
    if (!day) {
      body = A.emptyStateHtml({ icon: "calendar", title: "No activities scheduled today", message: "Check the curriculum for available weeks." });
      return '<section aria-label="Today\'s schedule">' + heading + '<div class="card card-padded">' + body + "</div></section>";
    }

    var outlineNotice = day.week_status !== "ready"
      ? '<div class="notice notice--warning" role="note">This week is still an outline, so today\'s planned activities are not available yet.</div>'
      : "";

    var activities = day.activities && day.activities.length
      ? day.activities.map(function (activity) {
          return A.activityRow(activity, { unavailableLabel: "Outline" });
        }).join("")
      : A.emptyStateHtml({ icon: "list", title: "No activities planned", message: "There are no scheduled activities for this day." });

    var progressBlock = "";
    var actions = "";
    if (day.week_status === "ready") {
      progressBlock =
        '<div class="today-progress">' +
        '<div class="progress-row"><span>Day progress</span><strong>' +
        A.formatNumber(day.progress.completed) + " / " + A.formatNumber(day.progress.available) +
        " complete</strong></div>" +
        A.progressBar(day.progress.percent, { thin: true, label: "Today's day progress", variant: "sage" }) +
        "</div>";
      actions =
        '<div class="today-actions">' +
        '<a class="btn btn-primary btn-sm" href="/weeks/' + day.week + '">Open Week ' + day.week + "</a>" +
        '<a class="btn btn-secondary btn-sm" href="/curriculum">All weeks</a>' +
        "</div>";
    } else {
      actions =
        '<div class="today-actions">' +
        '<a class="btn btn-secondary btn-sm" href="/curriculum">View curriculum</a>' +
        "</div>";
    }

    body =
      outlineNotice +
      '<div class="today-header">' +
      '<div class="day-badge"><span>Day</span><strong>' + day.day + "</strong></div>" +
      '<div class="today-copy">' +
      '<div class="chip-row" style="margin-bottom:7px">' +
      '<span class="chip chip--lesson">Week ' + day.week + "</span>" +
      '<span class="status-pill ' + (day.week_status === "ready" ? "status-pill--ready" : "status-pill--outline") + '">' +
      (day.week_status === "ready" ? "Ready" : "Outline") + "</span>" +
      '<span class="chip">' + A.escapeHtml(A.formatMinutes(day.planned_minutes) || "No duration") + " planned</span>" +
      "</div>" +
      "<h2>" + A.escapeHtml(day.title) + "</h2>" +
      "<p>" + A.escapeHtml(day.goal || "") + "</p>" +
      "</div>" +
      "</div>" +
      '<div class="activity-list">' + activities + "</div>" +
      progressBlock +
      actions;

    return '<section aria-label="Today\'s schedule">' + heading + '<div class="card today-card">' + body + "</div></section>";
  }

  function renderUpcomingDay(day) {
    var activities = day.activities && day.activities.length
      ? day.activities.map(function (activity) {
          return A.activityRow(activity, { unavailableLabel: "Outline" });
        }).join("")
      : A.emptyStateHtml({ icon: "list", title: "No activities", message: "Nothing is planned for this day." });
    return (
      '<div class="upcoming-day">' +
      '<div class="upcoming-day-head">' +
      "<div><strong>Day " + day.day + " · " + A.escapeHtml(day.title) + "</strong></div>" +
      "<span>Week " + day.week + " · " + A.escapeHtml(A.formatMinutes(day.planned_minutes) || "") + "</span>" +
      "</div>" +
      '<div class="activity-list">' + activities + "</div>" +
      "</div>"
    );
  }

  function renderUpcoming(programme, today, todayError, upcomingDays, previewDay, previewError) {
    var heading =
      '<div class="section-heading"><div><h2>Upcoming activities</h2><p>What is coming up next in your schedule</p></div></div>';
    var body = "";

    if (!programme.start_date) {
      if (previewDay) {
        body =
          '<div class="notice notice--info" style="margin-bottom:12px">This is a preview of Day 1. Set a start date to schedule it on your calendar.</div>' +
          '<div class="upcoming-group">' + renderUpcomingDay(previewDay) + "</div>";
      } else if (previewError) {
        body = '<div class="notice notice--warning">The first-day preview could not be loaded. ' + A.escapeHtml(previewError.message || "") + "</div>";
      } else {
        body = A.emptyStateHtml({ icon: "calendar", title: "No upcoming activities yet", message: "Set a start date to begin planning your schedule." });
      }
      return '<section aria-label="Upcoming activities">' + heading + '<div class="card card-padded">' + body + "</div></section>";
    }

    if (todayError) {
      body = '<div class="notice notice--warning">Upcoming days are unavailable because today\'s schedule could not be loaded.</div>';
    } else if (today && today.status === "after_end") {
      body = A.emptyStateHtml({ icon: "flag", title: "Nothing else is scheduled", message: "The study schedule is complete. Revisit any ready week whenever you like." });
    } else if (upcomingDays && upcomingDays.length) {
      body = '<div class="upcoming-group">' + upcomingDays.map(renderUpcomingDay).join("") + "</div>";
    } else if (today && today.status === "active" && today.day_number >= TOTAL_DAYS) {
      body = A.emptyStateHtml({ icon: "flag", title: "Today is the final scheduled day", message: "You’ve reached the end of the schedule." });
    } else {
      body = A.emptyStateHtml({ icon: "calendar", title: "No upcoming days to show", message: "New scheduled days will appear here when they are available." });
    }

    return '<section aria-label="Upcoming activities">' + heading + '<div class="card card-padded">' + body + "</div></section>";
  }

  function renderCatchUp(programme, catchUp, catchUpError) {
    var heading =
      '<div class="section-heading"><div><h2>Catch-up</h2><p>Incomplete activities from earlier scheduled days</p></div></div>';
    var body = "";

    if (!programme.start_date) {
      body = A.emptyStateHtml({
        icon: "inbox",
        title: "Catch-up starts with your schedule",
        message: "Once your programme begins, any unfinished activities from earlier days will be collected here.",
        actionHtml: '<a class="btn btn-secondary" href="/settings">Set start date</a>'
      });
      return '<section aria-label="Catch-up activities">' + heading + '<div class="card card-padded">' + body + "</div></section>";
    }

    if (catchUpError) {
      body = A.errorStateHtml({
        title: "Catch-up activities could not be loaded",
        message: catchUpError.message || "The catch-up request failed.",
        retry: true
      });
      return '<section aria-label="Catch-up activities">' + heading + '<div class="card card-padded">' + body + "</div></section>";
    }

    if (!catchUp || !catchUp.count) {
      body = A.emptyStateHtml({
        icon: "checkCircle",
        title: "You're all caught up",
        message: "There are no incomplete ready-week activities from earlier scheduled days."
      });
      return '<section aria-label="Catch-up activities">' + heading + '<div class="card card-padded">' + body + "</div></section>";
    }

    var firstItems = catchUp.activities.slice(0, 6);
    var remaining = catchUp.count - firstItems.length;
    var list = firstItems.map(function (activity) {
      return A.activityRow(activity, { showDayTitle: true });
    }).join("");

    body =
      '<div class="catchup-summary">' +
      "<p><strong>" + A.formatNumber(catchUp.count) + "</strong> incomplete " +
      plural(catchUp.count, "activity", "activities") + " from earlier scheduled days.</p>" +
      '<a class="btn btn-secondary btn-sm" href="/progress">View progress</a>' +
      "</div>" +
      '<div class="activity-list">' + list + "</div>" +
      (remaining > 0
        ? '<p class="catchup-more">+ ' + A.formatNumber(remaining) + " more " +
          plural(remaining, "activity", "activities") + '. <a href="/progress">See activity completion</a></p>'
        : "");

    return '<section aria-label="Catch-up activities">' + heading + '<div class="card card-padded">' + body + "</div></section>";
  }

  function renderCurrentWeek(programme, today, todayError) {
    if (!programme.start_date) {
      return (
        '<section class="card current-week-card" aria-label="Current week">' +
        '<div class="current-week-eyebrow"><span class="eyebrow">Current week</span><span class="status-pill status-pill--neutral">Not scheduled</span></div>' +
        "<h2>Your schedule starts here</h2>" +
        '<p class="week-theme">Set a start date to see which week is current and keep your study plan on track.</p>' +
        '<div class="current-week-footer"><span>Start date not set</span><a href="/settings">Set start date →</a></div>' +
        "</section>"
      );
    }

    if (todayError) {
      return (
        '<section class="card current-week-card" aria-label="Current week">' +
        '<div class="current-week-eyebrow"><span class="eyebrow">Current week</span></div>' +
        "<h2>Current week unavailable</h2>" +
        '<p class="week-theme">The schedule could not be resolved right now.</p>' +
        '<div class="current-week-footer"><a href="/curriculum">Browse curriculum →</a></div>' +
        "</section>"
      );
    }

    if (!today) {
      return "";
    }

    if (today.status === "before_start") {
      return (
        '<section class="card current-week-card" aria-label="Current week">' +
        '<div class="current-week-eyebrow"><span class="eyebrow">Current week</span><span class="status-pill status-pill--before">Before start</span></div>' +
        "<h2>Week 1 is waiting</h2>" +
        '<p class="week-theme">Your schedule begins on ' + A.escapeHtml(A.formatDateOnly(today.start_date)) + ". Preview the first week when you are ready.</p>" +
        '<div class="current-week-footer"><span>Starts ' + A.escapeHtml(A.formatDateOnly(today.start_date, "short")) + '</span><a href="/weeks/1">Preview Week 1 →</a></div>' +
        "</section>"
      );
    }

    if (today.status === "after_end") {
      return (
        '<section class="card current-week-card" aria-label="Current week">' +
        '<div class="current-week-eyebrow"><span class="eyebrow">Current week</span><span class="status-pill status-pill--after">Schedule ended</span></div>' +
        "<h2>The study schedule has ended</h2>" +
        '<p class="week-theme">Your learning record is preserved. Revisit ready weeks or review your progress and quiz attempts.</p>' +
        '<div class="current-week-footer"><span>Start date ' + A.escapeHtml(A.formatDateOnly(today.start_date, "short")) + '</span><a href="/progress">View progress →</a></div>' +
        "</section>"
      );
    }

    var weekNumber = today.day ? today.day.week : null;
    var week = weekNumber
      ? programme.weeks.find(function (item) { return item.week === weekNumber; })
      : null;
    if (!week) return "";

    var isReady = week.status === "ready";
    var progress = week.progress;
    var progressHtml = isReady
      ? '<div class="progress-wrap">' +
        '<div class="progress-row"><span>Week progress</span><strong>' + A.formatNumber(progress.completed) + " / " + A.formatNumber(progress.available) + "</strong></div>" +
        A.progressBar(progress.percent, { thin: true, label: "Week " + week.week + " progress", variant: "lavender" }) +
        "</div>"
      : '<div class="notice notice--warning" style="margin-top:12px">This week is an outline. Content is not available yet.</div>';

    return (
      '<section class="card current-week-card" aria-label="Current week">' +
      '<div class="current-week-eyebrow"><span class="eyebrow">Current week</span><span class="status-pill ' +
      (isReady ? "status-pill--ready" : "status-pill--outline") + '">' + (isReady ? "Ready" : "Outline") + "</span></div>" +
      "<h2>Week " + week.week + " · " + A.escapeHtml(week.title) + "</h2>" +
      '<p class="week-theme">' + A.escapeHtml(week.theme) + "</p>" +
      progressHtml +
      '<div class="current-week-footer"><span>Days ' + week.day_start + "–" + week.day_end + ' · ' + A.formatNumber(progress.total) + ' activities</span><a href="/weeks/' + week.week + '">View week →</a></div>' +
      "</section>"
    );
  }

  function renderProjects(projects, projectsError) {
    var content;
    if (projectsError) {
      content = '<div class="notice notice--warning">Project milestones could not be loaded. ' + A.escapeHtml(projectsError.message || "") + "</div>";
    } else if (!projects.length) {
      content = '<p style="margin-top:9px;color:var(--muted);font-size:12.5px;line-height:1.55">No project milestones are configured in this curriculum pack. When projects are added, their progress will appear here.</p>';
    } else {
      content =
        '<div class="project-mini-list" style="margin-top:12px">' +
        projects.map(function (project) {
          var progress = project.progress || {};
          return (
            '<div class="project-mini">' +
            '<div class="project-mini-head"><strong>' + A.escapeHtml(project.title) + "</strong><span>" + A.formatNumber(progress.percent || 0) + "%</span></div>" +
            A.progressBar(progress.percent || 0, { thin: true, label: project.title + " progress", variant: "sage" }) +
            '<p style="margin-top:6px;color:var(--muted);font-size:11.5px">' +
            A.formatNumber(progress.completed || 0) + " of " + A.formatNumber(progress.total || 0) + " milestones complete</p>" +
            "</div>"
          );
        }).join("") +
        "</div>" +
        '<div class="current-week-footer"><span>Project milestones</span><a href="/progress#projects">View details →</a></div>';
    }

    return (
      '<section class="card card-padded" aria-label="Project milestones">' +
      '<div class="section-heading" style="margin-bottom:0"><div><h2>Project milestones</h2></div><span class="stat-icon">' + A.icon("folder") + "</span></div>" +
      content +
      "</section>"
    );
  }

  function programmeCard(programme) {
    var assignedAt = programme.assigned_at ? new Date(programme.assigned_at).toLocaleDateString("en-GB") : "";
    return (
      '<article class="programme-card" data-programme-id="' +
      A.escapeHtml(programme.id) + '">' +
      '<div class="programme-card-head">' +
      '<h2>' + A.escapeHtml(programme.title || "Untitled curriculum") + "</h2>" +
      '<span class="programme-chip">' + A.escapeHtml(programme.client_key || "") + "</span>" +
      "</div>" +
      (programme.description
        ? '<p class="programme-desc">' + A.escapeHtml(programme.description) + "</p>"
        : "") +
      '<div class="programme-card-meta">' +
      '<span>Days: ' + A.formatNumber(programme.total_days) + "</span>" +
      (assignedAt ? '<span>Assigned: ' + A.escapeHtml(assignedAt) + "</span>" : "") +
      "</div>" +
      '<div class="programme-card-actions">' +
      '<a class="btn btn-primary" href="#">View curriculum</a>' +
      '</div>' +
      "</article>"
    );
  }

  function renderProgrammesList(programmes, banks) {
    var bankCards = (banks || []).map(function (bank) {
      return '<article class="resource-card"><p class="eyebrow">Question bank</p><h2>' + A.escapeHtml(bank.title) + '</h2><p>' + A.formatNumber(bank.question_count) + ' questions</p><a class="button button-primary" href="/question-banks/' + encodeURIComponent(bank.id) + '">Browse bank</a></article>';
    }).join("");

    var programmeCards = programmes.map(programmeCard).join("");

    root.innerHTML =
      '<section class="page-heading"><div><p class="eyebrow">Your assigned curricula</p><h1>My dashboard</h1><p class="page-subtitle">Select a curriculum to view its schedule and progress.</p></div></section>' +
      (programmeCards
        ? '<div class="programme-grid">' + programmeCards + "</div>"
        : A.emptyStateHtml({
            icon: "book",
            title: "No curricula assigned",
            message: "No learning curricula have been assigned to your account yet. Ask an administrator to assign one.",
          })) +
      (bankCards ? '<div class="resource-grid"><p class="eyebrow">Question banks</p>' + bankCards + "</div>" : "");
  }

  function renderDashboard(data) {
    var programme = data.programme;
    var weeks = programme.weeks || [];
    var readyWeeks = weeks.filter(function (week) { return week.status === "ready"; });
    var outlineWeeks = weeks.filter(function (week) { return week.status !== "ready"; });

    var completed = weeks.reduce(function (sum, week) { return sum + Number((week.progress && week.progress.completed) || 0); }, 0);
    var available = weeks.reduce(function (sum, week) { return sum + Number((week.progress && week.progress.available) || 0); }, 0);
    var percent = available > 0 ? Math.round((completed * 100) / available) : 0;
    var aggregate = { completed: completed, available: available, percent: percent };

    updateHeader(programme, aggregate, data.today);

    var stats =
      '<section class="stats-grid" aria-label="Curriculum overview">' +
      statCard({
        label: "Overall progress",
        icon: "chart",
        dark: true,
        value: A.formatNumber(percent) + "%",
        meta: A.formatNumber(completed) + " of " + A.formatNumber(available) + " ready activities completed",
        percent: percent,
        variant: "sage"
      }) +
      statCard({
        label: "Completed activities",
        icon: "checkCircle",
        value: A.formatNumber(completed),
        meta: "of " + A.formatNumber(available) + " ready activities"
      }) +
      statCard({
        label: "Ready weeks",
        icon: "layers",
        value: A.formatNumber(readyWeeks.length) + " <small>of " + A.formatNumber(weeks.length) + "</small>",
        meta: outlineWeeks.length
          ? A.formatNumber(outlineWeeks.length) + " outline " + plural(outlineWeeks.length, "week") + " still ahead"
          : "All weeks are ready"
      }) +
      statCard({
        label: "Outline weeks",
        icon: "clock",
        value: A.formatNumber(outlineWeeks.length),
        meta: outlineWeeks.length ? "Planned placeholders, not yet authored" : "No outline weeks remain"
      }) +
      "</section>";

    var mainColumn =
      '<div class="dashboard-column">' +
      renderToday(programme, data.today, data.todayError) +
      renderUpcoming(programme, data.today, data.todayError, data.upcomingDays, data.previewDay, data.previewError) +
      renderCatchUp(programme, data.catchUp, data.catchUpError) +
      "</div>";

    var sideColumn =
      '<div class="dashboard-column">' +
      renderCurrentWeek(programme, data.today, data.todayError) +
      renderProjects(data.projects, data.projectsError) +
      "</div>";

    root.innerHTML =
      '<section class="page-heading"><div><p class="eyebrow">Your assigned curricula</p><h1>My dashboard</h1><p class="page-subtitle">Active curriculum: ' + A.escapeHtml(programme.title) + "</p></div></section>" +
      stats + '<div class="dashboard-grid">' + mainColumn + sideColumn + "</div>";
  }

  async function loadProgrammeDetail(programmeId) {
    var results = await Promise.allSettled([
      A.api.get("/api/programmes/" + encodeURIComponent(programmeId) + "/programme"),
      A.api.get("/api/programmes/" + encodeURIComponent(programmeId) + "/projects")
    ]);
    if (results[0].status !== "fulfilled") throw results[0].reason;

    var programme = results[0].value;
    TOTAL_DAYS = programme.total_days || (programme.weeks || []).length * 7;
    var projects = [];
    var projectsError = null;
    if (results[1].status === "fulfilled") {
      projects = Array.isArray(results[1].value.projects) ? results[1].value.projects : [];
    } else {
      projectsError = results[1].reason;
    }

    var today = null;
    var todayError = null;
    var catchUp = null;
    var catchUpError = null;
    var upcomingDays = [];
    var previewDay = null;
    var previewError = null;

    if (programme.start_date) {
      var scheduleResults = await Promise.allSettled([
        A.api.get("/api/programmes/" + encodeURIComponent(programmeId) + "/today"),
        A.api.get("/api/programmes/" + encodeURIComponent(programmeId) + "/catch-up")
      ]);
      if (scheduleResults[0].status === "fulfilled") today = scheduleResults[0].value;
      else todayError = scheduleResults[0].reason;
      if (scheduleResults[1].status === "fulfilled") catchUp = scheduleResults[1].value;
      else catchUpError = scheduleResults[1].reason;

      var upcomingStart = null;
      if (today && today.status === "active" && today.day_number) {
        upcomingStart = today.day_number + 1;
      } else if (today && today.status === "before_start") {
        upcomingStart = 1;
      }

      if (upcomingStart && upcomingStart <= TOTAL_DAYS) {
        var dayNumbers = [upcomingStart, upcomingStart + 1].filter(function (n) { return n <= TOTAL_DAYS; });
        var dayResults = await Promise.allSettled(dayNumbers.map(function (n) {
          return A.api.get("/api/programmes/" + encodeURIComponent(programmeId) + "/days/" + n);
        }));
        upcomingDays = dayResults
          .filter(function (result) { return result.status === "fulfilled"; })
          .map(function (result) { return result.value; });
      }
    } else {
      try {
        previewDay = await A.api.get("/api/programmes/" + encodeURIComponent(programmeId) + "/days/1");
      } catch (error) {
        previewError = error;
      }
    }

    renderDashboard({
      programme: programme,
      projects: projects,
      projectsError: projectsError,
      today: today,
      todayError: todayError,
      catchUp: catchUp,
      catchUpError: catchUpError,
      upcomingDays: upcomingDays,
      previewDay: previewDay,
      previewError: previewError
    });
  }

  async function loadDashboard() {
    A.setLoading(root, "Loading your dashboard…");
    try {
      var resources = await Promise.allSettled([
        A.api.get("/api/programmes"),
        A.api.get("/api/question-banks")
      ]);
      if (resources[0].status !== "fulfilled") throw resources[0].reason;
      var programmes = resources[0].value.programmes || [];
      var banks = resources[1].status === "fulfilled"
        ? (resources[1].value.question_banks || [])
        : [];

      var activeId = A.getActiveProgrammeId();
      var active = programmes.find(function (item) { return item.id === activeId; });
      if (!active) {
        A.setActiveProgrammeId("");
        if (subtitleEl) subtitleEl.textContent = programmes.length
          ? "Choose a curriculum below to begin." : "No curricula are assigned yet.";
        renderProgrammesList(programmes, banks);
        return;
      }
      await loadProgrammeDetail(active.id);
      var programmeCards = programmes.map(programmeCard).join("");
      var bankCards = (banks || []).map(function (bank) {
        return '<article class="resource-card"><p class="eyebrow">Question bank</p><h2>' + A.escapeHtml(bank.title) + '</h2><p>' + A.formatNumber(bank.question_count) + ' questions</p><a class="button button-primary" href="/question-banks/' + encodeURIComponent(bank.id) + '">Browse bank</a></article>';
      }).join("");

      root.insertAdjacentHTML("afterbegin",
        '<section class="page-heading"><div><p class="eyebrow">Your assigned curricula</p><h1>My dashboard</h1><p class="page-subtitle">Select a curriculum to view its schedule and progress.</p></div></section>' +
        (programmeCards ? '<div class="programme-grid">' + programmeCards + "</div>" : "") +
        (bankCards ? '<div class="resource-grid"><p class="eyebrow">Question banks</p>' + bankCards + "</div>" : "")
      );
    } catch (error) {
      root.innerHTML = A.errorStateHtml({
        title: "Dashboard could not be loaded",
        message: error && error.message ? error.message : "The curriculum API did not respond.",
        retry: true,
        backHref: "/settings",
        backLabel: "Open settings"
      });
    }
  }

  root.addEventListener("click", function (event) {
    var retry = event.target.closest ? event.target.closest("[data-retry]") : null;
    if (retry) {
      loadDashboard();
      return;
    }
    var cardLink = event.target.closest ? event.target.closest(".programme-card .btn-primary") : null;
    if (cardLink) {
      event.preventDefault();
      var card = event.target.closest ? event.target.closest(".programme-card") : null;
      if (card) {
        var programmeId = card.getAttribute("data-programme-id");
        if (programmeId) {
          A.setActiveProgrammeId(programmeId);
          window.location.reload();
        }
      }
      return;
    }
  });

  loadDashboard();
})();
