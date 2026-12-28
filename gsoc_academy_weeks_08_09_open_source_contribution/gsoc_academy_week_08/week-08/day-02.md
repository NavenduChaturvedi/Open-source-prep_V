# Week 8, Day 2 — Architecture mapping: modules, boundaries and dependencies

**Global day:** 51  
**Session target:** 90 minutes  
**Goal:** Infer the major components of a Python package and explain how they depend on one another without drawing an imaginary architecture.

## 90-minute session plan

- 10 min — Review the goal and identify the question this investigation must answer.
- 20 min — Read the assigned source material and inspect the relevant repository files.
- 30 min — Perform the guided investigation or implementation.
- 20 min — Complete the independent task and capture evidence.
- 10 min — Write the checkpoint and update the dossier.

## 1. Architecture is a model of responsibility

A directory tree tells you where files live. It does not automatically tell you why they exist or how they collaborate. Architecture mapping asks what responsibilities are separated, what depends on what, and where data or control crosses a boundary.

In a Python library, useful boundaries may include public API, client/session lifecycle, request and response models, transport abstraction, protocol implementation, authentication, configuration, exceptions and utilities. The exact names vary. Do not assume HTTPX's current internal structure from this list; use it as a set of questions to investigate.

A good architecture map is selective. It should help answer a concrete question such as: “When a caller invokes the public client, where is a request prepared, where is transport delegated, and where does the response return?” It is not a poster containing every file in the repository.

## 2. Build a map from evidence

Begin at public entry points. Search for exported names and package initialization. Follow imports one level at a time. When you find a class or function, inspect its callers and callees. Ask whether a module owns policy or delegates mechanics. For example, a high-level client may decide how to expose a request API while a transport layer handles network I/O. That separation allows tests to substitute an in-process transport without reaching the public internet.

Use targeted tools:

```bash
# Search for a symbol (ripgrep)
rg "class Client|def get|def request" httpx

# Find imports from a package
rg "^from \\.|^from httpx|^import httpx" httpx

# Inspect a small source range
sed -n '1,180p' httpx/_client.py
```

If `rg` is unavailable, use IDE search or `grep`. On Windows, VS Code's global search is sufficient. Never rely on a command being installed without checking.

Create a table with four columns: component, responsibility, important collaborators, evidence. Example entries should point to real files and symbols you inspected. A diagram can use Mermaid, Excalidraw or paper. Use arrows to show actual dependency direction; label uncertain edges as hypotheses.

## 3. Dependency direction and coupling

A dependency exists when one component imports, constructs, calls or otherwise relies on another. A module with many incoming references may be a central abstraction. A module that imports nearly every other module may be doing too much, though counts alone do not prove poor design.

Look for dependency inversion at boundaries. A client may depend on a transport interface rather than a concrete network socket implementation. Tests may inject a mock transport. This is not abstraction for abstraction's sake: it makes behaviour testable and allows different execution environments.

Distinguish runtime dependencies from development dependencies. Runtime dependencies are needed by users of the installed package. Development dependencies support testing, linting, docs or release workflows. The project metadata and scripts usually reveal this split.

## 4. Trace one vertical slice

Pick one public behaviour, such as creating a client and issuing a simple request. Trace it from public entry point through request construction, configuration, transport handoff and response handling. Do not try to understand every protocol detail yet. Record only the path necessary to explain the behaviour.

For each step, answer:
- What enters this function?
- What does it validate or transform?
- What collaborator does it call?
- What can fail here?
- Which test demonstrates this behaviour?

A map without test links is incomplete: tests are evidence of intended behaviour and often reveal the architectural seam more clearly than implementation alone.

## 5. Practical architecture map

Build a component map of HTTPX with at least six meaningful components. For each, identify one source file, one important symbol, its responsibility, and one collaborator. Then draw a dependency diagram for your selected vertical slice. Cite file paths and line ranges in your notes so another reader can verify the map.

**Acceptance criteria:** the map distinguishes public API from internal implementation, identifies at least one abstraction boundary, shows a real call/dependency path, and links at least three behaviours to tests.

**Debugging challenge:** find two modules that both mention “request”. Explain why shared vocabulary does not mean shared responsibility. Identify which one owns the behaviour you traced and support the answer with callers and tests.

**Checkpoint:** what is the difference between a directory tree, a dependency graph and a runtime call trace?

## Assigned resources

- [HTTPX repository](https://github.com/encode/httpx) — primary case-study codebase.
- [HTTPX contribution guide](https://github.com/encode/httpx/blob/master/docs/contributing.md) — follow project-specific contribution policy and developer workflow.
- [HTTPX documentation](https://www.python-httpx.org/) — official user-facing behaviour and API reference.
- [GitHub: Contributing to open source](https://docs.github.com/en/get-started/exploring-projects-on-github/contributing-to-open-source) — platform workflow and issue/PR basics.
- [GitHub Open Source Guide: How to Contribute](https://github.com/github/opensource.guide/blob/main/_articles/how-to-contribute.md) — community practices and communication.
- [Git documentation](https://git-scm.com/docs) — reference for commands and concepts used in this lesson.

**Resource rule:** repository branches and docs evolve. Record the commit SHA used for source inspection and prefer the project's current contribution guide over third-party tutorials. No live issue is preselected: verify status, activity and maintainer direction before choosing one.

## Evidence to submit

- A concise artifact appropriate to this lesson (map, trace, test, report or PR draft).
- Exact repository commit SHA and commands used.
- At least one piece of direct evidence: test output, source path/symbol, Git diff or reproduction output.
- A short note separating observed facts, interpretations and unresolved questions.

## Reflection

1. What did you verify rather than assume?
2. What would a maintainer or another learner need to reproduce your result?
3. What remains uncertain, and what is the next smallest investigation?
