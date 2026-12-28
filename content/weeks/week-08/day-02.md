# Week 8, Day 2 — Architecture mapping: modules, boundaries and dependencies

**Global day:** 51  
**Session target:** 90 minutes  
**Goal:** Infer the major components of a Python package, explain their responsibilities and dependencies from evidence, and show one real vertical slice without drawing an imaginary architecture.

## Learning objectives

By the end of this session, you can:

- Distinguish a directory tree, a dependency graph and a runtime call trace.
- Identify HTTPX's public API surface and separate it from internal implementation modules.
- Build an evidence-backed component map with at least six components, each tied to a real source path and symbol.
- Explain dependency direction, coupling and the transport abstraction boundary.
- Link architectural claims to tests and label every inferred relationship with a confidence level.

## 90-minute session plan

| Activity | Minutes | What you do |
| --- | ---: | --- |
| Lesson | 30 | Study responsibilities, dependency direction and the verified HTTPX package layout. |
| Exercise | 45 | Inspect exports, imports and transports; build the component map and vertical-slice diagram. |
| Review | 15 | Run the checkpoint, check acceptance criteria and add evidence to the dossier. |

The three activities total 90 minutes and map to the `lesson`, `exercise` and `review` items in `week.json`. All three activities use this file.

## Key terminology

- **Component:** a group of code with a coherent responsibility and a boundary that other code crosses through a defined interface.
- **Public API:** the symbols users are expected to import and call. For a Python package, this is closely related to names exported from `__init__.py` and documented in the project's API reference.
- **Internal module:** implementation code whose leading underscore and import patterns signal that it is not a stable user contract.
- **Dependency:** a relationship in which one component imports, constructs, calls or otherwise relies on another.
- **Coupling:** how strongly components depend on each other's details. Loose coupling makes change and testing easier.
- **Cohesion:** how closely the responsibilities inside one component belong together.
- **Boundary:** an interface where control or data crosses between components, such as a client handing a `Request` to a transport.
- **Dependency inversion:** a high-level component depends on an interface rather than a concrete low-level implementation.
- **Transport seam:** the place where the client's protocol-independent logic meets the component that performs or simulates network I/O.
- **Vertical slice:** one narrow user-visible path traced through every architectural layer it actually touches.

## 1. Architecture is a model of responsibility

A directory tree tells you where files live. It does not tell you why they exist, which ones are public contracts or how they collaborate. Architecture mapping answers a smaller, more useful set of questions:

1. What are the major responsibilities?
2. Which component owns each responsibility?
3. What depends on what?
4. Where does data or control cross a boundary?
5. Which parts are verified from source and tests, and which are still hypotheses?

A useful architecture map is selective. It should answer a concrete question such as: “When a caller invokes the public client, where is a request prepared, where is transport delegated and how does the response return?” It is not a poster containing every file in the repository.

Use the **HTTPX** repository at a recorded commit as today's case study. At the curriculum check on **2026-12-28**, the default branch was `master` and the inspected HEAD was `e347fb5e93b91f7cf63a575f595f33db8d90fe20` (latest release `0.29.0`). Treat those values as an example snapshot, not a permanent fact: record your own date and commit SHA.

## 2. Read the public surface before internal structure

Start where users enter the library. For a Python package, inspect `httpx/__init__.py` and the modules it re-exports. At the checked snapshot, the package's `__init__.py` imported names from `_api.py`, `_auth.py`, `_client.py`, `_models.py`, `_status_codes.py` and `_urls.py`, among others. That gives you a first map of user-facing responsibilities before you open deep implementation details.

Useful questions while reading exports:

- Which names are convenience functions and which are classes?
- Which object owns configuration and lifecycle?
- Where are shared data models such as requests, responses and URLs defined?
- Which names look like implementation details rather than stable user contracts?

An example evidence note from the verified snapshot is:

| Observation | Source | Interpretation (confidence) |
| --- | --- | --- |
| Top-level helpers such as `httpx.get()` and `httpx.request()` live in `httpx/_api.py`. | `httpx/_api.py`, `httpx/__init__.py`. | They provide a one-call convenience API that creates and manages a `Client`. (High) |
| `httpx.Client` and `httpx.AsyncClient` are defined in `httpx/_client.py`. | `httpx/_client.py`. | The client classes own configuration, request building, send flow and redirect/auth orchestration. (High) |
| Request, response, headers and URL types are exposed from model modules. | `httpx/_models.py`, `httpx/_urls.py`, `httpx/_urlparse.py`. | These are shared value/data objects used across client and transport layers. (High) |
| `BaseTransport` and `AsyncBaseTransport` live in `httpx/_transports/base.py`. | `httpx/_transports/base.py`. | The client can depend on a transport interface rather than one hard-coded network implementation. (High) |
| `MockTransport` lives in `httpx/_transports/mock.py`. | `httpx/_transports/mock.py`. | Tests can replace network I/O at the transport boundary and stay deterministic. (High) |

The exact list of modules can change as the project evolves. Always verify your snapshot rather than copying this table blindly.

## 3. Build a map from evidence, not filenames

