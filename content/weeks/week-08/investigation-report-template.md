# Codebase Investigation Report

> Replace every placeholder with evidence from your checkout. Label claims as observed fact, inference or open question. Never include secrets or personal data.

## 0. Snapshot

- Repository URL:
- Default/base branch:
- Commit SHA inspected:
- Inspection date (UTC):
- Operating system and architecture:
- Shell:
- Python executable and version:
- Project runtime/dependency snapshot:
- Evidence for snapshot (`git rev-parse HEAD`, `python --version`):

## 1. Project overview

- Repository:
- Project purpose:
- Intended users:
- Licence:
- Main language/framework:
- Supported Python versions (`pyproject.toml` evidence):
- Evidence (paths/source lines):

## 2. Repository health, contribution workflow and policy

- Contribution guide and current policy summary:
- Discussion-first or issue-template requirements:
- PR template scope signals:
- Recent releases/commits and CI status (with dates):
- What is verified versus assumed:
- Limits of this assessment:
- Open questions:

## 3. Local environment and dependencies

- Official setup instructions and link:
- Actual commands used:
- Runtime dependencies (and evidence):
- Build requirements:
- Optional extras (and evidence):
- Development tooling (and evidence):
- Required ports/services (e.g., 8000/8001):
- Deviations and limitations:
- Safe environment record location (`environment.md`):

## 4. Architecture map

- Entry points:
- Major components table (responsibility, source path/symbol, collaborator, test evidence, confidence):
- Public versus internal boundaries:
- External I/O / transport boundaries:
- Data stores/services:
- Diagram (verified relationships only):
- Verified versus inferred parts:

## 5. Execution trace

- Focused test node ID / command:
- User action/input:
- Entry file/symbol:
- Validation:
- Main call path with observed values:
- Data transformations:
- Output/side effect:
- Error/redirect path:
- Evidence (source call site, runtime observation, probe/log):
- Observed versus inferred steps:

## 6. Test map

- Test framework and configuration location:
- Test layout:
- Fixtures and scopes/cleanup:
- Test doubles (`MockTransport`, local server, network marker):
- Normal-path test:
- Error-path test:
- Edge/parametrized test:
- Focused commands and exact results:
- What the inspected tests do not prove:
- Order-dependence risk identified:

## 7. Debugging / reproduction investigation

- Falsifiable problem statement:
- Minimal reproduction path and exact command:
- Expected behaviour and evidence source:
- Actual behaviour and output excerpt (redacted):
- Repeatability:
- Earliest divergence (source/runtime evidence):
- One-variable experiment and result:
- Classification (defect / expectation mismatch / environment issue / controlled simulation):
- What remains unknown:

## 8. Contribution shortlist (evidence-backed hypotheses)

For each candidate:

- Candidate area:
- Evidence today and source paths/links:
- Affected files/tests/docs to inspect:
- Clarity / scope / testability / prerequisites / alignment scores (1–3):
- Policy constraints checked:
- Reason to defer / uncertainty:
- Smallest safe next step (for example draft a discussion question — do not post automatically):

## 9. Handoff test

- Who performed the walkthrough (peer or clean-shell self-handoff):
- What they could reproduce from the dossier alone:
- First ambiguous step encountered:
- Instruction or evidence changed as a result:

## 10. Reflection

- Most useful discovery:
- Weakest-evidence claim and how to strengthen it:
- Biggest uncertainty:
- What I would inspect next:
