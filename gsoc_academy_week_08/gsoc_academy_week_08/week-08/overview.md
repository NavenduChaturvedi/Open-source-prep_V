# Week 8 — Understanding an Unfamiliar Codebase

**Duration:** 7 × 90 minutes  
**Main deliverable:** A codebase investigation dossier

## The mindset
Reading an unfamiliar repository is a form of engineering. The goal is not to understand every file. The goal is to build a reliable map of the project, trace one meaningful behaviour end-to-end, run the relevant checks, and identify a small area you can explain confidently.

## Outcomes
By the end of the week, you should be able to:
1. Assess a repository's purpose, maturity, structure and contribution guidance.
2. Find the likely entry points and trace a request or command through layers.
3. Understand imports, dependencies, configuration and generated files.
4. Run a project safely and reproduce one observable behaviour.
5. Locate, run and interpret relevant tests.
6. Use debugging and targeted search instead of reading files randomly.
7. Produce a concise evidence-based investigation report.

## Choose a repository
Choose one project that:
- has a clear README and contribution guide;
- uses a language you can read reasonably well;
- has tests and a documented setup path;
- has recent maintenance activity;
- is not so large that setup alone consumes the week.

A Python library or small web application is a good starting point. Do not choose a repository only because it is famous or has a GSoC label.

## Seven-day progression
1. Repository reconnaissance and project purpose.
2. Architecture and directory structure.
3. Execution flow and call tracing.
4. Dependencies, configuration, build and tooling.
5. Running tests and understanding test architecture.
6. Debugging one behaviour and mapping its failure path.
7. Produce an investigation dossier and newcomer contribution hypothesis.

## Deliverable structure
```text
investigation/
  report.md
  architecture-map.md
  execution-trace.md
  commands-run.md
  test-map.md
  contribution-hypothesis.md
```

## Evidence standard
Every important claim should point to evidence: a file path, symbol, command output, test, configuration entry or documented behaviour. Label assumptions as assumptions. If you cannot verify something, say so.