A four-column component table is enough for most investigations:

| Component | Responsibility | Important collaborators | Evidence |
| --- | --- | --- | --- |
| Public convenience API | Expose `get`, `post`, `request` and related top-level functions. | `Client` | `httpx/_api.py`, `httpx/__init__.py` |
| Client orchestration | Merge configuration, build requests, apply auth/redirect policy and return responses. | `Request`, `Response`, `Auth`, transports | `httpx/_client.py` |
| Data models | Represent requests, responses, headers, cookies and URLs. | All layers | `httpx/_models.py`, `httpx/_urls.py` |
| Transport interface | Define `handle_request` / `handle_async_request` contracts. | `Client`, concrete transports | `httpx/_transports/base.py` |
| Network transport | Perform real HTTP I/O. | `httpcore`, client | `httpx/_transports/default.py` |
| Mock transport | Answer requests with a handler for deterministic tests. | Tests and client | `httpx/_transports/mock.py` |

Follow imports one level at a time and check callers for the symbols you care about. On Windows PowerShell or a POSIX shell, use editor search or ripgrep:

```bash
# Inspect the package's public exports
Get-Content httpx/__init__.py

# Find the client classes and public request methods
rg "class (BaseClient|Client|AsyncClient)|def build_request|def request|def send" httpx

# Find the transport contract and implementations
rg "class (BaseTransport|AsyncBaseTransport|MockTransport|HTTPTransport)" httpx

# Inspect a small range instead of dumping a whole file
Get-Content httpx/_client.py | Select-Object -First 120
```

If `rg` is unavailable, use your editor's global search. Never assume a tool is installed; record the commands you actually ran.

## 4. Dependency direction and the transport boundary

A dependency exists when one component imports, constructs, calls or otherwise relies on another. Counts alone do not prove good or bad design, but direction matters. A client that imports a concrete network transport has a different testability profile from a client that depends on a transport interface.

At the verified snapshot, `httpx/_client.py` imports `BaseTransport` and `AsyncBaseTransport` from `_transports/base.py`, and `Client.__init__` accepts a `transport=` argument. `Client._transport_for_url()` selects a transport, while `Client._send_single_request()` invokes `transport.handle_request(request)`. Tests can pass `httpx.MockTransport(handler)` to exercise request construction, auth, redirect handling and response behaviours without opening a socket.

That is dependency inversion in practical terms: the high-level client depends on a small interface (`handle_request`), and concrete transports satisfy it. The abstraction is not decoration; it creates a seam that makes deterministic testing and alternative execution environments possible.

Run this small experiment from inside the clone with your virtual environment active:

```python
import httpx


def handler(request: httpx.Request) -> httpx.Response:
    assert request.method == "GET"
    assert str(request.url) == "https://example.test/items?page=2"
    assert request.headers["accept"] == "application/json"
    return httpx.Response(200, json={"items": ["a", "b"]})


with httpx.Client(
    base_url="https://example.test",
    headers={"Accept": "application/json"},
    transport=httpx.MockTransport(handler),
) as client:
    request = client.build_request("GET", "/items", params={"page": 2})
    response = client.send(request)

print(request.url)
print(response.status_code, response.json())
print(response.request is request)
```

Expected observations with HTTPX `0.29.0`: the URL is `https://example.test/items?page=2`, the response is `200 {'items': ['a', 'b']}` and `response.request is request` is `True`. The handler ran entirely in-process. Record what actually prints on your machine rather than copying this expectation.

## 5. Trace one vertical slice

Pick one public behaviour and trace only the path needed to explain it. A clean slice is `client.get()` with a mock transport:

1. `Client.get()` in `httpx/_client.py` delegates to `Client.request()`.
2. `Client.request()` calls `build_request()` to merge URL, params, headers, cookies and timeout into a `Request`.
3. `Client.request()` calls `send()`, which normalizes auth/redirect settings and enters `_send_handling_auth()`.
4. `_send_handling_auth()` calls `_send_handling_redirects()`, which handles event hooks and redirect policy.
5. `_send_handling_redirects()` calls `_send_single_request()`, which chooses a transport and calls `transport.handle_request(request)`.
6. For `MockTransport`, the handler returns a `Response`; the client binds the response to the request, tracks cookies and returns it to the caller.

Do not treat this sequence as memorized truth. Verify each hop in your checkout and cite the symbol definitions and call sites. Where a call is indirect or conditional, mark it as such.

A minimal dependency diagram for the slice could be:

```mermaid
flowchart LR
    A[httpx.get or Client.get] --> B[Client.request]
    B --> C[Client.build_request]
    C --> D[Request model]
    B --> E[Client.send]
    E --> F[_send_single_request]
    F --> G[BaseTransport interface]
    G --> H[MockTransport]
    G --> I[HTTPTransport]
    H --> J[Response model]
```

Only include Mermaid if your Markdown renderer supports it; otherwise use a plain list or text diagram. Label edges you inferred rather than observed.

## 6. Common mistakes and debugging

