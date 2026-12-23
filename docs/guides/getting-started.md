# Working on vanaspati

To use it, see the [README](../../README.md). To move from the Rust crate, see [the migration guide](migration-from-rust.md).

```sh
cyrius deps                             # fill lib/
python3 scripts/truth/gen.py            # write the truth rows, which tests/golden.tcyr reads
python3 scripts/truth/num.py            # and those of the arithmetic
cyrius test                             # every suite
bash scripts/gates.sh                   # everything, on three targets
```

## Adding a function

1. State the formula in `scripts/truth/model.py` from its source, with the range of each argument. Do not look at the
   code for it: this is what the code is held to.
2. Write it in its module, in `VanaspatiNum`, with the source and the units in its comment. Coefficients are integers
   over an integer, and the division comes last. [ADR 002](../adr/002-one-error-limit.md) lists what to look after.
3. `python3 scripts/truth/gen.py` writes the rows, the dispatch and the digest. The digest is committed.
4. `cyrius test tests/golden.tcyr`, then a suite in `tests/<module>.tcyr` for what the function means.
5. `cyrius distlib`, `bash scripts/gates.sh`, and a line in the changelog.

A sweep with other arguments:

```sh
python3 scripts/truth/gen.py --rows 1000 --seed any --out build/sweep.bin
cyrius test -D VANASPATI_SWEEP tests/golden.tcyr
```
