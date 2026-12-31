# Moving from the Rust crate 1.0.1, and between releases of 2.x

The Cyrius port has every feature of 1.0.1. The numbers are more accurate, and some differ visibly:
[the conflict register](../development/conflicts.md) has them with both values. Whoever has 2.0.0 needs only
the last two sections, [from 2.0.0](#from-200-to-201) and [from 2.1.0](#from-210-to-220), and whoever has 2.0.1 or 2.1.0
the last.

## Getting it

It needs Cyrius 6.7.24 or later. Name the bundle in `cyrius.cyml`. On x86_64 Linux `dce = true` leaves out what the
program never calls: the one below has some 70 KB. For aarch64 and Windows that toolchain only blanks it, and a program
stays at about 1.1 MB.

```toml
[build]
dce = true

[deps.vanaspati]
git = "https://github.com/MacCracken/vanaspati.git"
tag = "2.2.1"
modules = ["dist/vanaspati.cyr"]
```

```cyrius
include "lib/vanaspati.cyr"        # `cyrius build` puts the tag's bundle there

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
| feature `soorat-compat` | always there |
| dependencies hisab, serde, thiserror, tracing | the Cyrius standard library alone |
| published on crates.io | a git tag; the release workflow no longer publishes a crate |

## Names and shapes

A function's name is `vanaspati_` and its name in 1.0.1, a method's has its type's name between them, and the table has
the exceptions. What a function does, its units and what it makes of a bad argument stand in the comment above it, in
`src/` and in the bundle: that comment is the reference.

| 1.0.1 | Now |
|---|---|
| `photosynthesis_rate(..)` | `vanaspati_photosynthesis_rate(..)` |
| `GrowthModel::oak()` | `vanaspati_growth_model_oak()`, a struct by value |
| `oak.height_at_day(d)` | `vanaspati_growth_model_height_at_day(&oak, d)` |
| `Season::Winter` | `VANASPATI_SEASON_WINTER`, a whole number |
| `f32` arguments, fields and results | `f64` |
| `u16`, `usize`, enums | whole numbers: a day of the year, a count, a variant. Do not pass an f64 for one: the compiler takes it, and what arrives is its bits |
| `&[f32]` | a pointer to f64s and how many there are |
| a tuple of two or three | several returned values: `var pmax, alpha, t = ..` |
| a tuple of four, from `biomass_removal` and the like | `VanaspatiOrgans { leaf; stem; root; reproductive }` |
| `String`, `Vec` in the drawing records | `VanaspatiBuf`; call the record's `_init` before use and `_drop` after |
| `allelopathic_input` | `vanaspati_daily_input`, its name in the module |
| `allelopathic_production_rate` | `vanaspati_production_rate`, the same |
| `logging::init()` | `vanaspati_log_init()`, with `-D VANASPATI_LOGGING` |
| `EcosystemMap.dimensions: [usize; 2]` | the fields `nx` and `ny`; JSON keeps `dimensions` |
| `SeasonalColor.foliage_rgb: [f32; 3]` | the fields `red`, `green` and `blue`; JSON keeps `foliage_rgb` |
| `serde_json::to_string(&x)` | `vanaspati_<type>_to_json(&x, &buf)`, which appends; for an enum the value itself, `vanaspati_season_to_json(season, &buf)` |
| `serde_json::from_str(s)` | `vanaspati_<type>_from_json(&x, text, length, &err)`; a refusal leaves `x` as it was |
| `VanaspatiError` | a code, `VANASPATI_ERR_..`, with a `VanaspatiError` record for the message |
| events of the target `vanaspati::<module>` | events that begin `vanaspati: <module>: ` |
| `RUST_LOG`-style filter in `VANASPATI_LOG` | a level, or `vanaspati=<level>`; no other targets |

### JSON

JSON saved by 1.0.1 reads, and its f32 numbers read as the decimals written. Two things do not: a number that was NaN
or infinite, which was written as `null` and which 1.0.1 does not read either, and a map's dimension of 2^63 or more,
since a whole number here has a sign. In a field the type has not, nesting past 128 levels, half a surrogate pair and
bytes that are not UTF-8 are refused, where serde_json passes over them.

A writer appends to a `VanaspatiBuf`, and a reader takes the text's address and length. Both return a code, and a
`VanaspatiError` has the message:

```cyrius
include "lib/vanaspati.cyr"

fn main() {
    alloc_init();
    var text: VanaspatiBuf;
    var err: VanaspatiError;
    vanaspati_buf_init(&text, 0);                          # 0: memory from the freelist
    vanaspati_error_init(&err, 0);

    # Writing appends to the buffer.
    var oak: VanaspatiGrowthModel = vanaspati_growth_model_oak();
    if (vanaspati_growth_model_to_json(&oak, &text) != VANASPATI_ERR_NONE) { return 1; }

    # Reading fills the record. text.ptr and text.len are the text's bytes.
    var back: VanaspatiGrowthModel;
    if (vanaspati_growth_model_from_json(&back, text.ptr, text.len, &err) != VANASPATI_ERR_NONE) { return 1; }

    # A refusal gives a code and leaves the record as it was.
    var bad = "{\"max_height\":null}";
    if (vanaspati_growth_model_from_json(&back, bad, strlen(bad), &err) != VANASPATI_ERR_DESERIALIZE) { return 1; }
    text.len = 0;
    if (vanaspati_error_display(&err, &text) != VANASPATI_ERR_NONE) { return 1; }
    # text holds: deserialize error: max_height: expected a number

    if (back.max_height == 25.0 && text.len > 0) { println("ready"); }
    vanaspati_buf_drop(&text);
    vanaspati_error_drop(&err);
    return 0;
}

var r = main();
sys_exit_group(r);
```

## Numbers that need a look

**Soil.** Loam holds 140 mm between field capacity and wilting point in 1 m, where it had 150. Clay loam has 140 and
clay 120, where they had 140 and 130. Sand's saturation is up, and sandy loam's field capacity down. Water balances,
drought factors and nitrogen's mineralization move with them. A `SoilWater` that was saved keeps its own numbers.

**Infiltration.** The saturated conductivity of sand is 3.4 times 1.0.1's and clay's is 0.72 of it, so runoff changes
the same way.

**Reference evapotranspiration** moves by up to 1%, up or down.

**The boundary layer's conductance** is 17.9% above 1.0.1's. The argument is the leaf's width, as 1.0.1 calls it, and
the characteristic dimension, 0.72 of that, is taken inside.

**Growth under drought** slows below 0.56 of the plant-available water, where it did below 0.6. **Seeds and fruits**
respire 0.25 of the carbon set aside for them, where they had 0.35. **The south's seasons** begin on the north's days,
up to three days from 1.0.1's. **Drainage for a part of a day** is exponential, and more than 1.0.1's straight line.

**Tests that compare for equality** with a number from 1.0.1 will fail in the seventh digit. Compare with the exact
value.

**Sentinels.** `surface_resistance` with nothing open is infinity, not the greatest f32; `penman_monteith_et` takes it,
and gives 0.

**Values that were 0** because f32 underflowed or cancelled may be tiny instead. Test `x < 1e-12`, not `x == 0`.

**Bad input.** Rust's types ruled out a value that is no variant. Here a number is NaN for one, whatever the other
arguments are; `vanaspati_event_to_growth_stage` gives -1 and `vanaspati_event_reached` false, a name is `""`, and a
`_to_json` function returns `VANASPATI_ERR_INVALID_PARAMETER`. A day past 65,535 either way gives NaN, or -1 for a
season, and a count of elements below 0 or past 2^40 NaN. A soil type held in a `VanaspatiSoilWater` matters only where
it is used: with one that is no variant the daily water balance is NaN when water stands above field capacity.

## Speed

At the benches' arguments a call of the core takes from a few ns, for a look-up, to about 13 µs, for a formula with
sines; over an array it grows with the length (57 µs for the diversity of 20 species). In 1.0.1 it took nanoseconds. The
arithmetic has 128 bits and uses integers, so that every target gives the same bits ([ADR
002](../adr/002-one-error-limit.md)).

| | 1.0.1 | 2.0.0 | 2.0.1 |
|---|---|---|---|
| `photosynthesis_rate` | 5 ns | 9.0 µs | 2.3 µs |
| `reference_et` | 13 ns | 17.9 µs | 6.1 µs |
| `daylight_hours_at` 45° N | 31 ns | 76 µs | 11 µs |
| a year of `daily_water_balance` | 5.4 µs | 2.4 ms | 1.9 ms |
| a year of `daily_som_turnover` | 9.4 µs | 8.5 ms | 3.0 ms |

2.0.0 and 2.0.1 ran in turns on one busy host, twelve times each, and these are the medians; on a quiet one both are
faster. 1.0.1's are criterion's figures, from `rust-old/bench-history.csv`. A game with thousands of plants should update
them in turns, a day's step at a time, and keep the results rather than ask again in every frame.

## From 2.0.0 to 2.0.1

What a caller has to do comes first. Every other number is the same as 2.0.0's, but where 2.0.0 missed its error limit;
[the register](../development/conflicts.md) has those, in section 5, and the source of each change below.

**A leaf's width, and not its dimension.** `vanaspati_boundary_layer_conductance` and
`vanaspati_wind_to_boundary_conductance` take `leaf_width_m` where they took `leaf_dimension_m`, and take 0.72 of it
inside. Nothing in the compiler notices. **Pass the leaf's width.** Whoever goes on passing 0.72 of it gets 17.9% too
much, and whoever passed the width to 2.0.0 got 15.1% too little. For a plate, a needle or a stem of a known length
along the wind, pass that length divided by 0.72.

**Results that may not be dropped.** The JSON functions, the three daily balances, the functions that put water or
nitrogen in and take it out, and those that fill or copy a drawing record are `#must_use`. A call whose result is not
used compiles with a warning: keep the result in a variable, or test the code.

**Values that differ**

| What | 2.0.0 | 2.0.1 | What to do |
|---|---|---|---|
| `vanaspati_boundary_layer_conductance(2.0, 0.05)` (mol/m²/s) | 0.9297096320895035 | 1.095673308974897 | Pass the width, as above |
| Growth under drought, `vanaspati_water_stress_growth_factor(0.3)` and `vanaspati_soil_water_to_growth_stress(0.3)` | 0.5 | 0.5357142857142857 | Tune again what was tuned on it. It slows below 0.56 of the plant-available water, and did below 0.6 |
| `vanaspati_growth_respiration_fraction(true)` | 0.35 | 0.25 | For seeds rich in oil or protein, use your own share |
| `vanaspati_seed_profile_dandelion` | 0.001 g, 0.3 m/s | 0.00063 g, 0.39 m/s | Its mass gives longer flights: 11.4 m where it gave 9.9, from 1 m up in 5 m/s |
| `vanaspati_soil_water_drain` for a part of a day: sand, 100 mm above field capacity, half a day (mm) | 30 | 36.754446796632415 | Nothing: the parts of a day add up to the day, whose drainage is as it was |
| `vanaspati_season_from_day_latitude` in the south | seasons from days 83, 174, 263 and 355 | from days 80, 172, 265 and 356 | Look for a day written into a program or a test: on days 80 to 82, 172, 173, 263, 264 and 355 the season is another. `vanaspati_seasonal_color_at_day` follows |

**Arguments that make no sense**

| Argument | 2.0.0 | 2.0.1 |
|---|---|---|
| A temperature of -273 °C or below in `vanaspati_penman_monteith_et` and `vanaspati_reference_et`, or a pressure below 0 in the first | a meaningless number, infinity among them | 0 |
| A share above 1 in `vanaspati_shannon_diversity` | a negative term | counts as 1, and adds nothing |
| A soil or a pool that holds less than nothing | negative fluxes and removals | fluxes and removals of 0 |
| A field capacity or a wilting point below 0 | taken as it is | counts as 0 in the soil's water balance |
| An endless amount of soil water in `vanaspati_daily_nitrogen_balance` | the available pool becomes NaN | nothing is washed out |
| An endless store of water, carbon or nitrogen | NaN is left of it | it stays endless when a part leaves, and is 0 when all does |
| An infinite carrying capacity in `vanaspati_competition_growth`, beside a population, a competitor or a weight that is infinite or NaN | the growth without a limit | NaN |
| A value that is no variant, beside an argument that makes the answer 0 | 0 in ten functions | NaN |
| A day past 65,535 either way | day 1 or 365 | NaN, or -1 for a season |
| An infinite organ in `vanaspati_total_biomass_removed` | NaN | infinity |
| Endless time run backwards in `vanaspati_growth_model_height_at_day` | NaN | the curve's limit |
| A count of elements below 0 or past 2^40 | 0, or a crash | NaN |

Section 4 of the register has an example of each. A program that has the processor take subnormal numbers for 0 gets the
same bits as one that does not, where 68 of 191 functions answered it otherwise.

**Days and counts are whole numbers.** An f64 passed for one compiles, and its bits arrive as a number of some 4.6e18.
The table's rows on days and counts say what becomes of it. A program that has its days as f64s converts them with
`f64_to(day)` first. A day of the year itself is held to 1 to 365, as it was.

**Logging.** 26 events that 1.0.1 sent and 2.0.0 left out are sent: tables that are looked up, such as
`fire: bark_protection`, and decisions, such as `phenology: senescence_triggered`. A program that counts lines at the
level `trace` finds more of them.

**Errors and JSON.**

- A reader that succeeds makes `err` no error, whatever it held before. In 2.0.0 the last refusal stayed in it.
- `vanaspati_ecosystem_map_to_json` refuses a map whose `nx` or `ny` is negative, with
  `VANASPATI_ERR_INVALID_PARAMETER`. 2.0.0 wrote a text for it that is no JSON.
- `vanaspati_error_display` gives `VANASPATI_ERR_INVALID_PARAMETER` for an `err` of 0, where it crashed.

## From 2.1.0 to 2.2.0

No name and no signature has changed, and every other number is 2.1.0's. Five functions answer differently, and
[the register](../development/conflicts.md#9-at-odds-with-itself-changed-in-220) has the sources.

| What | 2.1.0 | 2.2.0 | What to do |
|---|---|---|---|
| `vanaspati_allocate(1000.0, …BALANCED)`, in all (kg) | 1.0, of carbon | 2.139740235 of dry mass, as the pool's fields say | **Whoever divided the organs by their carbon must stop**, or gets twice too much. Whoever wants the carbon multiplies: 0.4685 of a leaf, 0.4788 of a stem, 0.4564 of a root, 0.4501 of a reproductive organ |
| `vanaspati_age_mortality_rate` | the hazard at the day's start: 0.0001084464175087464 at 30,000 of 36,500 days, and 0 at birth | the day's probability: 0.00010844415193731017, and 4.0165339818053417e-14 at birth | Nothing for plants that live for years. For one of ten days it is 0.411 on the last, at the age 9, where it was 0.475. A test that wants 0 at the age 0 has to allow for it |
| `vanaspati_maintenance_respiration` and `vanaspati_partitioned_maintenance_respiration` below 0 °C | 0.1 of the rate at 20 °C | 2^((T − 20) / 10) of it: 0.177 at −5 °C, 0.1 at −13.2 °C, 0.0625 at −20 °C | Look at a winter's balance again: mild frost costs up to 2.5 times as much, and a deep one less |
| `vanaspati_windthrow_mortality` between half the critical speed and all of it | r³: 0.1275 just above the half, 0.512 at 0.8 | (8 r³ − 1) / 7: 0.0029 and 0.442 | Tune again what was tuned on it. Below the half it is 0 and from the critical speed on 1, as before |

Four functions came beside old ones that stay as they are. Take the new one where the difference matters:

- `vanaspati_light_compensation_point_saturating(respiration_rate, quantum_yield, max_rate)`, where the light curve
  itself pays for respiration; infinity when it never does.
- `vanaspati_seed_profile_dispersal_distance(&seed, release_height_m, wind_speed_m_s)`, by the seed's own
  `terminal_velocity`.
- `vanaspati_daily_som_budget(&soil, litter, temp, moisture)`: the day of `vanaspati_daily_som_turnover`, with what the
  slow and the passive pool give back. Call one of the two for a day, since each moves the pools.
- `vanaspati_event_to_growth_stage_perennial(event)`, for plants that live for years.

## From 2.2.0 to 2.2.1

Nothing changes for a program that is there. Whoever wants to know how tall an oak is at an age, or lets one grow over
years by the calendar, takes the height curve in place of the logistic model:

```cyrius
    var oak: VanaspatiHeightCurve = vanaspati_height_curve_oak();
    var at_50: f64 = vanaspati_height_curve_height_at_day(&oak, 18262.5);          # 18.1 m, after 50 years
    var later: f64 = vanaspati_height_curve_height_after(&oak, 3.0, 365.25);       # a tree of 3 m, a year on
```

`vanaspati_growth_model_oak` is for days that count by their warmth, light and season, all three. A program that has the
season alone divides `vanaspati_growth_modifier_at` by its mean over the year, 0.5, and gives the sum as `days` to
`vanaspati_height_curve_height_after`.
