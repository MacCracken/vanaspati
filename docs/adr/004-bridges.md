# 004 — The bridges: a bundle for each partner, and a core that needs none

## Status: Accepted

## Context

A plant lives in weather, on warm or frozen soil, under standing water. AGNOS has libraries for each: badal, ushma and
pravash. Up to 2.0.1 a program joined them to vanaspati itself, by plain numbers. Three things went wrong there. Units
were mixed up (kelvins, pascals and percent against degrees C, kPa and fractions), and gave numbers that looked right.
Numbers were rounded on the way, more than [the error limit](002-one-error-limit.md) lets a function round. And
what has to change on both sides at once, such as water that leaves the ground and enters the soil, was not conserved.

In Cyrius a dependency's bundle becomes part of every program that takes the library. hisab, under badal and ushma, is
4.4 MB of source.

## Decision

- **The core depends on the standard library alone**, as [ADR 001](001-cyrius-port.md) has it. No partner is in
  `dist/vanaspati.cyr`, and its code names none; comments say where a partner's unit is another.
- **A bridge is one file, one bundle and one feature** of `cyrius.cyml`, each with the same name: `src/<name>.cyr`,
  `dist/vanaspati-<name>.cyr`. The name says the subject and not the partner, as badal's bridges do.
- **The partners are optional dependencies at a tag.** `lib/` holds them, so that the suites run without a network.
- **There is a bridge only where a plain call cannot do it**: a partner's record is read or changed, a number would be
  rounded twice, or two records change together. Where everything exchanged is a plain number the unit is written in the
  function's comment, and [the guide](../guides/bridges.md) has the recipe. So garjan, jantu, hisab and pavan have none.
- **A bridge's functions are held to the one error limit**, from the numbers in the partner's record to the answer. What
  the partner made of its own inputs is the partner's.
- **A bridge never makes, steps or frees a partner's record**, so no refusal of the partner passes through vanaspati.
- **Core and bridges come from one tag.** A bridge uses the core's private functions.

## Consequences

- A program that takes the core vendors and compiles no partner. On x86_64 with `dce = true` one that uses nothing new
  has the same bytes as with 2.0.1. Without it, and on aarch64 and Windows, programs keep functions that they do not
  use, and so have the new ones.
- `cyrius distlib --all` ends with status 1: it compiles each bundle alone, and a bridge's needs the core's. It writes
  them all, and `cyrius distlib --check` ends with 0. What shows that no name is missing is `tests/bundles.cyr`, which
  the gates build from the bundles on three targets.
- `lib/` grows from 2.9 MB to 9.4 MB, and with it the clone of a tag that a consumer's `cyrius deps` keeps. The gates
  hold it to the partners' tags, which takes a network or cyrius's cache.
- A partner's new release is taken by hand: its tag in `cyrius.cyml` and in the guide, `cyrius.lock` deleted, `cyrius
  deps --features bridges`, the gates.
