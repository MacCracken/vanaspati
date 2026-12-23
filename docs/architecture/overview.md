# Vanaspati — Architecture Overview

## Module Map

```text
vanaspati/
├── Core plant physiology
│   ├── growth.cyr         — logistic growth model, stage enum, presets, water stress factor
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
│   └── decomposition.cyr  — litter types, Q10 decay, nitrogen release, CENTURY SOM pools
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
│   ├── bridge.cyr         — 20+ adapter functions for badal, ushma, pravash, jantu
│   └── soorat.cyr         — records for drawing
│
├── Infrastructure
│   ├── num.cyr            — 128-bit floating point on integers: what every formula is worked in
│   ├── owned.cyr          — growable buffers, and the memory a JSON reader uses
│   ├── json.cyr           — reading and writing JSON as serde_json does
│   ├── error.cyr          — error codes and their messages
│   └── logging.cyr        — log events, compiled with VANASPATI_LOGGING
│
└── vanaspati.cyr          — includes them all, in the order of cyrius.cyml
```

`dist/vanaspati.cyr` is all of `src/` in one file, made by `cyrius distlib`: what a consumer includes.

## Data flow

Vanaspati is a computation library: parameters go in, numbers come out. It keeps no state but the log level. A consumer
calls functions, and owns the records it passes.

```text
Consumer (kiran, joshua, jantu)
    ├─ Growth: vanaspati_growth_model_daily_growth(&oak, height)
    ├─ Photosynthesis: vanaspati_photosynthesis_rate(pmax, alpha, par) x vanaspati_water_stress_factor(rwc)
    ├─ Water: vanaspati_daily_water_balance(&soil, rain, transpiration, evaporation)
    ├─ Nitrogen: vanaspati_daily_nitrogen_balance(&soil_n, temp, rwc, demand, roots, drain, water)
    ├─ Carbon: vanaspati_partitioned_maintenance_respiration(..), vanaspati_daily_som_turnover(&soil_c, litter, temp, wfps)
    ├─ ET: vanaspati_penman_monteith_et(rn, g, temp, vpd, u2, vanaspati_surface_resistance(gs, lai), pressure)
    └─ Season: vanaspati_growth_modifier_at(day, latitude)
```

Inside a function: the f64 arguments become `VanaspatiNum`s, the formula is worked in those, and the result is rounded to
an f64 once. A function that needs another's result takes its unrounded form, a private `_vanaspati_` function.

## Truth and tests

```text
scripts/truth/model.py   every formula from its definition, in MPFR; reads neither the port nor the Rust crate
scripts/truth/gen.py     → tests/golden/rows.bin, tests/golden_calls.cyr   → tests/golden.tcyr   each number returned
scripts/truth/num.py     → tests/golden/num.bin                            → tests/num.tcyr      the arithmetic
scripts/truth/example.py → docs/examples/basic.expected                                          the example's text
tests/<module>.tcyr      1.0.1's scenarios      json, soorat, presets, limits, logging: what is not one number
tests/vanaspati.fcyr     random and damaged arguments      tests/vanaspati.bcyr   1.0.1's 100 benches
```

`tests/golden/` is not in git; the digests in `scripts/truth/` are, and the gates check that the rows still match them.

## Dependencies

The Cyrius standard library: alloc, bayan (JSON), fnptr, freelist, ganita, math, str, string, and sakshi for log events.
`lib/` holds them at the version pinned in `cyrius.cyml`; `cyrius deps` fills it.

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
- **Pure functions** — nothing but the record a daily balance is given changes
- **f64 throughout**
- **Presets** — oak, bamboo, grass and others, to start from
- **`#must_use`** on every pure function
- **No failing formulas** — out of range is a documented number or NaN; only memory and JSON return error codes
- **JSON as 1.0.1's** — saved data still reads
