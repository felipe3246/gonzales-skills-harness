# Quality gates: tools and thresholds

Detail for the soft quality gates in [../SKILL.md](../SKILL.md). Every gate
uses one tool order: the project's own tool, then the companion CLI, then
review without a measurement. The project's own tool is whatever the stack
already has (coverage, complexity/lint rules, duplication detectors, mutation
testing).

Uncle Bob's companion CLIs are optional: one that is missing from PATH or fails
to start counts as missing, and the gate moves to the next step. Do **not**
fail the workflow only because a companion CLI is missing from PATH. In the
action log, name each gate applied without a tool.

## Complexity / CRAP

- Target: keep each touched function under a CRAP-like threshold of **10**
  (or the project's documented limit).
- Tool order: the project's coverage + complexity reports; else
  [crapper](https://github.com/unclebob/crapper); else review of each touched
  function. See [Python coverage](#python-coverage) before running `crapper`.
- Reduce by splitting, by testing, or both. Case statements: only reduce when
  the split clarifies.

## Duplication

- Eliminate structural duplication at similarity **≥ 0.8** in code you touched
  or introduced.
- Tool order: the project's duplication detector; else
  [dryer](https://github.com/unclebob/dryer) or `jscpd`; else IDE dup findings
  or careful review.

## Mutation / dead code

- Cover the uncovered. Kill survivors. Delete dead code you own from this
  change.
- Tool order: the project's mutation tool; else
  [mutator](https://github.com/unclebob/mutator); else a strong coverage +
  review pass. See [Python coverage](#python-coverage) before running `mutator`.

## Python coverage

Default `crapper` and `mutator` runs execute the project's tests and can
use `pip` to install missing `coverage` and, when the project selects pytest,
missing `pytest` into the interpreter the coverage runner selects. The runner
looks for the project's `.venv/bin/python`, then `venv/bin/python`. Without
either, it uses the `python3` on `PATH`.

Unless the user asked for a default run, use `crapper --no-coverage` or
`crapper --use-existing-coverage` for complexity and `mutator --scan` to list
mutation sites, or ask first. `mutator --no-coverage` and
`mutator --use-existing-coverage` skip coverage generation and still run
mutation tests. The recorded runs used these two options and
`crapper --use-existing-coverage` with `coverage` already installed.
Installing software outside the project requires a user request.

Default `crapper`, `dryer` and `mutator` runs write under `.metrics/` in the
project. `crapper` and `mutator` also write under `target/`.
`crapper --no-coverage` and `crapper --use-existing-coverage` also write under
`.metrics/`. Remove that output as scratch unless the project keeps it.

## Scope

Refactoring under these gates stays **scoped to the area you changed** (see
guidelines: surgical changes). Do not clean the whole repository.