- **Mistaking folders for components.** Several files can serve one responsibility, and one file can contain multiple responsibilities. Tie every box to concrete symbols and callers.
- **Drawing every import.** An import graph with hundreds of edges hides the important boundaries. Keep only relationships that answer your slice question.
- **Assuming underscore modules are unimportant.** `_client.py` is internal by naming but owns core behaviour. “Internal” means not a stable public contract, not “safe to ignore”.
- **Assuming tests prove architecture.** A test proves only what it exercises and asserts. Link tests to claims they actually support.
- **Treating a dependency as a runtime call.** A module listed in `pyproject.toml` is a package dependency; an `import` is a source dependency; an actual call path happens at runtime. Keep these three ideas distinct.
- **Forgetting the snapshot.** Record the commit SHA and date; module names and line ranges move as the project evolves.

**Debugging challenge:** find two modules that both mention “request” — for example the client module and the model or transport layer. Explain why shared vocabulary does not mean shared responsibility. State which symbol owns request construction and which symbol consumes a built request, supporting both claims with callers or tests.

**Checkpoint:** explain the difference between a directory tree, a dependency graph and a runtime call trace, using one HTTPX example for each.

## 7. Practical task: build the architecture map

Use your local HTTPX clone and the `investigation/` workspace started on Day 1.

### Step 1 — Reconfirm the snapshot

Record the date, branch, commit SHA and local Python version at the top of `investigation/architecture-map.md`. If your checkout moved since Day 1, note the change and update your evidence references.

### Step 2 — Inspect the public surface

Read `httpx/__init__.py` and locate where five exported names are defined. Add a short table of exported name → defining module → user-facing role. Include at least one convenience function, one client class, one model and one transport-related name.

### Step 3 — Inspect core modules and collaborators

Read targeted ranges of at least five modules, such as `httpx/_api.py`, `httpx/_client.py`, `httpx/_models.py`, `httpx/_transports/base.py`, `httpx/_transports/mock.py` and `httpx/_transports/default.py`. For each component, record its responsibility, one collaborator and one source citation. Mark uncertain responsibilities with `confidence: low/medium/high`.

### Step 4 — Run the vertical-slice experiment

Save the mock-transport example above as `investigation/evidence/slice_probe.py` and run it with your project interpreter. Save the command and output in `investigation/commands-run.md`. Modify one assertion or header and observe the change so you know which layer handled it.

### Step 5 — Draw and validate the map

Create `investigation/architecture-map.md` with:

1. The component table (at least six meaningful components).
2. A dependency diagram or text edge list for the vertical slice.
3. Three links from behaviour to tests or test helpers (file and test name).
4. A “verified vs inferred” note explaining any edge you could not confirm directly.

## Acceptance criteria

- [ ] The map distinguishes the public API from internal implementation using evidence from exports and module paths.
- [ ] At least six components have a responsibility, a real source file, an important symbol and at least one collaborator.
- [ ] The dependency diagram shows a real call/dependency path and labels at least one abstraction boundary.
- [ ] At least three behaviours link to actual tests or fixtures, with file paths and names.
- [ ] Every interpretation has a confidence label; inferred relationships are not presented as verified facts.
- [ ] The snapshot date, commit SHA and commands used are recorded.

## Deliverables

Submit or keep in your workspace:

- `investigation/architecture-map.md` — component table, dependency diagram and verified/inferred notes.
- `investigation/evidence/slice_probe.py` — runnable mock-transport probe.
- Updated `investigation/commands-run.md` — commands, outputs and snapshot details.
- A one-paragraph checkpoint answer distinguishing directory tree, dependency graph and runtime trace.

## Assigned lecture and learning resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study codebase.
- [HTTPX source tree](https://github.com/encode/httpx/tree/master/httpx) — package modules and transport implementations.
- [HTTPX tests](https://github.com/encode/httpx/tree/master/tests) — test layout and transport usage.
- [HTTPX documentation](https://www.python-httpx.org/) — official user-facing behaviour.
- [HTTPX clients documentation](https://www.python-httpx.org/advanced/clients/) — client lifecycle, configuration and transport concepts.
- [HTTPX transports documentation](https://www.python-httpx.org/advanced/transports/) — transport interfaces and custom/mock transports.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — project workflow and current policy.
- [Python modules tutorial](https://docs.python.org/3/tutorial/modules.html) — module imports and package structure.
- [Python import system reference](https://docs.python.org/3/reference/import.html) — import resolution details.
- [GitHub: Contributing to open source](https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-open-source) — contribution workflow basics.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — community practices.

**Resource rule:** repository branches and documentation evolve. Record the commit SHA you inspected and prefer the repository's current contribution guide over third-party tutorials. All source-repository links in this lesson were checked against the default branch during curriculum preparation; re-verify before citing them in your dossier.

## Evidence to submit

- The component table, dependency diagram and verified/inferred notes from `investigation/architecture-map.md`.
- The probe script and its recorded output.
- The updated command log with snapshot details.
- Your checkpoint answer.

## Reflection

1. Which architectural boundary surprised you most, and what source evidence confirmed it?
2. Which part of your map is still an inference rather than an observation?
3. What is the smallest next question you would ask to reduce that uncertainty?
