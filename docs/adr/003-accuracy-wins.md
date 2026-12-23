# 003 — Where 1.0.1 and the accurate value differ, and what is kept as it was

## Status: Accepted; four points are open, in the register

## Context

1.0.1 differs from accurate values for three reasons: a constant is not what its cited source says, f32 arithmetic lost
digits, or the model itself is a simplification.

## Decision

- **A constant that a source gives** takes the source's value, when the documentation cites that source for it. The source
  was read, or the register says it was not.
- **What mathematics decides** (a limit, a cancellation, an overflow) takes the exact value.
- **A model documented as simplified stays as it is**, with its constants, even where a better one is known. The better
  one goes on [the roadmap](../development/roadmap.md) with both values.
- **A constant that no source settles** stays, and is put to the maintainer with both values.

Every case is in [the conflict register](../development/conflicts.md), with the inputs, 1.0.1's value and the
accurate one.

## Consequences

- Soil presets, saturated conductivity and reference evapotranspiration change visibly. Simulations tuned on 1.0.1's
  values may need tuning again; [the migration guide](../guides/migration-from-rust.md) says where.
- A change to a constant is a change of behaviour: it needs a source, a line in the register and one in the changelog.
