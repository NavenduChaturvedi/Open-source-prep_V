/* Shared browser helpers for LUMORA.
   All learner state is loaded from the existing local JSON API. */
(function (global) {
  "use strict";

  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function ApiError(message, status, code, cause) {
    this.name = "ApiError";
    this.message = message;
    this.status = status || 0;
    this.code = code || "request_failed";
    this.cause = cause;
  }
  ApiError.prototype = Object.create(Error.prototype);
  ApiError.prototype.constructor = ApiError;

  var ACTIVE_PROGRAMME_KEY = "academy.activeProgramme";
  var csrfToken = null;
  var redirectingToSignIn = false;

  // Both the dashboard and the sign-in form can be served at "/".
  function isSignInPage() {
    return !!document.getElementById("signin-form");
  }

  function setCsrfToken(token) {
    csrfToken = token && String(token) ? String(token) : null;
  }

  function isGlobalApiPath(path) {
    return (
      path.indexOf("/api/admin/") === 0 ||
      path.indexOf("/api/internal/") === 0 ||
      path === "/api/question-banks" ||
      path.indexOf("/api/question-banks/") === 0 ||
      path.indexOf("/api/question-banks?") === 0 ||
      path === "/api/account" ||
      path.indexOf("/api/account/") === 0 ||
      path === "/api/sync" ||
      path.indexOf("/api/sync/") === 0 ||
      path === "/api/shared" ||
      path.indexOf("/api/shared/") === 0
    );
  }

  function isProtectedMutation(method, path) {
    var verb = String(method || "GET").toUpperCase();
    if (verb === "GET" || verb === "HEAD" || verb === "OPTIONS") return false;
    return (
      path.endsWith("/visibility") ||
      path.indexOf("/api/account/") === 0 ||
      path === "/api/account" ||
      path.indexOf("/api/sync/") === 0 ||
      path === "/api/sync" ||
      path.indexOf("/api/shared/") === 0 ||
      path === "/api/shared"
    );
  }

  async function ensureCsrfToken() {
    if (csrfToken) return csrfToken;
    var data = await request("/api/account/session", { method: "GET" });
    if (data && typeof data.csrf_token === "string" && data.csrf_token) {
      setCsrfToken(data.csrf_token);
    }
    return csrfToken;
  }

  // Keep writes tied to the curriculum rendered in this tab even if
  // another tab changes the persisted choice before the next navigation.
  var activeProgrammeId = "";
  try {
    activeProgrammeId = (global.localStorage.getItem(ACTIVE_PROGRAMME_KEY) || "").trim();
  } catch (_error) {
    // No stored selection.
  }

  function getActiveProgrammeId() {
    return activeProgrammeId;
  }

  function setActiveProgrammeId(programmeId) {
    activeProgrammeId = String(programmeId || "").trim();
    try {
      global.localStorage.setItem(ACTIVE_PROGRAMME_KEY, activeProgrammeId);
    } catch (_error) {
      return;
    }
  }

  function scopedApiPath(path) {
    if (typeof path !== "string" || path.indexOf("/api/") !== 0) return path;
    if (
      path === "/api/health" ||
      isGlobalApiPath(path) ||
      path === "/api/programmes" ||
      path.indexOf("/api/programmes/") === 0 ||
      path.indexOf("/api/programmes?") === 0
    ) {
      return path;
    }
    var active = getActiveProgrammeId();
    if (!active) {
      throw new ApiError("Select a curriculum on the dashboard.", 400, "programme_selection_required");
    }
    return "/api/programmes/" + encodeURIComponent(active) + path.slice(4);
  }

  async function request(path, options) {
    var opts = Object.assign({ method: "GET" }, options || {});
    var headers = Object.assign({ Accept: "application/json" }, opts.headers || {});
    var body = opts.body;
    if (body !== undefined && body !== null && typeof body !== "string") {
      headers["Content-Type"] = "application/json";
      body = JSON.stringify(body);
    }

    if (isProtectedMutation(opts.method, path)) {
      var csrf = await ensureCsrfToken();
      if (csrf) headers["X-CSRF-Token"] = csrf;
    }

    var url = scopedApiPath(path);
    var response;
    try {
      response = await fetch(url, Object.assign({}, opts, { credentials: "same-origin", headers: headers, body: body }));
    } catch (cause) {
      throw new ApiError(
        "Unable to reach the local server. Make sure the app is still running and try again.",
        0,
        "network_error",
        cause
      );
    }

    var text = "";
    try {
      text = await response.text();
    } catch (_error) {
      text = "";
    }
    var data = null;
    if (text) {
      try {
        data = JSON.parse(text);
      } catch (_error) {
        data = null;
      }
    }

    if (!response.ok) {
      var error = data && data.error ? data.error : {};
      if (error.code === "csrf_failed") setCsrfToken(null);
      if (error.code === "sign_in_required" && !isSignInPage() && !redirectingToSignIn) {
        redirectingToSignIn = true;
        global.location.assign("/");
      }
      throw new ApiError(
        error.message || "The request could not be completed (HTTP " + response.status + ").",
        response.status,
        error.code || "request_failed"
      );
    }
    if (data === null) {
      throw new ApiError("The server returned an unexpected response.", response.status, "invalid_response");
    }
    if (data && typeof data.csrf_token === "string" && data.csrf_token) {
      setCsrfToken(data.csrf_token);
    }
    if (path === "/api/question-banks") {
      var sidebar = document.getElementById("sidebar");
      var banksLink = sidebar && sidebar.querySelector('a[href="/question-banks"]');
      if (banksLink) banksLink.hidden = !(data.question_banks || []).length;
    }
    return data;
  }

  var programmeListRequest;
  var api = {
    request: request,
    get: function (path) {
      if (path === "/api/programmes") {
        if (!programmeListRequest) {
          programmeListRequest = request(path, { method: "GET" }).finally(function () {
            programmeListRequest = null;
          });
        }
        return programmeListRequest;
      }
      return request(path, { method: "GET" });
    },
    post: function (path, body, options) {
      return request(path, Object.assign({}, options || {}, { method: "POST", body: body }));
    },
    put: function (path, body, options) {
      return request(path, Object.assign({}, options || {}, { method: "PUT", body: body }));
    },
    patch: function (path, body, options) {
      return request(path, Object.assign({}, options || {}, { method: "PATCH", body: body }));
    },
    del: function (path, options) {
      return request(path, Object.assign({}, options || {}, { method: "DELETE" }));
    }
  };

  var ICONS = {
    check: '<path d="m5 12.5 4.2 4L19 7"/>',
    checkCircle: '<circle cx="12" cy="12" r="8.5"/><path d="m8.5 12 2.4 2.4 4.6-5"/>',
    clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    arrowRight: '<path d="M5 12h14m-5-5 5 5-5 5"/>',
    arrowUpRight: '<path d="M7 17 17 7M8 7h9v9"/>',
    lock: '<rect x="5" y="10" width="14" height="10" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
    book: '<path d="M5 4.5h9a3 3 0 0 1 3 3V20H8a3 3 0 0 1-3-3V4.5Zm0 12.5a3 3 0 0 1 3-3h9"/>',
    calendar: '<rect x="4" y="5.5" width="16" height="15" rx="2"/><path d="M8 3.5v4M16 3.5v4M4 10h16"/>',
    chart: '<path d="M5 19V9m7 10V5m7 14v-7M3.5 19.5h17"/>',
    layers: '<path d="m12 4 8 4-8 4-8-4 8-4Zm-8 8 8 4 8-4M4 16l8 4 8-4"/>',
    target: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r="1"/>',
    folder: '<path d="M4 7.5a2 2 0 0 1 2-2h4l2 2h6a2 2 0 0 1 2 2v8.5a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7.5Z"/>',
    list: '<path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1"/><circle cx="4.5" cy="12" r="1"/><circle cx="4.5" cy="18" r="1"/>',
    alert: '<path d="M12 4.5 21 20H3L12 4.5Z"/><path d="M12 10v4.5M12 17.2v.3"/>',
    refresh: '<path d="M20 11a8 8 0 0 0-14.5-4L4 9"/><path d="M4 4v5h5"/><path d="M4 13a8 8 0 0 0 14.5 4L20 15"/><path d="M20 20v-5h-5"/>',
    inbox: '<path d="M4 13h4l1.5 3h5L16 13h4"/><path d="M5.5 5h13L20 13v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1v-5l1.5-8Z"/>',
    flag: '<path d="M5 21V4m0 1h12l-2.5 4L17 13H5"/>',
    copy: '<rect x="8" y="8" width="11" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h2"/>',
    spark: '<path d="m12 4 1.6 4.4L18 10l-4.4 1.6L12 16l-1.6-4.4L6 10l4.4-1.6L12 4Zm6 10 .8 2.2L21 17l-2.2.8L18 20l-.8-2.2L15 17l2.2-.8L18 14Z"/>'
  };

  function icon(name, extraClass) {
    var content = ICONS[name] || ICONS.check;
    return (
      '<svg class="icon' +
      (extraClass ? " " + extraClass : "") +
      '" viewBox="0 0 24 24" aria-hidden="true">' +
      content +
      "</svg>"
    );
  }

  function clampPercent(value) {
    var number = Number(value);
    if (!isFinite(number)) return 0;
    return Math.max(0, Math.min(100, number));
  }

  function progressBar(percent, options) {
    var opts = options || {};
    var value = clampPercent(percent);
    var classes = "progress-bar";
    if (opts.thin) classes += " progress-bar--thin";
    if (opts.variant) classes += " progress-bar--" + opts.variant;
    var label = opts.label || "Progress";
    return (
      '<div class="' +
      classes +
      '" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' +
      Math.round(value) +
      '" aria-label="' +
      escapeHtml(label) +
      '"><span style="width:' +
      value +
      '%"></span></div>'
    );
  }

  function formatNumber(value) {
    var number = Number(value);
    if (!isFinite(number)) return "0";
    return number.toLocaleString("en-GB");
  }

  function formatMinutes(minutes) {
    var number = Number(minutes);
    if (!isFinite(number) || number <= 0) return "";
    if (number < 60) return number + " min";
    var hours = Math.floor(number / 60);
    var remainder = number % 60;
    return hours + " hr" + (remainder ? " " + remainder + " min" : "");
  }

  function parseDateOnly(value) {
    var match = String(value || "").match(/^(\d{4})-(\d{2})-(\d{2})$/);
    if (!match) return null;
    var parsed = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]), 12, 0, 0);
    return isNaN(parsed.getTime()) ? null : parsed;
  }

  function formatDateOnly(value, style) {
    var date = parseDateOnly(value);
    if (!date) return String(value || "");
    var options =
      style === "short"
        ? { day: "numeric", month: "short", year: "numeric" }
        : { weekday: "short", day: "numeric", month: "short", year: "numeric" };
    try {
      return new Intl.DateTimeFormat("en-GB", options).format(date);
    } catch (_error) {
      return date.toDateString();
    }
  }

  function formatDateTime(value) {
    if (!value) return "";
    var dateOnly = parseDateOnly(value);
    var date = dateOnly || new Date(value);
    if (isNaN(date.getTime())) return String(value);
    try {
      return new Intl.DateTimeFormat("en-GB", {
        day: "numeric",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit"
      }).format(date);
    } catch (_error) {
      return date.toString();
    }
  }

  function addDaysToDateString(value, days) {
    var date = parseDateOnly(value);
    if (!date) return "";
    var result = new Date(date.getFullYear(), date.getMonth(), date.getDate() + days, 12, 0, 0);
    var year = result.getFullYear();
    var month = String(result.getMonth() + 1).padStart(2, "0");
    var day = String(result.getDate()).padStart(2, "0");
    return year + "-" + month + "-" + day;
  }

  var TYPE_LABELS = {
    lecture: "Lecture",
    lesson: "Lesson",
    notes: "Notes",
    exercise: "Exercise",
    project_milestone: "Project milestone",
    review: "Review",
    quiz: "Quiz"
  };

  function typeLabel(type) {
    return TYPE_LABELS[type] || String(type || "Activity").replace(/_/g, " ");
  }

  function typeChip(type) {
    var className = "notes";
    if (type === "lecture" || type === "lesson") className = "lesson";
    else if (type === "exercise") className = "exercise";
    else if (type === "review") className = "review";
    else if (type === "quiz") className = "quiz";
    else if (type === "project_milestone" || type === "project") className = "project";
    return '<span class="chip chip--' + className + '">' + escapeHtml(typeLabel(type)) + "</span>";
  }

  function activityUrl(activity) {
    if (activity && activity.type === "quiz" && activity.quiz && activity.quiz.id) {
      return "/quizzes/" + encodeURIComponent(activity.quiz.id);
    }
    return "/activities/" + encodeURIComponent(activity ? activity.id : "");
  }

  function activityRow(activity, options) {
    var opts = options || {};
    var available = activity.available !== false && !opts.forceDisabled;
    var completed = Boolean(activity.completed) && available;
    var quiz = activity.type === "quiz" ? activity.quiz : null;
    var meta = [typeChip(activity.type)];
    if (quiz && quiz.question_count != null) {
      meta.push("<span>" + formatNumber(quiz.question_count) + " questions</span>");
    }
    if (quiz && quiz.pass_percentage != null) {
      meta.push("<span>Pass mark " + formatNumber(quiz.pass_percentage) + "%</span>");
    }
    if (opts.showDayTitle && activity.day_title) {
      meta.push("<span>" + escapeHtml(activity.day_title) + "</span>");
    }
    if (activity.project_id) {
      meta.push('<span class="chip chip--project">Project</span>');
    }
    if (opts.extraMeta) {
      opts.extraMeta.forEach(function (item) {
        meta.push("<span>" + escapeHtml(item) + "</span>");
      });
    }

    var side = "";
    if (available) {
      var minutesText = formatMinutes(activity.minutes);
      side =
        '<span class="activity-side">' +
        (minutesText ? escapeHtml(minutesText) + " " : "") +
        icon("arrowUpRight", "icon-sm") +
        "</span>";
    } else {
      side =
        '<span class="activity-side">' +
        icon("lock", "icon-sm") +
        " " +
        escapeHtml(opts.unavailableLabel || "Unavailable") +
        "</span>";
    }

    var inner =
      '<span class="activity-status' +
      (completed ? " is-done" : "") +
      '">' +
      (completed ? icon("check") : "") +
      "</span>" +
      '<span class="activity-main">' +
      '<span class="activity-title">' +
      escapeHtml(activity.title || "Untitled activity") +
      "</span>" +
      '<span class="activity-meta">' +
      meta.join('<span class="meta-dot" aria-hidden="true"></span>') +
      "</span>" +
      "</span>" +
      side;

    if (available) {
      return (
        '<a class="activity-row" href="' +
        activityUrl(activity) +
        '">' +
        inner +
        "</a>"
      );
    }
    return '<div class="activity-row is-disabled" aria-disabled="true">' + inner + "</div>";
  }

  function loadingHtml(message) {
    return (
      '<div class="loading-state" role="status">' +
      '<span class="spinner" aria-hidden="true"></span>' +
      "<span>" +
      escapeHtml(message || "Loading…") +
      "</span>" +
      "</div>"
    );
  }

  function setLoading(container, message) {
    if (container) container.innerHTML = loadingHtml(message);
  }

  function errorStateHtml(options) {
    var opts = options || {};
    var actions = [];
    if (opts.retry !== false) {
      actions.push(
        '<button class="btn btn-secondary" type="button" data-retry>' +
          icon("refresh") +
          " Try again</button>"
      );
    }
    if (opts.backHref) {
      actions.push(
        '<a class="btn btn-ghost" href="' +
          escapeHtml(opts.backHref) +
          '">' +
          escapeHtml(opts.backLabel || "Go back") +
          "</a>"
      );
    }
    return (
      '<section class="error-state" role="alert">' +
      '<span class="error-badge">' +
      icon("alert") +
      "</span>" +
      "<h2>" +
      escapeHtml(opts.title || "Something went wrong") +
      "</h2>" +
      "<p>" +
      escapeHtml(opts.message || "The requested information could not be loaded.") +
      "</p>" +
      (actions.length ? '<div class="error-actions">' + actions.join("") + "</div>" : "") +
      "</section>"
    );
  }

  function emptyStateHtml(options) {
    var opts = options || {};
    return (
      '<div class="empty-state">' +
      '<span class="empty-icon">' +
      icon(opts.icon || "inbox") +
      "</span>" +
      "<h3>" +
      escapeHtml(opts.title || "Nothing here yet") +
      "</h3>" +
      "<p>" +
      escapeHtml(opts.message || "") +
      "</p>" +
      (opts.actionHtml || "") +
      "</div>"
    );
  }

  function showToast(message, variant) {
    var region = document.getElementById("toast-region");
    if (!region) return;
    while (region.children.length >= 4) {
      region.removeChild(region.firstElementChild);
    }
    var toast = document.createElement("div");
    toast.className = "toast toast--" + (variant || "info");
    toast.textContent = String(message || "");
    region.appendChild(toast);
    global.setTimeout(function () {
      toast.classList.add("is-leaving");
      global.setTimeout(function () {
        if (toast.parentNode) toast.parentNode.removeChild(toast);
      }, 220);
    }, 4200);
  }

  function onReady(callback) {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", callback, { once: true });
    } else {
      callback();
    }
  }

  function legacyCopy(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.top = "-1000px";
    document.body.appendChild(area);
    area.select();
    var successful = false;
    try {
      successful = document.execCommand("copy");
    } catch (_error) {
      successful = false;
    }
    document.body.removeChild(area);
    return successful;
  }

  function initShell() {
    var sidebar = document.getElementById("sidebar");
    var toggle = document.getElementById("menu-toggle");
    var backdrop = document.getElementById("sidebar-backdrop");
    if (!sidebar || !toggle || !backdrop) return;
    var banksLink = sidebar.querySelector('a[href="/question-banks"]');
    if (banksLink && !isSignInPage()) {
      banksLink.hidden = true;
      // Dashboard and bank list already fetch this account's banks.
      if (!document.getElementById("dashboard-root") && !document.getElementById("question-banks-root")) {
        api.get("/api/question-banks").catch(function () { /* Keep the link hidden. */ });
      }
    }

    function setOpen(open, restoreFocus) {
      sidebar.classList.toggle("is-open", open);
      document.body.classList.toggle("sidebar-open", open);
      backdrop.hidden = !open;
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
      if (open) {
        var firstLink = sidebar.querySelector("a, button");
        if (firstLink) firstLink.focus();
      } else if (restoreFocus) {
        toggle.focus();
      }
    }

    toggle.addEventListener("click", function () {
      setOpen(!sidebar.classList.contains("is-open"), true);
    });
    backdrop.addEventListener("click", function () {
      setOpen(false, true);
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && sidebar.classList.contains("is-open")) {
        setOpen(false, true);
      }
    });
    var desktopQuery = global.matchMedia("(min-width: 981px)");
    var handleDesktop = function (event) {
      if (event.matches && sidebar.classList.contains("is-open")) setOpen(false, false);
    };
    if (desktopQuery.addEventListener) desktopQuery.addEventListener("change", handleDesktop);
    else if (desktopQuery.addListener) desktopQuery.addListener(handleDesktop);
  }

  function initCodeCopy() {
    document.addEventListener("click", async function (event) {
      var button = event.target.closest ? event.target.closest("[data-code-copy]") : null;
      if (!button) return;
      var block = button.closest(".code-block");
      var code = block ? block.querySelector("pre code") : null;
      if (!code) return;
      var text = code.textContent || "";
      var copied = false;
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(text);
          copied = true;
        }
      } catch (_error) {
        copied = false;
      }
      if (!copied) copied = legacyCopy(text);
      if (copied) {
        var original = button.textContent;
        button.textContent = "Copied";
        global.setTimeout(function () {
          button.textContent = original;
        }, 1500);
      } else {
        showToast("Could not copy the code block. Select and copy it manually.", "error");
      }
    });
  }

  async function initProgrammeSwitcher() {
    if (isSignInPage()) return;
    var select = document.getElementById("programme-switcher");
    if (!select) return;
    try {
      var data = await api.get("/api/programmes");
      var programmes = data && Array.isArray(data.programmes) ? data.programmes : [];
      if (!programmes.length) {
        setActiveProgrammeId("");
        var label = select.closest(".programme-switcher");
        if (label) label.hidden = true;
        select.innerHTML = "";
        return;
      }
      select.innerHTML = "";
      var prompt = document.createElement("option");
      prompt.value = "";
      prompt.textContent = "Select a curriculum";
      prompt.disabled = true;
      select.appendChild(prompt);
      programmes.forEach(function (programme) {
        var option = document.createElement("option");
        option.value = programme.id;
        option.textContent = programme.title || programme.id;
        select.appendChild(option);
      });
      var active = getActiveProgrammeId();
      var known = programmes.some(function (programme) {
        return programme.id === active;
      });
      if (!known) {
        active = "";
        setActiveProgrammeId(active);
      }
      select.value = active;
      select.addEventListener("change", function () {
        setActiveProgrammeId(select.value);
        // Detail URLs belong to the previous curriculum, including numbered weeks.
        if (/^\/(activities|quizzes|weeks)\//.test(global.location.pathname)) {
          global.location.replace("/curriculum");
          return;
        }
        global.location.reload();
      });
    } catch (_error) {
      var label = select.closest(".programme-switcher");
      if (label) label.hidden = true;
      select.innerHTML = "";
    }
  }

  onReady(function () {
    initShell();
    initCodeCopy();
    initProgrammeSwitcher();
  });

  global.Academy = {
    ApiError: ApiError,
    api: api,
    getActiveProgrammeId: getActiveProgrammeId,
    setActiveProgrammeId: setActiveProgrammeId,
    setCsrfToken: setCsrfToken,
    escapeHtml: escapeHtml,
    icon: icon,
    clampPercent: clampPercent,
    progressBar: progressBar,
    formatNumber: formatNumber,
    formatMinutes: formatMinutes,
    formatDateOnly: formatDateOnly,
    formatDateTime: formatDateTime,
    addDaysToDateString: addDaysToDateString,
    typeLabel: typeLabel,
    typeChip: typeChip,
    activityUrl: activityUrl,
    activityRow: activityRow,
    loadingHtml: loadingHtml,
    setLoading: setLoading,
    errorStateHtml: errorStateHtml,
    emptyStateHtml: emptyStateHtml,
    showToast: showToast,
    onReady: onReady
  };
})(window);
