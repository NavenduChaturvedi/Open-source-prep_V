import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import vm from "node:vm";

const tick = () => new Promise(resolve => setImmediate(resolve));

test("programme changes leave old detail URLs and keep shared pages", async () => {
  for (const pathname of ["/activities/day-01-dbms-w01-foundations", "/quizzes/q", "/weeks/7", "/", "/progress"]) {
    let change, saved = "endterm";
    const visits = [];
    const select = {
      appendChild() {},
      addEventListener(type, fn) { if (type === "change") change = fn; }
    };
    const document = {
      readyState: "complete", addEventListener() {}, createElement: () => ({}),
      getElementById: id => id === "programme-switcher" ? select : null
    };
    const window = {
      localStorage: {getItem: () => saved, setItem: (_, value) => { saved = value; }},
      location: {pathname, replace: url => visits.push(url), reload: () => visits.push(pathname)}
    };
    const programmes = [{id:"endterm"}, {id:"sprint"}];
    const fetch = async () => ({ok:true, text:async () => JSON.stringify({programmes})});
    vm.runInNewContext(readFileSync(new URL("../../academy/static/js/app.js", import.meta.url), "utf8"),
                       {window, document, fetch});
    await tick();
    assert.equal(select.value, "endterm");
    select.value = "sprint";
    change();
    assert.equal(saved, "sprint");
    assert.deepEqual(visits, [pathname === "/" || pathname === "/progress" ? pathname : "/curriculum"]);
  }
});

test("sign-in skips the switcher, accepts input and navigates only after login", async () => {
  const paths = [], navigations = [];
  let submit;
  const nodes = {
    "programme-switcher": {},
    "signin-form": {addEventListener(type, fn) { if (type === "submit") submit = fn; }},
    "signin-email": {}, "signin-password": {}, "signin-submit": {}, "signin-error": {}
  };
  const document = {readyState:"complete", getElementById: id => nodes[id], addEventListener() {}};
  const window = {location:{assign: url => navigations.push(url)}};
  const fetch = async (path, options) => {
    paths.push(path);
    if (path === "/api/account/session") return {json: async () => ({csrf_token:"token"})};
    if (path === "/api/account/login") {
      assert.equal(options.headers["X-CSRF-Token"], "token");
      assert.deepEqual(JSON.parse(options.body), {email:"user@example.test", password:"test"});
      return {ok:true, json: async () => ({})};
    }
    return {ok:false, status:401, text:async () => JSON.stringify({error:{code:"sign_in_required"}})};
  };
  const ctx = vm.createContext({window, document, fetch});
  for (const name of ["app", "signin"]) {
    vm.runInContext(readFileSync(new URL("../../academy/static/js/" + name + ".js", import.meta.url), "utf8"), ctx);
  }
  await tick();
  assert.deepEqual(paths, []);
  nodes["signin-email"].value = "user@example.test";
  nodes["signin-password"].value = "test";
  const denied = () => window.Academy.api.get("/api/programmes");
  await assert.rejects(denied(), {status:401, code:"sign_in_required"});
  assert.deepEqual(navigations, []);
  submit({preventDefault() {}});
  await tick();
  assert.deepEqual(paths.slice(1), ["/api/account/session", "/api/account/login"]);
  assert.deepEqual(navigations, ["/"]);

  // On the dashboard, simultaneous expired requests trigger one navigation.
  delete nodes["signin-form"];
  await Promise.all([assert.rejects(denied(), {status:401}), assert.rejects(denied(), {status:401})]);
  assert.deepEqual(navigations, ["/", "/"]);
});

function browser(selection = "", programmes = [{id:"a", title:"Alpha"}, {id:"b", title:"Beta"}]) {
  const paths = [];
  let click;
  const root = {
    innerHTML: "",
    insertAdjacentHTML(_, html) { this.innerHTML = html + this.innerHTML; },
    addEventListener(type, fn) { if (type === "click") click = fn; }
  };
  const document = {
    readyState: "loading", addEventListener() {},
    getElementById: id => id === "dashboard-root" ? root : null
  };
  const window = {
    localStorage: { getItem: () => selection, setItem: (_, v) => { selection = v; } },
    location: { reload() { window.reloaded = true; } }
  };
  const fetch = async path => {
    paths.push(path);
    if (path === "/api/programmes" && !programmes) throw Error("offline");
    const data = path === "/api/programmes" ? {programmes}
      : {title: path.includes("/b/") ? "Beta" : "Alpha", weeks: [], projects: []};
    return {ok:true, text: async () => JSON.stringify(data)};
  };
  const ctx = vm.createContext({window, document, fetch});
  function run(name) {
    vm.runInContext(readFileSync(new URL("../../academy/static/js/" + name + ".js", import.meta.url), "utf8"), ctx);
  }
  run("app");
  return {
    root, window, paths, api: window.Academy.api,
    async dashboard() { run("dashboard"); await tick(); },
    choose(id) {
      click({preventDefault() {}, target: {
        closest: selector => selector === "[data-retry]" ? null : {getAttribute: () => id}
      }});
    }
  };
}

test("dashboard waits for explicit selection and uses the selected card across reload", async () => {
  const page = browser();
  await page.dashboard();
  assert.deepEqual(page.paths, ["/api/programmes", "/api/question-banks"]);
  assert.match(page.root.innerHTML, /Alpha/);
  assert.match(page.root.innerHTML, /Beta/);
  await assert.rejects(page.api.get("/api/today"), {code:"programme_selection_required", status:400});
  page.choose("b");
  assert.equal(page.window.reloaded, true);
  await page.dashboard();
  assert.match(page.root.innerHTML, /Active curriculum: Beta/);
  assert.ok(page.paths.includes("/api/programmes/b/programme?view=summary"));
  assert.ok(!page.paths.some(p => p.includes("/a/")));
});

test("revoked or absent selection never silently opens a different programme", async () => {
  for (const id of ["old", ""]) {
    const page = browser(id, [{id:"a", title:"Alpha"}]);
    await page.dashboard();
    assert.equal(page.window.Academy.getActiveProgrammeId(), "");
    assert.deepEqual(page.paths, ["/api/programmes", "/api/question-banks"]);
    await assert.rejects(page.api.post("/api/activities/work/complete"), {code:"programme_selection_required"});
    assert.equal(page.paths.length, 2);
  }
});

test("selected programme scopes reads, writes and undo, preserving global resources", async () => {
  const page = browser("b");
  await page.api.get("/api/weeks/2");
  page.window.localStorage.setItem("academy.activeProgramme", "a");
  await page.api.put("/api/settings/start-date", {start_date:"2027-01-01"});
  await page.api.post("/api/quizzes/q/attempts", {answers:{}});
  await page.api.del("/api/activities/work/complete");
  await page.api.get("/api/question-banks");
  await page.api.get("/api/internal/outbox?programme_id=b");
  assert.deepEqual(page.paths, [
    "/api/programmes/b/weeks/2", "/api/programmes/b/settings/start-date",
    "/api/programmes/b/quizzes/q/attempts", "/api/programmes/b/activities/work/complete",
    "/api/question-banks", "/api/internal/outbox?programme_id=b"
  ]);
});

test("dashboard distinguishes empty assignments from transport failure", async () => {
  const empty = browser("", []);
  await empty.dashboard();
  assert.match(empty.root.innerHTML, /No curricula assigned/);
  const failed = browser("", null);
  await failed.dashboard();
  assert.match(failed.root.innerHTML, /Dashboard could not be loaded/);
  assert.doesNotMatch(failed.root.innerHTML, /No curricula assigned/);
});
