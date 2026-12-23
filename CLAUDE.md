# Vanaspati — Claude Code Instructions

## Project Identity

**Vanaspati** (वनस्पति — Sanskrit: lord of the forest, plant/tree) — botany and plant behavior engine for growth, photosynthesis, seasonal cycles, and ecosystems

- **Type**: Cyrius library, consumed as `dist/vanaspati.cyr`, with a bundle for each optional bridge; a port of the Rust crate 1.0.1
- **License**: GPL-3.0
- **Toolchain**: Cyrius 6.7.24, pinned in `cyrius.cyml`
- **Version**: 2.2.0

## Consumers

kiran (game engine), joshua (ecosystem simulation), garjan (sound synthesis), jantu (creature AI)

**Depends on**: the Cyrius standard library alone. The bridges, `[lib.<name>]` in `cyrius.cyml`, stand on badal, ushma and pravash, each at a tag (`docs/adr/004-bridges.md`)

**Modules**: the list is `[lib] modules` in `cyrius.cyml`; `docs/architecture/overview.md` says what each holds

## Accuracy (the goal of this library)

- **Truth is exact mathematics and cited sources, never an implementation's output**: not the Rust crate's, not the port's own.
- **One error limit for every function, never raised**: less than 1 ulp from the exact value of the documented model (`docs/adr/002-one-error-limit.md`).
- **Results are identical on every target.** Slower is acceptable.
- Models documented as simplified stay as they are; better ones go on the roadmap. Every conflict goes to the maintainer with both values, and into `docs/development/conflicts.md`.
- Formulas are worked in `VanaspatiNum` (`src/num.cyr`) and rounded once: integers over an integer, dividing last; `_vanaspati_sum` for three or more terms of mixed sign.
- A new function needs its definition in `scripts/truth/model.py`, written from the source and not from the code; then `python3 scripts/truth/gen.py`. A bridge's is in `scripts/truth/<bridge>.py`.
- `rust-old/` is frozen: read it as text, never build it for a check.

## Development Process

### P(-1): Scaffold Hardening (before any new features)

0. Read roadmap, CHANGELOG, and open issues — know what was intended before auditing what was built
1. Test + benchmark sweep of existing code
2. Cleanliness check: `bash scripts/gates.sh` (the lock, the truth rows, build and bundle, the suites on three targets, fmt, lint, docs, fuzzing, coverage, benches)
3. Get baseline benchmarks (`./scripts/bench-history.sh`)
4. Internal deep review — gaps, optimizations, security, logging/errors, docs
5. External research — domain completeness, missing capabilities, best practices, world-class accuracy
6. Cleanliness check — must be clean after review
7. Additional tests/benchmarks from findings
8. Post-review benchmarks — prove the wins
9. Repeat if heavy

### Work Loop (continuous)

1. Work phase — new features, roadmap items, bug fixes
2. Cleanliness check: `bash scripts/gates.sh` (the lock, the truth rows, build and bundle, the suites on three targets, fmt, lint, docs, fuzzing, coverage, benches)
3. Test + benchmark additions for new code
4. Run benchmarks (`./scripts/bench-history.sh`)
5. Internal review — performance, memory, security, throughput, correctness
6. Cleanliness check — must be clean after audit
7. Deeper tests/benchmarks from audit observations
8. Run benchmarks again — prove the wins
9. If audit heavy → return to step 5
10. Documentation — update CHANGELOG, roadmap, docs
11. Version check — `VERSION` (which `cyrius.cyml` reads), this file, the bundle and the recipe all in sync: `./scripts/version-bump.sh`
12. Return to step 1

### Task Sizing

- **Low/Medium effort**: Batch freely — multiple items per work loop cycle
- **Large effort**: Small bites only — break into sub-tasks, verify each before moving to the next. Never batch large items together
- **If unsure**: Treat it as large. Smaller bites are always safer than overcommitting

### Refactoring

