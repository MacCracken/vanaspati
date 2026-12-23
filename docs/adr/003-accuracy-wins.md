# 003 — Where 1.0.1 and the accurate value differ, and what is kept as it was

## Status: Accepted

## Context

1.0.1 differs from accurate values for three reasons: a constant is not what its cited source says, f32 arithmetic
lost digits, or the model itself is a simplification. Many of its constants have no source at all, and for some of
those a published number differs, often one that was measured for something else.

## Decision

- **A constant that a source gives** takes the source's value, when the documentation cites that source for it. The
  source was read, or the register says it was not.
- **What mathematics decides** (a limit, a cancellation, an overflow) takes the exact value.
- **A model documented as simplified stays as it is**, with its constants, even where a better one is known. The
  better one goes on [the roadmap](../development/roadmap.md) with both values, and comes in a release that says so.
- **Where the library is at odds with itself, it changes**: a unit that is not the one its record names, a probability
  that is none, a jump that nothing in nature or in the source makes. 2.2.0 did so in five functions. What takes the
  place of the old number follows the rule below where there is a source, and is the least change where there is none.
- **A number changes only** where a source states it for this very quantity, or where the source that 1.0.1 itself
  cites contradicts it. A number published for another quantity, another condition or a single species is no ground
  for a change: the share of the soil's water at which grain legumes transpire less does not say where photosynthesis
  slows.
- **A coefficient without a source stays**, and is called the library's own in its comment. Where a published number
  differs, both stand in the register, and the better model is on the roadmap. Coefficients that belong together, such
  as one for each type of mycorrhiza, change together or not at all.
- **A choice that none of this settles** is put to the maintainer with both values. None is open; the last was
  the shape of `windthrow_mortality`, in section 9 of the register.

The points that 2.0.0 left open are settled by these rules; the sources are in [the conflict
register](../development/conflicts.md), section 3:

| What | Settled as |
|---|---|
| The share of the plant-available water below which photosynthesis slows | 0.4, kept |
| The same for growth | 0.56, which was 0.6 |
| The length in the boundary layer's conductance | the caller gives the leaf's width, and the characteristic dimension, 0.72 of it, is taken inside |
| The sun's greatest declination | 23.44°, kept |
| What growth respires of the carbon set aside for it | 0.25, kept, and for seeds and fruits too, which had 0.35 |
| Clay's saturated conductivity | 14.4 mm/day, kept |

The register has every constant and formula that changed, and examples of each way in which f32 lost digits, with the
inputs, the earlier value and the accurate one. It also has the numbers that are kept although a published one
differs.

## Consequences

- Soil presets, saturated conductivity and reference evapotranspiration change visibly from 1.0.1 to 2.0.0, and the
  boundary layer, drought's effect on growth and the south's seasons from 2.0.0 to 2.0.1, and dry mass, upkeep in
  frost, windthrow and deaths of age from 2.1.0 to 2.2.0. Simulations tuned on earlier
  values may need tuning again; [the migration guide](../guides/migration-from-rust.md) says where.
- A change to a constant is a change of behaviour: it needs a source, a line in the register and one in the changelog.
- A number in the library is not a recommendation. Whoever needs a plant's or a place's own value passes it, or fills
  the record it stands in.
