# Week 8 — Understanding an Unfamiliar Codebase

**Duration:** 7 × 90 minutes (30-minute lesson, 45-minute exercise, 15-minute review each day; Day 7 includes a 15-minute quiz assessment)  
**Case-study repository:** [`encode/httpx`](https://github.com/encode/httpx)  
**Main deliverable:** A codebase investigation dossier supported by reproducible evidence

## Why this week matters

Reading an unfamiliar repository is an engineering skill, not a reading marathon. The goal is not to understand every line. The goal is to build a reliable map of the project, trace one real behaviour end-to-end, run the relevant checks, reproduce or debug one behaviour, and identify a small area you can explain confidently.

This week uses **HTTPX**, a maintained Python HTTP client library, as the single real repository throughout all seven sessions. At the curriculum snapshot (2026-12-28, commit `e347fb5e93b91f7cf63a575f595f33db8d90fe20`), its repository has a documented contributor guide, source and test trees, CI workflows and a current contribution policy. Re-check the repository and its policy in your own checkout; branches and maintainers' priorities change.

## Outcomes

By the end of the week, you should be able to:

1. Assess a repository's purpose, health, contribution policy and scope using primary evidence rather than stars.
2. Map major modules, responsibilities, dependency boundaries and test seams without inventing architecture.
3. Trace one concrete behaviour through source code and tests using navigation, controlled probes and debugging tools.
4. Reproduce the documented development environment and distinguish runtime, build, optional and development dependencies.
5. Explain how the test suite, fixtures, test doubles and quality gates prove behaviour — and what they do not prove.
6. Turn a vague symptom into a minimal reproduction, expected-versus-actual evidence and a first-divergence analysis.
7. Assemble a handoff-ready investigation dossier and a shortlist of responsible contribution candidates.

## Seven-day progression

1. **Repository reconnaissance** — purpose, licence, contribution policy, maintenance signals, snapshot discipline and first-pass evidence.
2. **Architecture mapping** — package layout, public versus internal surfaces, transport boundary and a verified vertical slice.
3. **Execution tracing** — follow a focused test (`test_redirect_301`) through client, redirect handling and transport; record observed versus inferred steps.
4. **Environment and dependencies** — Python floor, `pyproject.toml`, `requirements.txt`, scripts, virtual environments, ports 8000/8001 and reproducibility records.
5. **Test architecture** — pytest configuration, fixtures, parametrization, `MockTransport`, local server tests, CI and 100% coverage expectations.
6. **Debugging and issue reproduction** — falsifiable problem statements, minimal reproductions, logging/breakpoints and separating defects from expectation or environment failures.
7. **Investigation dossier and contribution shortlist** — synthesize evidence, audit claims, evaluate candidate areas against current policy, and run a handoff test.

## Deliverable structure

```text
investigation/
  report.md
  architecture-map.md
  execution-trace.md
  environment.md
  test-map.md
  bug-investigation.md
  contribution-hypothesis.md
  commands-run.md
  evidence/
```

The existing `investigation-report-template.md` provides a scaffold. Keep detailed evidence in the supporting files and make `report.md` stand alone as an orientation document another contributor can use.

## Evidence standard

Every important claim should point to evidence: a repository URL and commit SHA, a file path and symbol, a test node ID, an exact command and its output, or an official documentation statement. Label facts, interpretations and open questions separately. Candidate contribution areas remain hypotheses until current issue status, maintainer guidance and policy are verified.

Do not modify upstream files during Week 8 investigation, do not paste secrets or private data into evidence, and never claim a live issue is available, assigned or approved without checking it yourself.
