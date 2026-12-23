# 002 — One error limit, below 1 ulp, by 128-bit integer arithmetic

## Status: Accepted

## Context

The library's goal is accuracy, with one error limit for every function, and results have to be identical on every
target. A chain of f64 operations meets neither. Its error grows with the formula and is unbounded where terms cancel,
and `exp`, `ln` and `sin` come from code that differs between machines.

## Decision

**The limit.** Every number a public function returns lies less than one unit in the last place (ulp) of an f64 from
the exact value of the documented model at the f64 arguments given, its coefficients taken as the exact decimals
written in the documentation. So it is one of the two f64s around the exact value, or that value itself when it is an
f64. The limit is the same for every function, for all finite arguments, and is **never raised**. A function that
misses it is wrong.

**The arithmetic.** Formulas are worked in `VanaspatiNum` (`src/num.cyr`), a floating-point number with a 128-bit
significand in two integer registers, and the result is rounded to an f64 once, at the end. `exp`, `ln`, `pow`, the
sine and the arc cosine are computed in it too. An operation errs by a few units of the last of the 128 bits, and an
exponential or a power by more as the result's exponent grows: by some hundreds of them at e^300, which is about 2^-118
of the result. The operations use integer instructions. The square root, the logarithm, the angle and the power of 2 in
an exponential begin with a guess in f64, whose error the integer steps then remove. So every target gives the same
bits.

**What a formula has to look after.** 128 bits are 75 more than an f64 has, and a difference of nearly equal terms can
use them up.

- A difference that would cancel by its form is written another way: `expm1` for 1 − e^−x, (k − x)/k for 1 − x/k.
- A product of two f64s fits 128 bits, so it is exact.
- A sum of several terms of mixed sign goes through `_vanaspati_sum`, a fixed-point number of up to 70 words. It holds
  any f64 and any product of two of them to the last bit, and rounds once.
- **The wide tier** (`src/wide.cyr`) is for a formula in which an exponential, or a longer product, can cancel against
  the rest: a plant's height beside the pole of its curve, self-thinning beside its limit, a pool of carbon or nitrogen
  of which nearly nothing is left, a stoma whose conductance has an intercept below 0, a day whose net radiation is
  nearly 0. When the sum has lost more than 60 of its 128 bits, the same formula is worked again in 4 words of 64 bits,
  and in 8, 16 and at last 40 until 100 good bits are left (Ziv's method). The 40 hold any sum of f64s. Where a pool
  gives nothing or all it holds, the sum has no exponential, and `_vanaspati_sum` has it exactly.
- Coefficients are integers over an integer, and the division comes last, so an exact tie is seen as one.
- State that changes daily (the soil's water, carbon and nitrogen) goes through the whole day unrounded.

**Jumps.** Where a model jumps at a ratio (a growth stage, half the critical wind speed), the ratio counts as the f64
nearest it, and is compared with the f64 nearest the documented threshold. That is what a caller who types such a
number means: 0.15 m of 1 m is 15%. On which side of the threshold the ratio falls is decided exactly. A threshold
that is itself no f64, such as the 45 °F of chilling hours, counts as the f64 nearest it.

**Small numbers.** A result below the least normal f64 is a subnormal one, within the same limit: an ulp is 2^-1074
there. Guards such as "0 or below" compare the bits of the f64s as whole numbers. So a host program may set the
processor's flush-to-zero or denormals-are-zero mode, and gets the same answers.

**Special values.**

- There is one NaN, 0x7FF8000000000000, and zero is always +0.
- A NaN argument gives NaN, except where 1.0.1's guards made a number of it, by `max`, `min`, a comparison or a test for
  NaN. There the port gives what the same guard gives, and the function's comment says what that is.
- What an endless store of water, carbon or nitrogen holds after a part of it has left is endless, and 0 after all of it
  has: what a very large one tends to. A second argument that is infinite may make it NaN.
- An enum value that is no variant is answered first, whatever the other arguments are: a number is NaN, a name is
  `""`, a yes or no is false, a kind (`vanaspati_event_to_growth_stage`, the kinds among a plant type's parameters) is
  -1, and a `_to_json` function returns `VANASPATI_ERR_INVALID_PARAMETER`.
- A day of the year is a whole number, held to 1 to 365. One past 65,535 either way is no day: a number is NaN, and a
  season -1. It is what an f64 passed for a day looks like.
- A count of elements below 0 or past 2^40 is no count: the answer is NaN, and nothing is read.

## Consequences

- **What is argued and what is measured.** The error of each operation, and the bits that the wide tier leaves, are
  argued in the comments of `src/num.cyr` and `src/wide.cyr`. That a function's whole error stays below the limit is
  measured, not proven: on 240 rows of arguments for each function that returns numbers and takes any, and on 400 other
  rows each in every gate run. [The state](../development/state.md) has the counts of answers. Before 2.0.1 every
  function was held to it on 4,000 rows more, 1,000,030 answers, with the same bits on the three targets. None of them
  misses it. The arithmetic of both widths has rows of its own, for `tests/num.tcyr` and `tests/wide.tcyr`.
  `scripts/truth/` makes them all anew, and has the digests of those that the suites read.
- **Rows drawn at random do not find a cancellation.** 2.0.0 claimed the limit and missed it in twelve functions, where
  their terms cancel; [the register](../development/conflicts.md) has the arguments, in section 5. So for such a
  function `scripts/truth/model.py` also draws arguments next to the place where its terms cancel or it jumps.
- Nearly every answer is also the f64 **nearest** the exact value. The exceptions found, a few in 100,000, are ties or
  near-ties decided by a term beyond 128 bits.
- **It is slow**, and this is accepted. At the benches' arguments, but for the one next to a root, a call takes from a
  few ns, for a look-up, to about 17 µs, for a soil's heat properties, where 1.0.1 took nanoseconds. Over an array it
  grows with the length. A year of daily carbon turnover takes 3.0 ms, against 9.4 µs. [The migration
  guide](../guides/migration-from-rust.md#speed) has more, `bench-history.csv` a run of every bench, and
  `rust-old/bench-history.csv` 1.0.1's.
- The wide tier takes longer, and an argument has to sit next to a root for it: 0.1 to 0.5 ms for a pool of which all
  but 2^-70 goes, at 120 °C and more, and 0.3 to 0.5 ms for a day's net radiation next to 0. The longest calls found
  take 14 ms, for the height beside the pole of a plant of 2^-1022 m; 20 ms, for a net radiation at 39 K, where the sun
  makes up for the loss of dry air exactly; and 23 ms, for pools of 10^300 and 10^-30 kg C/m² in one soil.
- The limit is about arithmetic. It says nothing of how well a model describes a plant; ADR 003 and the roadmap do.
