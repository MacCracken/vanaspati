# Working on vanaspati

To use it, see the [README](../../README.md). To move from the Rust crate, see [the migration guide](migration-from-rust.md).

```sh
cyrius deps --features bridges          # write lib/ again, at the versions pinned
python3 scripts/truth/gen.py            # write the truth rows, which the golden suites read
python3 scripts/truth/num.py            # those of the arithmetic
python3 scripts/truth/wide.py           # and those of the wide arithmetic
cyrius test                             # every suite
bash scripts/gates.sh                   # everything, on three targets
```

## Adding a function

1. State the formula in `scripts/truth/model.py` from its source, with the range of each argument; a bridge's in
   `scripts/truth/<bridge>.py`. Do not look at the code for it: this is what the code is held to.
2. Write it in its module, in `VanaspatiNum`, with the source and the units in its comment. Coefficients are integers
   over an integer, and the division comes last. [ADR 002](../adr/002-one-error-limit.md) lists what to look after.
3. `python3 scripts/truth/gen.py` writes the rows, the dispatch and the digest. The digest is committed.
4. `cyrius test tests/golden.tcyr`, or `tests/golden_<bridge>.tcyr`, then tests in `tests/<module>.tcyr` for what the
   function means.
5. A row in `tests/guards.cyr` for what it makes of NaN, the infinities, 0 and -1. An operation sends an event with
   `_vanaspati_trace`, which has a row in `tests/logging.tcyr`. The suites fail while a function has no row in the one or
   an event none in the other. Thresholds go into `tests/edges.tcyr`.
   A bridge has all three in `tests/<bridge>.tcyr`.
6. `cyrius distlib --all`, which exits 1 since a bridge does not compile alone, `bash scripts/gates.sh`, and a line in
   the changelog. The gate prints how many assertions and answers there are now: put the numbers into
   [state.md](../development/state.md).

A function that returns no number of its own, a codec or a preset, is named in `OTHER` in `scripts/truth/gen.py` instead.

A sweep with other arguments:

```sh
python3 scripts/truth/gen.py --rows 1000 --seed any --out build/sweep.bin
cyrius test -D VANASPATI_SWEEP tests/golden.tcyr
```
