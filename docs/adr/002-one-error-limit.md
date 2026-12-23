# 002 — One error limit, below 1 ulp, by 128-bit integer arithmetic

## Status: Accepted

## Context

The library's goal is accuracy, with one error limit for every function, and results have to be identical on every
target. A chain of f64 operations meets neither. Its error grows with the formula and is unbounded where terms cancel, and
`exp`, `ln` and `sin` come from code that differs between machines.

## Decision

**The limit.** Every number a public function returns lies less than one unit in the last place (ulp) of an f64 from the
exact value of the documented model at the f64 arguments given, its coefficients taken as the exact decimals written in
the documentation. So it is one of the two f64s around the exact value, or that value itself when it is an f64. The limit
is the same for every function, for all finite arguments, and is **never raised**. A function that misses it is wrong.

**The arithmetic.** Formulas are worked in `VanaspatiNum` (`src/num.cyr`), a floating-point number with a 128-bit
significand in two integer registers, and the result is rounded to an f64 once, at the end. `exp`, `ln`, `pow`, the
sine and the arc cosine are computed in it too. Only integer instructions are used, but for an f64 first guess whose
error is then removed, so every target gives the same bits.

**What a formula has to look after.**

- A difference that could cancel by its form is rewritten: `expm1` for 1 − e^−x, (k − x)/k for 1 − x/k.
- A sum of three or four terms of mixed sign goes through `_vanaspati_sum`, a fixed-point accumulator that rounds once.
- Coefficients are integers over an integer, and the division comes last, so an exact tie is seen as one.
- Where a model jumps (a season's first day, half the critical wind speed), the quantity is rounded to an f64 and compared
  with the f64 nearest the documented threshold, which is what a caller who types that number means.
- State that changes daily (the soil's water, carbon and nitrogen) goes through the whole day unrounded.

**Special values.** There is one NaN, 0x7FF8000000000000, and zero is +0. A NaN argument gives NaN, except where 1.0.1's
guards (`max`, `min`, `clamp`) turned it into a number: there the port gives the same number. An enum value that is no
variant gives NaN.

## Consequences

- Measured, not proven: each function is held to the limit at 240 committed rows and 400 more in every gate run, and was
  at up to 1400 in wider sweeps. No answer has missed it. The arithmetic itself is checked at 27,124 arguments of its own.
- Nearly every answer is also the f64 **nearest** the exact value. The exceptions found, a few in 100,000, are ties or
  near-ties decided by a term some 10^-300 in size, beyond 128 bits.
- It is slow: 1 to 100 µs a call where 1.0.1 took nanoseconds. A year of daily carbon turnover takes about 5 ms, against
  9.4 µs. `bench-history.csv` has the figures. This is accepted.
- The limit is about arithmetic. It says nothing of how well a model describes a plant; ADR 003 and the roadmap do.
