# 001 — The port to Cyrius: Rust says which features, not which numbers

## Status: Accepted

## Context

vanaspati 1.0.1 is a Rust crate of 210 public functions, and 37 of its types have JSON. It is moving to
Cyrius 6.7.24. A port is usually checked by comparing it with the original. Here the original computes in f32, and some of
its constants differ from the sources it cites, so agreeing with it would carry its errors over.

## Decision

- The Rust crate, frozen in `rust-old/`, says **which features** the port has. It is read as text. No script, test or
  gate compiles or runs it, and no expected value comes from it.
- **Truth is exact mathematics and cited sources.** `scripts/truth/model.py` states every formula from its definition
  and evaluates it in MPFR, at 6800 and 7600 bits for the rows. It reads neither the Rust crate nor the port.
- The API is f64 throughout. 1.0.1 had f32, and f64 in the bridges.
- Names are `vanaspati_<name>`, types `Vanaspati<Name>`, enum values `VANASPATI_<ENUM>_<VARIANT>`. A method takes a
  pointer to its struct first.
- JSON is what serde_json wrote for the types of 1.0.1, so saved data still reads. A number that was NaN or infinite
  is the exception: it was written as `null`, which 1.0.1 does not read either.
- No dependency but the Cyrius standard library. 1.0.1 used hisab for one linear interpolation, which is written out
  here. That holds for the library itself; since 2.1.0 optional bridges stand on others ([ADR 004](004-bridges.md)).
- `soorat-compat` is no longer a feature: the drawing records are always there, and on x86_64 Linux `dce = true` drops
  what a program does not call. `logging` is the define `VANASPATI_LOGGING`.

## Consequences

- Every feature of 1.0.1 is here, and its tests' scenarios are carried over with their tolerances. `tests/golden.tcyr`
  holds every number to the error limit ([ADR 002](002-one-error-limit.md)).
- Numbers differ from 1.0.1's in f32's last digits, and in some places visibly. [ADR 003](003-accuracy-wins.md) says
  what decides them, and [the conflict register](../development/conflicts.md) has both values.
- `rust-old/` can be deleted when nobody needs to read it: nothing depends on it.
