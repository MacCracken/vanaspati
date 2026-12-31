# Vanaspati — Architecture Overview

## Module Map

```text
vanaspati/
├── Core plant physiology
│   ├── growth.cyr         — logistic growth model, height by age, stage enum, presets, water stress factor
│   ├── photosynthesis.cyr — C3/C4/CAM pathways, light response, canopy competition, water stress
│   ├── stomata.cyr        — Ball-Berry conductance, VPD, transpiration, drought/VPD factors
│   ├── root.cyr           — root types, depth/spread, water uptake, zone fraction, stabilization
│   ├── biomass.cyr        — organ pools, allocation strategies, allometric scaling
│   ├── respiration.cyr    — maintenance (Ryan 1991) and growth respiration, NPP
│   ├── lai.cyr            — leaf area index: seasonal, drought, frost dynamics
│   ├── evapotranspiration.cyr — FAO-56 Penman-Monteith, reference ET₀
│   ├── pft.cyr            — plant functional type parameter sets
│   └── phenology.cyr      — GDD, chilling hours, phenological events, dormancy
│
├── Soil & resources
│   ├── water.cyr          — soil types, water storage, infiltration, drainage, daily balance
│   ├── nitrogen.cyr       — N pools, mineralization, uptake, leaching, stress factor
│   └── decomposition.cyr  — litter types, Q10 decay, nitrogen release, CENTURY-style soil carbon
│
├── Reproduction & dispersal
│   ├── pollination.cyr    — pollination methods, distance-based probability
│   ├── dispersal.cyr      — dispersal methods, seed profiles, exponential kernel
│   └── reproduction.cyr   — vegetative methods, clonal spread, ramet production
│
├── Disturbance & interactions
│   ├── mortality.cyr      — age, drought, frost, fire, disease, windthrow, self-thinning
│   ├── herbivory.cyr      — grazing/browsing, compensatory growth, herbivory mortality
│   ├── fire.cyr           — fire strategies, bark protection, resprouting, serotiny
│   ├── allelopathy.cyr    — allelochemical production, soil accumulation, dose-response
│   └── mycorrhiza.cyr     — fungal types, nutrient enhancement, colonization, hyphal reach
│
├── Community dynamics
│   ├── succession.cyr     — pioneer/climax, shade tolerance, establishment, displacement
│   ├── ecosystem.cyr      — competition, diversity, NPP
│   └── season.cyr         — season enum, daylight hours, growth modifiers
│
├── Other libraries
│   ├── bridge.cyr         — 20+ adapter functions for badal, ushma, pravash, jantu, on plain numbers
│   └── soorat.cyr         — records for drawing
│
├── Infrastructure
│   ├── num.cyr            — 128-bit floating point on integers: what every formula is worked in
│   ├── wide.cyr           — 256 to 2,560 bits, for a difference that takes more than 60 of the 128
│   ├── owned.cyr          — growable buffers, and the memory a JSON reader uses
│   ├── json.cyr           — reading and writing JSON as serde_json does
│   ├── error.cyr          — error codes and their messages
│   └── logging.cyr        — log events, compiled with VANASPATI_LOGGING
│
├── vanaspati.cyr          — includes all of the above, in the order of cyrius.cyml
│
└── Bridges, each a bundle of its own beside the core
    ├── weather.cyr        — on badal: a state's air in the core's units, a day's net radiation
    ├── thermo.cyr         — on ushma: a soil's heat properties, its temperature at a depth of ushma's grid
    └── fluids.cyr         — on pravash: water that stands on the ground soaks into the soil
```

`dist/vanaspati.cyr` is all of `src/` but the bridges in one file. A consumer names it in the `modules` of its
`cyrius.cyml`, finds it as `lib/vanaspati.cyr`, and includes that. A bridge is `dist/vanaspati-<name>.cyr`, named beside
it, after the library it stands on ([the guide](../guides/bridges.md), [ADR 004](../adr/004-bridges.md)). `cyrius distlib
--all` makes them all.

## Data flow

Vanaspati is a computation library: parameters go in, numbers come out. It keeps no state but the log level. A consumer
calls functions, and owns the records it passes.

