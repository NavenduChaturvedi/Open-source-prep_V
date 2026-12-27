(function () {
  "use strict";

  var A = window.Academy;
  var root = document.getElementById("settings-root");
  if (!A || !root) return;

  var state = {
    programme: null,
    startDate: null,
    health: null,
    saving: false,
    account: null,
    accountNotice: null,
    accountBlocked: false,
    accountEmail: "",
    accountBusy: false,
    sync: null,
    syncBusy: false,
    syncNotice: null
  };

  function plural(count, singular, pluralWord) {
    return count === 1 ? singular : (pluralWord || singular + "s");
  }

  function statusLabel(status) {
    if (status === "active") return "Active schedule";
    if (status === "before_start") return "Before start";
    if (status === "after_end") return "After schedule";
    return "Schedule";
  }

  function statusPillClass(status) {
    if (status === "active") return "status-pill--active";
    if (status === "before_start") return "status-pill--before";
    if (status === "after_end") return "status-pill--after";
    return "status-pill--neutral";
  }

  function renderScheduleInner(today, error) {
    var heading =
      '<h2 id="schedule-title">Current schedule</h2>' +
      "<p>Live summary from your saved start date and today's date.</p>";

    if (!state.startDate) {
      return (
        heading +
        '<div class="schedule-status-row"><span class="status-pill status-pill--neutral">Not scheduled</span></div>' +
        '<div style="margin-top:14px">' +
        A.emptyStateHtml({
          icon: "calendar",
          title: "No start date is set",
          message: "Choose a start date above to activate the 84-day schedule and see today's planned activities.",
          actionHtml: '<button type="button" class="btn btn-secondary btn-sm" id="focus-start-date">Choose a start date</button>'
        }) +
        "</div>"
      );
    }

    if (error) {
      return (
        heading +
        '<div class="schedule-status-row"><span class="status-pill status-pill--failed">Unavailable</span></div>' +
        '<div class="notice notice--warning" style="margin-top:13px"><div>Schedule could not be loaded: ' +
        A.escapeHtml(error.message || "request failed") +
        ' <button type="button" class="btn btn-secondary btn-sm" data-action="refresh-schedule" style="margin-left:8px">Retry</button></div></div>'
      );
    }

    if (!today) {
      return heading + A.emptyStateHtml({ icon: "calendar", title: "No schedule data", message: "Refresh the page to load the current schedule." });
    }

    var facts =
      '<div class="schedule-facts">' +
      '<div class="schedule-fact"><span>Start date</span><strong>' + A.escapeHtml(A.formatDateOnly(today.start_date)) + "</strong></div>" +
      '<div class="schedule-fact"><span>Today</span><strong>' + A.escapeHtml(A.formatDateOnly(today.date)) + "</strong></div>" +
      '<div class="schedule-fact"><span>Current position</span><strong>' +
      (today.status === "active" && today.day_number
        ? "Day " + today.day_number + " of 84"
        : today.status === "before_start"
          ? "Not started yet"
          : today.status === "after_end"
            ? "84-day window complete"
            : "—") +
      "</strong></div>" +
      '<div class="schedule-fact"><span>Projected finish</span><strong>' +
      A.escapeHtml(A.formatDateOnly(A.addDaysToDateString(today.start_date, 83), "short")) +
      "</strong></div>" +
      "</div>";

    var body = "";
    if (today.status === "before_start") {
      body =
        '<div class="schedule-day">' +
        '<div class="notice notice--info"><div><strong>Before the start date.</strong> Day 1 begins on ' +
        A.escapeHtml(A.formatDateOnly(today.start_date)) +
        ". You can preview Week 1 until the schedule starts.</div></div>" +
        '<div class="today-actions"><a class="btn btn-secondary btn-sm" href="/weeks/1">Preview Week 1</a></div>' +
        "</div>";
    } else if (today.status === "after_end") {
      body =
        '<div class="schedule-day">' +
        '<div class="notice notice--info"><div><strong>The 84-day schedule has ended.</strong> Your completed work and quiz attempts are still available to revisit.</div></div>' +
        '<div class="today-actions"><a class="btn btn-secondary btn-sm" href="/">Open dashboard</a><a class="btn btn-secondary btn-sm" href="/progress">Review progress</a></div>' +
        "</div>";
    } else if (today.status === "active" && today.day) {
      var day = today.day;
      var isReady = day.week_status === "ready";
      var progress = day.progress || { completed: 0, available: 0, percent: 0 };
      var activities = (day.activities || []).length
        ? '<div class="activity-list">' + day.activities.map(function (activity) {
            return A.activityRow(activity, { unavailableLabel: "Outline" });
          }).join("") + "</div>"
        : A.emptyStateHtml({ icon: "list", title: "No activities scheduled", message: "There are no activities planned for today." });
      body =
        (isReady
          ? ""
          : '<div class="notice notice--warning" style="margin-top:13px">This week is still an outline. Scheduled activities are not yet available.</div>') +
        '<div class="schedule-day">' +
        '<div class="chip-row" style="margin-bottom:8px">' +
        '<span class="chip chip--lesson">Week ' + day.week + "</span>" +
        '<span class="chip">Day ' + day.day + "</span>" +
        '<span class="chip">' + A.escapeHtml(A.formatMinutes(day.planned_minutes) || "") + " planned</span>" +
        "</div>" +
        "<h3>" + A.escapeHtml(day.title) + "</h3>" +
        "<p>" + A.escapeHtml(day.goal || "") + "</p>" +
        activities +
        (isReady
          ? '<div class="progress-wrap" style="margin-top:14px">' +
            "<div class=\"progress-row\"><span>Today's progress</span><strong>" +
            A.formatNumber(progress.completed) + " / " + A.formatNumber(progress.available) + " complete</strong></div>" +
            A.progressBar(progress.percent || 0, { thin: true, label: "Today's progress", variant: "sage" }) +
            "</div>"
          : "") +
        '<div class="today-actions">' +
        '<a class="btn btn-secondary btn-sm" href="/weeks/' + day.week + '">Open Week ' + day.week + "</a>" +
        '<a class="btn btn-secondary btn-sm" href="/">Dashboard</a>' +
        "</div>" +
        "</div>";
    } else {
      body = '<div class="notice notice--info" style="margin-top:13px">No day is scheduled for today\'s date.</div>';
    }

    return (
      heading +
      '<div class="schedule-status-row"><span class="status-pill ' + statusPillClass(today.status) + '">' +
      A.escapeHtml(statusLabel(today.status)) + "</span>" +
      '<span class="chip">' + A.escapeHtml(A.formatDateOnly(today.date)) + "</span></div>" +
      facts +
      body
    );
  }

  function renderScheduleError(error) {
    return renderScheduleInner(null, error);
  }

  async function refreshSchedule() {
    var card = document.getElementById("schedule-card");
    if (!card) return;
    if (!state.startDate) {
      card.innerHTML = renderScheduleInner(null, null);
      bindScheduleEmptyAction();
      return;
    }
    card.innerHTML = A.loadingHtml("Loading schedule…");
    try {
      var today = await A.api.get("/api/today");
      card.innerHTML = renderScheduleInner(today, null);
    } catch (error) {
      card.innerHTML = renderScheduleError(error);
    }
  }

  function bindScheduleEmptyAction() {
    var focusButton = document.getElementById("focus-start-date");
    if (focusButton) {
      focusButton.addEventListener("click", function () {
        var input = document.getElementById("start-date-input");
        if (input) input.focus();
      });
    }
  }

  function renderInfoCard(programme, health) {
    var weeks = programme.weeks || [];
    var readyWeeks = weeks.filter(function (week) { return week.status === "ready"; }).length;
    var outlineWeeks = weeks.length - readyWeeks;
    var apiHealthy = health && health.status === "ok";

    return (
      '<section class="card info-card" aria-labelledby="app-info-title">' +
      '<h2 id="app-info-title">Application information</h2>' +
      "<p>" + A.escapeHtml(programme.description || "") + "</p>" +
      '<ul class="info-list">' +
      "<li><span>Programme</span><strong>" + A.escapeHtml(programme.title) + "</strong></li>" +
      "<li><span>Format</span><strong>" + A.formatNumber(programme.total_weeks) + " weeks · " + A.formatNumber(programme.days_per_week) + " days per week</strong></li>" +
      "<li><span>Daily study target</span><strong>" + A.escapeHtml(A.formatMinutes(programme.daily_minutes)) + "</strong></li>" +
      "<li><span>Ready weeks</span><strong>" + A.formatNumber(readyWeeks) + " of " + A.formatNumber(weeks.length) + "</strong></li>" +
      "<li><span>Outline weeks</span><strong>" + A.formatNumber(outlineWeeks) + "</strong></li>" +
      "<li><span>API health</span><strong>" + (apiHealthy ? "OK" : "Unavailable") + "</strong></li>" +
      "<li><span>Storage</span><strong>Local SQLite on this device</strong></li>" +
      "</ul>" +
      '<div class="notice notice--info local-note">This workspace is local-first: learning, schedules, notes and progress stay in local files and SQLite. Optional account sign-in keeps tokens only in process memory and Windows Credential Manager. Only allowlisted events for programmes you explicitly mark as shared are uploaded by background sync.</div>' +
      "</section>"
    );
  }

  function renderAccountNotice(session) {
    var notice = state.accountNotice;
    if (!notice && session && session.error && session.error.message) {
      var code = session.error.code || "";
      var type = code === "credential_storage_unavailable" || code === "session_storage_unavailable" || code === "auth_not_configured" ? "error" : "warning";
      notice = { type: type, text: session.error.message };
    }
    if (!notice) return "";
    var kind = notice.type === "error" ? "error" : notice.type === "success" ? "success" : "warning";
    return (
      '<div class="notice notice--' + kind + '" data-account-notice role="' + (kind === "error" ? "alert" : "status") + '" style="margin-top:12px">' +
      "<div>" + A.escapeHtml(notice.text) + "</div></div>"
    );
  }

  function syncStatusLabel(status) {
    var labels = {
      idle: "Up to date",
      pending: "Pending upload",
      syncing: "Syncing…",
      offline: "Offline — will retry",
      auth_required: "Sign in required",
      permission_required: "Permission required",
      blocked: "Sharing not active",
      error: "Needs attention",
      disabled: "Automatic sync disabled"
    };
    return labels[status] || "Unknown";
  }

  function renderSyncSection() {
    var sync = state.sync;
    var heading = '<div class="account-section" id="sync-section"><h3>Sync status</h3>';
    if (!sync) {
      return heading + '<p class="form-hint">Sync status is not available yet.</p></div>';
    }
    var pendingCount = Number(sync.pending || 0);
    var blockedCount = Number(sync.blocked || 0);
    var failedCount = Number(sync.failed || 0);
    var lastSync = sync.last_sync_at ? A.formatDateTime(sync.last_sync_at) : "Never";
    var errorCode = sync.last_error && sync.last_error.code ? " (" + sync.last_error.code + ")" : "";
    var errorText = sync.last_error && sync.last_error.message
      ? '<div class="notice notice--warning" role="status" style="margin-top:10px"><div>' +
        A.escapeHtml(sync.last_error.message) + A.escapeHtml(errorCode) + "</div></div>"
      : "";
    var noticeHtml = "";
    if (state.syncNotice) {
      var kind = state.syncNotice.type === "error" ? "error" : state.syncNotice.type === "success" ? "success" : "warning";
      noticeHtml =
        '<div class="notice notice--' + kind + '" role="' + (kind === "error" ? "alert" : "status") + '" style="margin-top:10px"><div>' +
        A.escapeHtml(state.syncNotice.text) + "</div></div>";
    }
    var disabledAttr = state.syncBusy || !sync.enabled ? " disabled" : "";
    var buttonLabel = state.syncBusy
      ? '<span class="spinner" aria-hidden="true"></span><span>Syncing…</span>'
      : "Sync now";
    return (
      heading +
      '<ul class="info-list">' +
      "<li><span>Status</span><strong>" + A.escapeHtml(syncStatusLabel(sync.state)) + "</strong></li>" +
      "<li><span>Pending events</span><strong>" + A.formatNumber(pendingCount) + "</strong></li>" +
      (blockedCount > 0
        ? "<li><span>Blocked events</span><strong>" + A.formatNumber(blockedCount) + "</strong></li>"
        : "") +
      (failedCount > 0
        ? "<li><span>Failed events</span><strong>" + A.formatNumber(failedCount) + "</strong></li>"
        : "") +
      "<li><span>Last successful sync</span><strong>" + A.escapeHtml(lastSync) + "</strong></li>" +
      "</ul>" +
      errorText +
      noticeHtml +
      '<div class="form-actions" style="margin-top:12px">' +
      '<button type="button" class="btn btn-secondary" id="sync-now"' + disabledAttr + ">" + buttonLabel + "</button>" +
      "</div>" +
      '<p class="form-hint" style="margin-top:8px">Only events for programmes marked shared are uploaded. Pending events stay on this device until the cloud confirms receipt.</p>' +
      "</div>"
    );
  }

  function renderAccountInner(session) {
    session = session || { configured: false, signed_in: false, account: null, device: null, error: null };
    var heading =
      '<h2 id="account-title">Account &amp; sync</h2>' +
      "<p>Sign in with the academy account provisioned for you. Passwords go only to the local Flask server; access tokens stay in server memory and the refresh token stays in Windows Credential Manager, never in this browser or SQLite.</p>";

    var noticeHtml = renderAccountNotice(session);
    if (!session.signed_in) {
      var errorCode = session.error && session.error.code ? session.error.code : "";
      var blocked =
        state.accountBlocked ||
        session.configured === false ||
        errorCode === "credential_storage_unavailable" ||
        errorCode === "session_storage_unavailable" ||
        errorCode === "auth_not_configured";
      var disabledAttr = blocked ? " disabled" : "";
      return (
        heading +
        noticeHtml +
        '<form class="settings-form" id="account-login-form" novalidate>' +
        '<div class="form-field">' +
        '<label for="account-email">Email</label>' +
        '<input class="form-control" type="email" id="account-email" name="email" autocomplete="username" maxlength="320" required value="' +
        A.escapeHtml(state.accountEmail || "") + '"' + disabledAttr + ">" +
        "</div>" +
        '<div class="form-field" style="margin-top:12px">' +
        '<label for="account-password">Password</label>' +
        '<input class="form-control" type="password" id="account-password" name="password" autocomplete="current-password" maxlength="1024" required' + disabledAttr + ">" +
        '<p class="form-hint">Accounts are manually provisioned by the operator; public signup is disabled. Your password is never saved.</p>' +
        "</div>" +
        '<div class="form-actions">' +
        '<button type="submit" class="btn btn-primary" id="account-login-submit"' + disabledAttr + ">Sign in</button>" +
        "</div>" +
        '<p class="inline-message" id="account-login-message" role="status" aria-live="polite" hidden></p>' +
        "</form>" +
        '<div class="notice notice--info" style="margin-top:14px"><div>Local learning, schedules, quizzes and progress work fully without signing in.</div></div>'
      );
    }

    var account = session.account || {};
    var device = session.device;
    var deviceHtml = "";
    if (device) {
      var roleText = device.is_primary === true
        ? "Primary device"
        : device.is_primary === false
          ? "Registered (not primary)"
          : "Registration pending";
      deviceHtml =
        '<div class="account-section">' +
        "<h3>This device</h3>" +
        '<ul class="info-list">' +
        "<li><span>Name</span><strong>" + A.escapeHtml(device.name || "Unknown device") + "</strong></li>" +
        "<li><span>Platform</span><strong>" + A.escapeHtml(device.platform || "") + "</strong></li>" +
        "<li><span>Device status</span><strong>" + A.escapeHtml(roleText) + "</strong></li>" +
        "</ul>" +
        "</div>";
    }

    return (
      heading +
      noticeHtml +
      '<ul class="info-list">' +
      "<li><span>Email</span><strong>" + A.escapeHtml(account.email || "Not available") + "</strong></li>" +
      "<li><span>Display name</span><strong>" + A.escapeHtml(account.display_name || "") + "</strong></li>" +
      "<li><span>Timezone</span><strong>" + A.escapeHtml(account.timezone || "") + "</strong></li>" +
      "<li><span>Daily goal</span><strong>" + A.escapeHtml(A.formatMinutes(account.daily_goal_minutes) || (A.formatNumber(account.daily_goal_minutes) + " min")) + "</strong></li>" +
      "<li><span>Workspace</span><strong>This database is bound to this account</strong></li>" +
      "</ul>" +
      deviceHtml +
      '<form class="settings-form" id="account-profile-form" novalidate>' +
      '<div class="form-field">' +
      '<label for="account-display-name">Display name</label>' +
      '<input class="form-control" type="text" id="account-display-name" name="display_name" maxlength="60" required value="' +
      A.escapeHtml(account.display_name || "") + '">' +
      "</div>" +
      '<div class="form-field" style="margin-top:12px">' +
      '<label for="account-timezone">Timezone</label>' +
      '<input class="form-control" type="text" id="account-timezone" name="timezone" maxlength="64" required value="' +
      A.escapeHtml(account.timezone || "Asia/Kolkata") + '">' +
      '<p class="form-hint">IANA timezone name, for example Asia/Kolkata. Used for future shared daily and weekly summaries.</p>' +
      "</div>" +
      '<div class="form-field" style="margin-top:12px">' +
      '<label for="account-daily-goal">Daily goal (estimated minutes)</label>' +
      '<input class="form-control" type="number" id="account-daily-goal" name="daily_goal_minutes" min="1" max="1440" step="1" required value="' +
      A.escapeHtml(String(account.daily_goal_minutes == null ? 90 : account.daily_goal_minutes)) + '">' +
      "</div>" +
      '<div class="form-actions">' +
      '<button type="submit" class="btn btn-primary" id="account-profile-submit">Save profile</button>' +
      '<button type="button" class="btn btn-secondary" id="account-signout">Sign out</button>' +
      "</div>" +
      '<p class="inline-message" id="account-profile-message" role="status" aria-live="polite" hidden></p>' +
      "</form>" +
      renderSyncSection() +
      '<div class="notice notice--info" style="margin-top:14px"><div>Events for programmes you explicitly mark as shared sync outbound to an active connected partner when online. Notes, lesson content and quiz answers never leave this device. <a href="/shared">Open the read-only shared dashboard</a>.</div></div>'
    );
  }

  function setAccountInlineMessage(id, text, type) {
    var element = document.getElementById(id);
    if (!element) return;
    element.className = "inline-message " + (type === "error" ? "inline-message--error" : "inline-message--success");
    element.textContent = text;
    element.hidden = false;
  }

  function renderAccountCard() {
    var card = document.getElementById("account-card");
    if (!card) return;
    card.innerHTML = renderAccountInner(state.account);
    bindAccountSection();
  }

  async function reloadSyncStatus() {
    try {
      var syncData = await A.api.get("/api/sync/status");
      state.sync = syncData;
    } catch (_error) {
      // Keep the last known status; local learning is unaffected.
    }
  }

  function scheduleSyncRefresh() {
    var attempts = 0;
    function poll() {
      if (attempts >= 3) return;
      attempts += 1;
      window.setTimeout(async function () {
        await reloadSyncStatus();
        renderAccountCard();
        if (state.sync && state.sync.running) poll();
      }, 1200);
    }
    poll();
  }

  async function reloadAccountSession(fallbackMessage) {
    try {
      var session = await A.api.get("/api/account/session");
      state.account = session;
      if (session.error && (session.error.code === "credential_storage_unavailable" || session.error.code === "session_storage_unavailable" || session.error.code === "auth_not_configured")) {
        state.accountBlocked = true;
      }
      if (fallbackMessage) state.accountNotice = { type: "error", text: fallbackMessage };
    } catch (error) {
      if (fallbackMessage) state.accountNotice = { type: "error", text: fallbackMessage };
    }
  }

  function bindAccountSection() {
    var loginForm = document.getElementById("account-login-form");
    if (loginForm) {
      loginForm.addEventListener("submit", async function (event) {
        event.preventDefault();
        if (state.accountBusy) return;
        var emailInput = document.getElementById("account-email");
        var passwordInput = document.getElementById("account-password");
        var submit = document.getElementById("account-login-submit");
        var message = document.getElementById("account-login-message");
        if (message) message.hidden = true;
        var email = emailInput ? emailInput.value.trim() : "";
        var password = passwordInput ? passwordInput.value : "";
        if (!email) {
          setAccountInlineMessage("account-login-message", "Enter your account email.", "error");
          if (emailInput) emailInput.focus();
          return;
        }
        if (!password) {
          setAccountInlineMessage("account-login-message", "Enter your account password.", "error");
          if (passwordInput) passwordInput.focus();
          return;
        }
        state.accountBusy = true;
        state.accountNotice = null;
        if (submit) {
          submit.disabled = true;
          submit.innerHTML = '<span class="spinner" aria-hidden="true"></span><span>Signing in…</span>';
        }
        if (emailInput) emailInput.disabled = true;
        if (passwordInput) passwordInput.disabled = true;
        try {
          var result = await A.api.post("/api/account/login", { email: email, password: password });
          state.account = result;
          state.accountEmail = "";
          state.accountBlocked = false;
          state.accountNotice = { type: "success", text: "Signed in and this device is registered." };
          await reloadSyncStatus();
          state.accountBusy = false;
          renderAccountCard();
          A.showToast("Signed in.", "success");
        } catch (error) {
          state.accountBusy = false;
          var failure = error && error.message ? error.message : "Sign-in failed.";
          var code = error && error.code ? error.code : "";
          if (passwordInput) passwordInput.value = "";
          if (code === "credential_storage_unavailable" || code === "session_storage_unavailable" || code === "auth_not_configured") {
            state.accountBlocked = true;
            state.accountEmail = email;
            state.accountNotice = { type: "error", text: failure };
            if (!state.account) {
              state.account = { configured: code !== "auth_not_configured", signed_in: false, account: null, device: null, error: { code: code, message: failure } };
            }
            renderAccountCard();
          } else {
            setAccountInlineMessage("account-login-message", failure, "error");
            if (emailInput) emailInput.disabled = false;
            if (passwordInput) passwordInput.disabled = false;
            if (submit) {
              submit.disabled = false;
              submit.innerHTML = "Sign in";
            }
            if (passwordInput) passwordInput.focus();
          }
        }
      });
    }

    var signoutButton = document.getElementById("account-signout");
    if (signoutButton) {
      signoutButton.addEventListener("click", async function () {
        if (state.accountBusy) return;
        state.accountBusy = true;
        state.accountNotice = null;
        signoutButton.disabled = true;
        signoutButton.innerHTML = '<span class="spinner" aria-hidden="true"></span><span>Signing out…</span>';
        try {
          var result = await A.api.post("/api/account/logout");
          state.account = result;
          state.accountEmail = "";
          state.accountBlocked = false;
          state.sync = null;
          state.syncNotice = null;
          state.syncBusy = false;
          state.accountNotice = result && result.error
            ? { type: "warning", text: result.error.message }
            : { type: "success", text: "Signed out. The saved refresh token was removed from secure storage." };
          state.accountBusy = false;
          renderAccountCard();
          A.showToast("Signed out.", "success");
        } catch (error) {
          state.accountBusy = false;
          state.accountNotice = { type: "error", text: error && error.message ? error.message : "Sign-out failed." };
          renderAccountCard();
        }
      });
    }

    var syncButton = document.getElementById("sync-now");
    if (syncButton) {
      syncButton.addEventListener("click", async function () {
        if (state.syncBusy) return;
        state.syncBusy = true;
        state.syncNotice = null;
        renderAccountCard();
        try {
          var result = await A.api.post("/api/sync/now");
          state.sync = result.status || state.sync;
          state.syncBusy = false;
          if (result.accepted) {
            state.syncNotice = {
              type: "success",
              text: result.mode === "queued"
                ? "Sync requested. Pending events will upload when the cloud workspace is reachable."
                : "Sync pass completed. Check the counts above for the result."
            };
            A.showToast("Sync requested.", "success");
            if (result.mode === "queued") scheduleSyncRefresh();
          } else {
            state.syncNotice = {
              type: "warning",
              text: "Automatic sync is disabled in this workspace."
            };
          }
          renderAccountCard();
        } catch (error) {
          state.syncBusy = false;
          await reloadSyncStatus();
          state.syncNotice = {
            type: "error",
            text: error && error.message ? error.message : "Sync could not be requested."
          };
          renderAccountCard();
        }
      });
    }

    var profileForm = document.getElementById("account-profile-form");
    if (profileForm) {
      profileForm.addEventListener("submit", async function (event) {
        event.preventDefault();
        if (state.accountBusy) return;
        var nameInput = document.getElementById("account-display-name");
        var timezoneInput = document.getElementById("account-timezone");
        var goalInput = document.getElementById("account-daily-goal");
        var submit = document.getElementById("account-profile-submit");
        var message = document.getElementById("account-profile-message");
        if (message) message.hidden = true;
        var rawGoal = goalInput ? goalInput.value.trim() : "";
        var goalValue = /^\d+$/.test(rawGoal) ? Number(rawGoal) : rawGoal;
        var payload = {
          display_name: nameInput ? nameInput.value.trim() : "",
          timezone: timezoneInput ? timezoneInput.value.trim() : "",
          daily_goal_minutes: goalValue
        };
        state.accountBusy = true;
        state.accountNotice = null;
        if (submit) {
          submit.disabled = true;
          submit.innerHTML = '<span class="spinner" aria-hidden="true"></span><span>Saving…</span>';
        }
        try {
          var result = await A.api.patch("/api/account/profile", payload);
          state.account = result;
          state.accountNotice = { type: "success", text: "Profile saved." };
          state.accountBusy = false;
          renderAccountCard();
          A.showToast("Profile saved.", "success");
        } catch (error) {
          state.accountBusy = false;
          var failure = error && error.message ? error.message : "The profile could not be saved.";
          var code = error && error.code ? error.code : "";
          if (code === "sign_in_required" || code === "not_signed_in" || code === "csrf_failed") {
            if (code === "csrf_failed") A.setCsrfToken(null);
            await reloadAccountSession(failure);
            renderAccountCard();
          } else {
            setAccountInlineMessage("account-profile-message", failure, "error");
            if (submit) {
              submit.disabled = false;
              submit.innerHTML = "Save profile";
            }
          }
        }
      });
    }
  }

  function renderPage(programme, startDate, health) {
    if (!programme) {
      root.innerHTML =
        '<div class="settings-grid"><div class="settings-column">' +
        '<section class="card form-card" aria-labelledby="no-curriculum-title"><h2 id="no-curriculum-title">No curriculum assigned</h2><p>This workspace has no personal programme or start date yet. Question-bank resources are available separately.</p></section>' +
        '</div><div class="settings-column"><section class="card form-card account-card" id="account-card" aria-labelledby="account-title">' + renderAccountInner(state.account) + '</section></div></div>';
      bindAccountSection();
      return;
    }
    var readyWeeks = (programme.weeks || []).filter(function (week) { return week.status === "ready"; }).length;
    var totalWeeks = (programme.weeks || []).length;

    root.innerHTML =
      '<div class="settings-grid">' +
      '<div class="settings-column">' +
      '<section class="card form-card" aria-labelledby="start-date-title">' +
      '<h2 id="start-date-title">Programme start date</h2>' +
      "<p>Set the day your 84-day schedule begins. You can change it at any time without losing completed activities or quiz attempts.</p>" +
      '<form class="settings-form" id="start-date-form" novalidate>' +
      '<div class="form-field">' +
      '<label for="start-date-input">Start date</label>' +
      '<input class="form-control" type="date" id="start-date-input" name="start_date" required value="' +
      A.escapeHtml(startDate || "") +
      '" aria-describedby="start-date-hint start-date-message">' +
      '<p class="form-hint" id="start-date-hint">Changing the start date only shifts the schedule. Completed activities and quiz attempts are kept.</p>' +
      "</div>" +
      '<div class="form-actions">' +
      '<button type="submit" class="btn btn-primary" id="start-date-submit">Save start date</button>' +
      '<span class="chip" id="start-date-current-chip">' + (startDate ? "Current: " + A.escapeHtml(A.formatDateOnly(startDate, "short")) : "Not set") + "</span>" +
      "</div>" +
      '<p class="inline-message" id="start-date-message" role="status" aria-live="polite" hidden></p>' +
      "</form>" +
      "</section>" +
      '<section class="card schedule-card" id="schedule-card" aria-labelledby="schedule-title">' +
      A.loadingHtml("Loading schedule…") +
      "</section>" +
      "</div>" +
      '<div class="settings-column">' +
      '<section class="card form-card account-card" id="account-card" aria-labelledby="account-title">' +
      renderAccountInner(state.account) +
      "</section>" +
      renderInfoCard(programme, health) +
      "</div>" +
      "</div>";

    bindAccountSection();
    var form = document.getElementById("start-date-form");
    var input = document.getElementById("start-date-input");
    var submit = document.getElementById("start-date-submit");
    var messageEl = document.getElementById("start-date-message");

    function showMessage(text, type) {
      if (!messageEl) return;
      messageEl.className = "inline-message " + (type === "error" ? "inline-message--error" : "inline-message--success");
      messageEl.textContent = text;
      messageEl.hidden = false;
    }

    function clearMessage() {
      if (!messageEl) return;
      messageEl.hidden = true;
      messageEl.textContent = "";
    }

    if (form) {
      form.addEventListener("submit", async function (event) {
        event.preventDefault();
        if (state.saving) return;
        clearMessage();

        var value = input ? input.value.trim() : "";
        if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) {
          showMessage("Choose a valid start date before saving.", "error");
          if (input) input.focus();
          return;
        }

        state.saving = true;
        if (submit) {
          submit.disabled = true;
          submit.innerHTML = '<span class="spinner" aria-hidden="true"></span><span>Saving…</span>';
        }
        if (input) input.disabled = true;

        try {
          var result = await A.api.put("/api/settings/start-date", { start_date: value });
          state.startDate = result.start_date;
          state.programme.start_date = result.start_date;
          if (input) input.value = result.start_date;
          var currentChip = document.getElementById("start-date-current-chip");
          if (currentChip) currentChip.textContent = "Current: " + A.formatDateOnly(result.start_date, "short");
          showMessage("Start date saved. Your completed activities and quiz attempts were not changed.", "success");
          A.showToast("Start date saved. Your progress was preserved.", "success");
          state.saving = false;
          if (submit) {
            submit.disabled = false;
            submit.innerHTML = "Save start date";
          }
          if (input) input.disabled = false;
          await refreshSchedule();
        } catch (error) {
          var failure = error && error.message ? error.message : "The start date could not be saved.";
          showMessage(failure, "error");
          A.showToast(failure, "error");
        } finally {
          state.saving = false;
          if (submit) {
            submit.disabled = false;
            submit.innerHTML = "Save start date";
          }
          if (input) input.disabled = false;
        }
      });
    }

    if (!startDate) {
      var scheduleCard = document.getElementById("schedule-card");
      if (scheduleCard) {
        scheduleCard.innerHTML = renderScheduleInner(null, null);
        bindScheduleEmptyAction();
      }
    } else {
      refreshSchedule();
    }
  }

  async function loadSettings() {
    A.setLoading(root, "Loading settings…");
    try {
      var results = await Promise.allSettled([
        A.api.get("/api/programmes"),
        A.api.get("/api/settings/start-date"),
        A.api.get("/api/health"),
        A.api.get("/api/account/session"),
        A.api.get("/api/sync/status")
      ]);
      if (results[0].status !== "fulfilled") throw results[0].reason;

      var programmes = results[0].value.programmes || [];
      var programme = programmes.length ? programmes[0] : null;
      var startDate = null;
      if (results[1].status === "fulfilled") {
        startDate = results[1].value.start_date || null;
      }
      var health = results[2].status === "fulfilled" ? results[2].value : null;
      var syncStatus = results[4].status === "fulfilled" ? results[4].value : null;
      var accountSession;
      if (results[3].status === "fulfilled") {
        accountSession = results[3].value;
      } else {
        var accountError = results[3].reason;
        accountSession = {
          configured: false,
          signed_in: false,
          account: null,
          device: null,
          error: {
            code: "local_error",
            message: accountError && accountError.message ? accountError.message : "Account status could not be loaded. Local learning is unaffected."
          }
        };
      }
      if (accountSession && accountSession.error) {
        var accountCode = accountSession.error.code || "";
        if (accountCode === "credential_storage_unavailable" || accountCode === "session_storage_unavailable" || accountCode === "auth_not_configured") {
          state.accountBlocked = true;
        }
      }

      state.programme = programme;
      state.startDate = startDate;
      state.health = health;
      state.account = accountSession;
      state.accountNotice = null;
      state.sync = syncStatus;
      state.syncNotice = null;
      state.syncBusy = false;
      state.saving = false;
      renderPage(programme, startDate, health);
    } catch (error) {
      root.innerHTML = A.errorStateHtml({
        title: "Settings could not be loaded",
        message: error && error.message ? error.message : "The settings data could not be loaded.",
        retry: true,
        backHref: "/",
        backLabel: "Back to dashboard"
      });
    }
  }

  root.addEventListener("click", function (event) {
    if (!event.target.closest) return;
    var refresh = event.target.closest('[data-action="refresh-schedule"]');
    if (refresh) {
      refreshSchedule();
      return;
    }
    var retry = event.target.closest("[data-retry]");
    if (retry) loadSettings();
  });

  loadSettings();
})();
