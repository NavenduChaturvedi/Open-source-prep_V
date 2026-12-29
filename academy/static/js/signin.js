(function () {
  "use strict";

  var form = document.getElementById("signin-form");
  var email = document.getElementById("signin-email");
  var password = document.getElementById("signin-password");
  var submit = document.getElementById("signin-submit");
  var error = document.getElementById("signin-error");

  if (!form || !email || !password || !submit || !error) return;

  function showError(message) {
    error.textContent = message || "Sign-in failed. Check your email and password.";
    error.hidden = false;
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    error.hidden = true;

    var csrfToken = "";
    submit.disabled = true;
    submit.textContent = "Signing in…";

    fetch("/api/account/session", { credentials: "same-origin" })
      .then(function (response) { return response.json(); })
      .then(function (session) {
        csrfToken = session.csrf_token || "";
        return fetch("/api/account/login", {
          method: "POST",
          credentials: "same-origin",
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": csrfToken
          },
          body: JSON.stringify({ email: email.value, password: password.value })
        });
      })
      .then(function (response) {
        return response.json().then(function (payload) { return { response: response, payload: payload }; });
      })
      .then(function (result) {
        if (!result.response.ok) {
          var apiError = result.payload && result.payload.error;
          throw new Error(apiError && apiError.message ? apiError.message : "Sign-in failed.");
        }
        window.Academy.setActiveProgrammeId("");
        window.location.assign("/");
      })
      .catch(function (exception) {
        showError(exception.message);
        submit.disabled = false;
        submit.textContent = "Sign in";
      });
  });
})();