```text
Consumer (kiran, joshua, jantu)
    ├─ Growth: vanaspati_growth_model_daily_growth(&oak, height) x vanaspati_growing_conditions_to_growth_multiplier(..),
    │  or vanaspati_height_curve_height_after(&curve, height, days)
    ├─ Photosynthesis: vanaspati_photosynthesis_rate(pmax, alpha, par) x vanaspati_water_stress_factor(rwc)
    ├─ Water: vanaspati_daily_water_balance(&soil, rain, transpiration, evaporation)
    ├─ Nitrogen: vanaspati_daily_nitrogen_balance(&soil_n, temp, rwc, demand, roots, drain, water)
    ├─ Carbon: vanaspati_partitioned_maintenance_respiration(..), vanaspati_daily_som_turnover(&soil_c, litter, temp, wfps)
    ├─ ET: vanaspati_penman_monteith_et(rn, g, temp, vpd, u2, vanaspati_surface_resistance(gs, lai), pressure)
    └─ Season: vanaspati_growth_modifier_at(day, latitude)
```

With the bridges, a day of the weather reaches the plant and the soil through the partners' own records:

```text
badal    BadalAtmosphericState ─→ vanaspati_air_from_state, vanaspati_daily_net_radiation ─→ evapotranspiration, stomata
pravash  PvShallowWater        ─→ vanaspati_soak_ground            ─→ VanaspatiSoilWater, and the water's level
ushma    UsGrid1D              ←─ vanaspati_soil_grid_update       ←─ VanaspatiSoilWater
         UsGrid1D              ─→ vanaspati_soil_grid_celsius, _kelvin ─→ decomposition, respiration, roots, phenology
```

Inside a function: the f64 arguments become `VanaspatiNum`s, the formula is worked in those, and the result is rounded to
an f64 once. A function that needs another's result takes its unrounded form, a private `_vanaspati_` function.

## Truth and tests

```text
scripts/truth/model.py   every formula from its definition, in MPFR; reads neither the port nor the Rust crate
scripts/truth/gen.py     → tests/golden/rows.bin, tests/golden_calls.cyr   → tests/golden.tcyr   each number returned
scripts/truth/<bridge>.py, by gen.py → tests/golden/<bridge>.bin           → tests/golden_<bridge>.tcyr   the bridges'
scripts/truth/num.py     → tests/golden/num.bin                            → tests/num.tcyr      the arithmetic
scripts/truth/wide.py    → tests/golden/wide.bin                           → tests/wide.tcyr     the wide arithmetic
scripts/truth/drawing.py → tests/drawing_rows.cyr                          → tests/soorat.tcyr   the drawing records
scripts/truth/example.py → docs/examples/basic.expected, herd.expected                          the examples' texts
tests/flush.tcyr         gen.py's rows again, with subnormal f64s flushed to zero by the processor
tests/edges.tcyr         every threshold at it and on both sides of it; tests/guards.cyr: NaN, infinity, 0 and -1 for each argument
tests/<module>.tcyr      1.0.1's scenarios      the other suites, such as json, limits and owned: what is not one number
tests/vanaspati.fcyr     random and damaged arguments      tests/vanaspati.bcyr   1.0.1's 100 benches and the later ones
tests/<bridge>.tcyr, .fcyr, .bcyr   the same of a bridge   tests/bundles.cyr      the partners', the core's and the bridges' bundles together
```

`docs/examples/year.expected` and `slope.expected` hold the partners' arithmetic too, and no script here works them out:
they are what the programs printed, kept to show a change and that the three targets agree. That no water and no carbon
is lost the programs check themselves.

`tests/golden/` is not in git; the digests in `scripts/truth/` are, and the gates check that the rows still match them.

## Dependencies

The Cyrius standard library: alloc, bayan (JSON), fnptr, freelist, ganita, math, str, string, and sakshi for log events.
The bridges stand on badal, ushma and pravash, the first two of which stand on hisab. `lib/` holds them all, at the
versions pinned in `cyrius.cyml`; `cyrius deps --features bridges` fills it.

## Consumers

| Consumer  | What it uses                                                |
|-----------|-------------------------------------------------------------|
| kiran     | Growth, seasons, photosynthesis for vegetation rendering    |
| joshua    | Full ecosystem: water, nitrogen, succession, fire, herbivory|
| garjan    | Seasonal state for foliage sound synthesis                  |
| jantu     | Habitat/food via bridge, herbivory for feeding interactions |

## Design principles

- **Accuracy first** — one error limit for every function, below 1 ulp ([ADR 002](../adr/002-one-error-limit.md))
- **The same bits on every target** — integer arithmetic, no libm
- **Pure functions** — nothing changes but a record that a function is given to change, as its comment says
- **f64 throughout**
- **Presets** — oak, bamboo, grass and others, to start from
- **`#must_use`** on every pure function
- **No failing formulas** — out of range is a documented number or NaN; only memory, JSON, a drawing map's counts and
  the bridges' functions that fill or change a partner's record return error codes
- **JSON as 1.0.1's** — what 1.0.1 saved and can read itself still reads, but a map's dimension of 2^63 or more
