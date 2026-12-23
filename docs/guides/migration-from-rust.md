# Moving from the Rust crate 1.0.1 to 2.0.0

The Cyrius port, 2.0.0, has every feature of 1.0.1. The numbers are more accurate, and some differ visibly:
[the conflict register](../development/conflicts.md) has each with both values.

## Getting it

It needs Cyrius 6.7.24 or later. Name the bundle in `cyrius.cyml`; `dce = true` leaves out what the program never calls.

```toml
[build]
dce = true

[deps.vanaspati]
git = "https://github.com/MacCracken/vanaspati.git"
tag = "2.0.0"
modules = ["dist/vanaspati.cyr"]
```

```cyrius
include "dist/vanaspati.cyr"

fn main() {
    alloc_init();
    var oak: VanaspatiGrowthModel = vanaspati_growth_model_oak();
    var height: f64 = vanaspati_growth_model_height_at_day(&oak, 365.0);       # m
    var soil: VanaspatiSoilWater = vanaspati_soil_water_loam();
    var day: VanaspatiWaterFluxes = vanaspati_daily_water_balance(&soil, 10.0, 3.0, 2.0);
    if (height > 0.6 && day.rainfall_mm == 10.0) { println("ready"); }
    return 0;
}

var r = main();
sys_exit_group(r);
```

| 1.0.1 | Now |
|---|---|
| feature `logging` | `-D VANASPATI_LOGGING`, and `sakshi` among your stdlib modules |
| feature `soorat-compat` | always there; unused code is dropped by `dce` |
| dependencies hisab, serde, thiserror, tracing | the Cyrius standard library alone |
| published on crates.io | a git tag; the release workflow no longer publishes a crate |

## Names and shapes

| 1.0.1 | Now |
|---|---|
| `photosynthesis_rate(..)` | `vanaspati_photosynthesis_rate(..)` |
| `GrowthModel::oak()` | `vanaspati_growth_model_oak()`, a struct by value |
| `oak.height_at_day(d)` | `vanaspati_growth_model_height_at_day(&oak, d)` |
| `Season::Winter` | `VANASPATI_SEASON_WINTER`, a whole number |
| `f32` arguments, fields and results | `f64` everywhere |
| `&[f32]` | a pointer to f64s and how many there are |
| a tuple of two or three | several returned values: `var pmax, alpha, t = ..` |
| a tuple of four, from `biomass_removal` and the like | `VanaspatiOrgans { leaf; stem; root; reproductive }` |
| `String`, `Vec` in the drawing records | `VanaspatiBuf`; call the record's `_init` before use and `_drop` after |
| `allelopathic_input` | `vanaspati_daily_input`, its name in the module |
| `serde_json::to_string(&x)` | `vanaspati_<type>_to_json(&x, &buf)`, which appends |
| `serde_json::from_str(s)` | `vanaspati_<type>_from_json(&x, text, length, &err)`; a refusal leaves `x` as it was |
| `VanaspatiError` | a code, `VANASPATI_ERR_..`, with a `VanaspatiError` record for the message |
| `RUST_LOG`-style filter in `VANASPATI_LOG` | a level, or `vanaspati=<level>`; no other targets |
| `leaf_width_m` in the boundary-layer functions | `leaf_dimension_m`: about 0.72 of the width. The formula is the same |

JSON saved by 1.0.1 reads, and its f32 numbers read as the decimals written.

## Numbers that need a look

**Soil.** Loam holds 140 mm between field capacity and wilting point in 1 m, where it had 150. Clay loam has 140 and
clay 120, where they had 140 and 130. Sand's saturation is up, and sandy loam's field capacity down. Water balances,
drought factors and nitrogen's mineralization move with them. A `SoilWater` that was saved keeps its own numbers.

**Infiltration.** The saturated conductivity of sand is 3.4 times 1.0.1's and clay's is 0.72 of it, so runoff changes the
same way.

**Reference evapotranspiration** moves by up to 1%, up or down.

**Tests that compare for equality** with a number from 1.0.1 will fail in the seventh digit. Compare with the exact value.

**Sentinels.** `surface_resistance` with nothing open is infinity, not the greatest f32; `penman_monteith_et` takes it, and gives 0.

**Values that were 0** because f32 underflowed or cancelled may be tiny instead. Test `x < 1e-12`, not `x == 0`.

**Bad input.** An enum value that is no variant gives NaN; Rust's types ruled it out.

## Speed

A call takes 1 to 100 µs, where it took nanoseconds: the arithmetic has 128 bits and uses integers, so that every target
gives the same bits ([ADR 002](../adr/002-one-error-limit.md)).

| | 1.0.1 | Now |
|---|---|---|
| `photosynthesis_rate` | 5 ns | 4.9 µs |
| `reference_et` | 13 ns | 9.8 µs |
| `daylight_hours_at` 45° N | 31 ns | 40 µs |
| a year of `daily_water_balance` | 5.4 µs | 1.4 ms |
| a year of `daily_som_turnover` | 9.4 µs | 4.9 ms |

The least time of seven windows on a busy host, against criterion's figure for 1.0.1. A game with thousands of plants
should update them in turns, a day's step at a time, and keep the results rather than ask again in every frame.
