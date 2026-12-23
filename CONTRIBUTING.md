# Contributing to Vanaspati

## Quick Start

```bash
git clone https://github.com/MacCracken/vanaspati.git
cd vanaspati
bash scripts/gates.sh
```

## Workflow

1. Fork and create a feature branch from `main`
2. Write code + tests
3. Run `bash scripts/gates.sh` (every check must pass)
4. Run `bash scripts/bench-history.sh "what changed"` if the speed may have changed
5. Update CHANGELOG.md
6. Open a PR against `main`

## Code Standards

- `cyrius fmt` and `cyrius lint` — no exceptions, no warnings, 120 columns
- `#must_use` on all pure functions, and a comment on every function
- Library code never ends the program
- Less than 1 ulp from the exact value of the documented model, for every function ([ADR 002](docs/adr/002-one-error-limit.md)). The limit is never raised
- A new formula comes with its source and its definition in `scripts/truth/model.py`, written from the source
- A changed constant comes with its source, and a line in [the conflict register](docs/development/conflicts.md)
- Units in comments for all physical quantities
- Minimum 80% test coverage target

## Running Checks

```bash
bash scripts/gates.sh                  # everything, as CI does; logs in build/gates/
python3 scripts/truth/gen.py           # write the truth rows, which the suites read
cyrius test tests/water.tcyr           # one suite (--aarch64, --win, --bounds)
cyrius fmt src/water.cyr               # format a file in place
cyrius distlib                         # build dist/ again after a change in src/
```

You need Cyrius 6.7.24, Python 3 with the system's MPFR (`libmpfr6`), `qemu-aarch64` and `wine`.

## Commit Messages

- Use imperative mood: "add growth model" not "added growth model"
- Keep the first line under 72 characters
- Reference issues when applicable

## License

By contributing, you agree that your contributions will be licensed under the GPL-3.0 license.
