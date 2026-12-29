import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import vm from "node:vm";

const tick = () => new Promise(resolve => setImmediate(resolve));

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
  assert.ok(page.paths.includes("/api/programmes/b/programme"));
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
