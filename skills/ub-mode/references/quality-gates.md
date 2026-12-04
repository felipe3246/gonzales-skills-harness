# Quality gates: tools and thresholds

Detail for the soft quality gates in [../SKILL.md](../SKILL.md). Prefer the
project's own gates when they exist. When Uncle Bob's companion CLIs are
installed, use them; otherwise apply the same *intent* with whatever the stack
already has (coverage, complexity/lint rules, duplication detectors, mutation
testing). Do **not** fail the workflow only because a companion CLI is missing
from PATH.

## Complexity / CRAP

- Target: keep each touched function under a CRAP-like threshold of **10**
  (or the project's documented limit).
- Tool preference: [crapper](https://github.com/unclebob/crapper) if available;
  else project coverage + complexity reports.
- Reduce by splitting, by testing, or both. Case statements: only reduce when
  the split clarifies.

## Duplication

- Eliminate structural duplication at similarity **≥ 0.8** in code you touched
  or introduced.
- Tool preference: [dryer](https://github.com/unclebob/dryer) if available;
  else `jscpd` / IDE dup findings / careful review.

## Mutation / dead code

- Cover the uncovered. Kill survivors. Delete dead code you own from this
  change.
- Tool preference: [mutator](https://github.com/unclebob/mutator) if available;
  else the project's mutation tool or a strong coverage + review pass.

## Scope

Refactoring under these gates stays **scoped to the area you changed** (see
guidelines: surgical changes). Do not clean the whole repository.
