# Week 8 Revision — Reading an Unfamiliar Codebase

## Reconnaissance
- Read README, licence, contribution guide, code of conduct, changelog and CI.
- Stars alone do not establish project health.
- Verify claims against current source, tests and automation.
- Record unknowns instead of filling gaps with guesses.

## Architecture
- Find entry points: CLI, web routes, workers, public package API.
- Classify modules by responsibility, then verify through imports and calls.
- Map boundaries and data flow, not every file.
- Distinguish verified facts from inferred architecture.

## Execution tracing
- Pick one narrow, user-visible behaviour.
- Trace input → validation → logic → I/O → output.
- Track data shapes and error paths.
- Use go-to-definition, find references and call hierarchy.
- Confirm the active path; a plausible function name is not proof.

## Dependencies and configuration
- Inspect manifests, lock files, scripts and CI.
- Separate runtime and development dependencies.
- Find defaults, config files, environment variables and override precedence.
- Never record secret values.
- Know which files are generated.

## Tests
- Identify runner, layout, fixtures, test doubles and CI commands.
- Start with a focused test before the full suite.
- Tests are executable documentation, but can be incomplete or stale.
- Report exactly what ran and what failed/skipped.

## Debugging
- Reproduce before diagnosing.
- Record command, input, expected and actual result.
- Narrow to the earliest divergence.
- Use debugger/logging without exposing sensitive data.
- Keep experiments isolated and inspect `git diff`.

## Investigation report
- Back claims with paths, symbols, commands or test evidence.
- Label assumptions and unknowns.
- Candidate contribution areas are hypotheses, not promises.
- A small, verified map beats a giant speculative architecture diagram.

## Glossary
- **Entry point:** location where execution begins for a given interface.
- **Dependency:** external package or component a project relies on.
- **Fixture:** repeatable test setup or test data provider.
- **Mock:** test double that replaces a collaborator and can verify interactions.
- **Call path:** sequence of function/method calls for a behaviour.
- **Reproduction:** repeatable steps that demonstrate a reported behaviour.
- **Root cause:** underlying reason a failure occurs.
- **CI:** automated checks run by a continuous-integration system.