- Refactor when the code tells you to — duplication, unclear boundaries, performance bottlenecks
- Never refactor speculatively. Wait for the third instance before extracting an abstraction
- Refactoring is part of the work loop, not a separate phase. If a review (step 5) reveals structural issues, refactor before moving to step 6
- Every refactor must pass the same cleanliness + benchmark gates as new code

### Key Principles

- **Never skip benchmarks.** Numbers don't lie. The CSV history is the proof.
- **Tests + benchmarks are the way.** Minimum 80%+ coverage target.
- **Own the stack.** If an AGNOS library does it, depend on that rather than on something outside.
- **No magic.** Every operation is measurable, auditable, traceable.
- **`#must_use`** on all pure functions, and a doc comment on every function.
- **Borrow when you can, allocate only when you must.** Only JSON, messages and the drawing records allocate.
- **Optional parts behind a define** — consumers pull only what they need.
- **An event for every operation** (`_vanaspati_trace`), compiled with `-D VANASPATI_LOGGING`.
- **Library code never ends the program** — it returns error codes, documented numbers or NaN.
- **Units in comments** — always annotate physical quantities (meters, kg, Newtons, radians, mol, W/m2).

## DO NOT

- **Do not commit or push** — the user handles all git operations (commit, push, tag)
- **NEVER use `gh` CLI** — use `curl` to GitHub API only
- Do not add unnecessary dependencies — keep it lean
- Do not exit or abort in library code
- Do not skip benchmarks before claiming performance improvements
- Do not commit `build/` or `tests/golden/`; `lib/`, `cyrius.lock` and `dist/` are committed
- Do not edit `lib/` or `dist/` by hand: `cyrius deps --features bridges` and `cyrius distlib --all` write them. `--all` exits 1, since a bridge does not compile alone; `cyrius distlib --check` must exit 0. Never `distlib` with `--features`

## Documentation Structure

```
Root files (required):
  README.md          — quick start, features, dependency stack, consumers, license
  CHANGELOG.md       — per-version changes (Added/Changed/Fixed/Removed)
  CLAUDE.md          — this file (development process, principles, DO NOTs)
  CONTRIBUTING.md    — fork, branch, gates, PR workflow
  SECURITY.md        — supported versions, scope, reporting
  CODE_OF_CONDUCT.md — Contributor Covenant
  LICENSE            — GPL-3.0

docs/ (required):
  architecture/
    overview.md      — module map, data flow, consumers, dependency stack
  development/
    roadmap.md       — planned work alone, by release line (2.3.x to 2.x.x); what is done goes to CHANGELOG.md

docs/ (when earned — not scaffolded empty):
  adr/
    NNN-title.md     — architectural decision records (when non-obvious choices are made)
  development/
    threat-model.md  — attack surface, mitigations (when security-relevant)
    dependency-watch.md — deps to monitor for updates/CVEs
  guides/
    usage.md         — patterns, philosophy, code examples
    testing.md       — test count, coverage, testing patterns

ADR format:
  # NNN — Title
  ## Status: Accepted/Superseded
  ## Context: Why this decision was needed
  ## Decision: What we chose
  ## Consequences: Trade-offs, what changes
```

## CHANGELOG Format

Follow [Keep a Changelog](https://keepachangelog.com/):

```markdown
# Changelog

## [Unreleased]
### Added — new features
### Changed — changes to existing features
### Fixed — bug fixes
### Removed — removed features
### Security — vulnerability fixes
### Performance — benchmark-proven improvements (include numbers)

## [X.Y.Z] - YYYY-MM-DD
### Added
- **module_name** — what was added and why
### Changed
- item: old behavior → new behavior
### Fixed
- issue description (root cause → fix)
### Performance
- benchmark_name: before → after (−XX%)
```

Rules:
- Every PR/commit that changes behavior gets a CHANGELOG entry
- Performance claims MUST include benchmark numbers
- Breaking changes get a **Breaking** section with migration guide
- Group by module when multiple changes in one release
- Link to ADR if a change was driven by an architectural decision
