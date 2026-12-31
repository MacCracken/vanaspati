# Vanaspati

**Vanaspati** (वनस्पति — Sanskrit for "lord of the forest, plant/tree") — botany and plant behavior engine for growth, photosynthesis, seasonal cycles, and ecosystems.

Part of the [AGNOS](https://github.com/MacCracken) ecosystem.

## What It Does

Vanaspati defines the **science of plants** — growth models, photosynthesis, seasonal cycles, root systems, pollination, and ecosystem dynamics. It provides the math; consumers decide what to do with it (render forests, simulate ecosystems, model agriculture).

It is written in [Cyrius](https://github.com/MacCracken/cyrius), a port of the Rust crate 1.0.1. Every number it returns lies **less than one ulp** from the exact value of its documented model, and is **the same on x86_64, aarch64 and Windows**. How that is done is in [ADR 002](docs/adr/002-one-error-limit.md); what it costs in speed is in [the migration guide](docs/guides/migration-from-rust.md#speed).

```text
kiran     → vegetation in game worlds (forests, grass, crops)
vanaspati → defines plant behavior (growth, photosynthesis, seasons)  ← this library
joshua    → ecosystem simulation, agricultural modeling
badal     → weather/climate data drives growth
jantu     → animals interact with plants (habitat, food)
garjan    → foliage rustling, branch creaking
```

## Features

- **Growth** — logistic growth curves with stage progression (seed through senescence), factory presets (oak, bamboo, grass), height by age for an oak from forestry's yield tables and for a culm of bamboo, water & nitrogen stress factors
- **Photosynthesis** — C3/C4/CAM pathways, light response curves, temperature factors, Beer-Lambert canopy light competition, water stress
- **Water** — soil water storage (5 soil types), precipitation/infiltration/runoff, drainage, transpiration, evaporation, daily water balance
- **Nitrogen** — soil N pools (available + organic), mineralization, plant uptake, leaching, nitrogen stress on growth
- **Stomata** — Ball-Berry conductance, VPD, transpiration, drought/VPD factors, boundary layer conductance
- **Seasons** — latitude-parameterized daylight hours (sunrise equation), hemisphere-aware season mapping, growth modifiers
- **Phenology** — growing degree days, chilling hours (Weinberger Chilling Hours model), phenological events (bud break through dormancy)
- **Root Systems** — taproot, fibrous, adventitious — depth, spread, water uptake, root zone fraction, stabilization
- **Biomass** — organ pools (leaf/stem/root/reproductive), allocation strategies, allometric scaling (elastic similarity, pipe model)
- **Respiration** — maintenance (Ryan 1991, N-based, Q10) and growth respiration, NPP = GPP − Ra
- **Leaf Area** — LAI from leaf mass, seasonal (hemisphere-aware), drought and frost leaf loss
- **Evapotranspiration** — FAO-56 Penman-Monteith (Eq. 3), reference ET₀ (Eq. 6), canopy surface resistance
- **Plant Functional Types** — 7 PFT parameter sets (tropical/temperate/boreal trees, C3/C4 grass, shrub)
- **Mortality** — age (Weibull), drought, frost, competition (self-thinning), fire, disease, windthrow
- **Dispersal** — wind, animal, gravity, water, explosive — exponential decay kernel, seed profiles
- **Pollination** — wind, insect, bird, water, self — distance-based probability
- **Decomposition** — litter types, Q10 temperature/moisture factors, exponential decay, nitrogen release, CENTURY-style soil carbon in three pools
- **Herbivory** — grazing/browsing/frugivory/root feeding, compensatory growth, herbivory mortality
- **Succession** — pioneer/climax dynamics, shade tolerance, establishment probability, competitive displacement
- **Reproduction** — vegetative methods (runners, rhizomes, root sprouts, layering), clonal spread, resource-limited ramet production
- **Fire Ecology** — fire adaptation strategies (resprouter, thick-barked, serotinous), bark protection, post-fire regeneration
- **Mycorrhiza** — ectomycorrhizal/arbuscular/ericoid types, nutrient enhancement, colonization, hyphal networks
- **Allelopathy** — allelochemical production, soil accumulation/decay, dose-response growth/germination inhibition
- **Ecosystem** — Lotka-Volterra competition, Shannon-Wiener diversity, net primary productivity
- **Bridge** — 20+ adapter functions that take and give plain numbers for badal (weather), ushma (thermodynamics), pravash (fluid), jantu (creatures)
- **Weather, thermo, fluids** — optional bundles that stand on badal, ushma and pravash themselves: air and net radiation from a state of badal's, a soil's heat properties and temperature with ushma's grid, water that soaks from pravash's ground into the soil ([guide](docs/guides/bridges.md))

## Quick Start

In your `cyrius.cyml`, with Cyrius 6.7.24 or later:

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

    # Grow an oak
    var oak: VanaspatiGrowthModel = vanaspati_growth_model_oak();
    var height: f64 = vanaspati_growth_model_height_at_day(&oak, 365.0);       # m, after a year
    var daily: f64 = vanaspati_growth_model_daily_growth(&oak, 5.0);           # m/day, at 5 m

    # Photosynthesis: 20 umol CO2/m2/s at most, quantum yield 0.05, light 800 umol photons/m2/s
    var rate: f64 = vanaspati_photosynthesis_rate(20.0, 0.05, 800.0);

    # What the season allows
    var modifier: f64 = vanaspati_season_growth_modifier(VANASPATI_SEASON_SUMMER);

    # A day of the soil's water: 10 mm of rain, 3 transpired, 2 evaporated at most
    var soil: VanaspatiSoilWater = vanaspati_soil_water_loam();
    var day: VanaspatiWaterFluxes = vanaspati_daily_water_balance(&soil, 10.0, 3.0, 2.0);

    if (height > 0.6 && daily > 0.0 && rate > 17.0 && modifier == 1.0 && day.rainfall_mm == 10.0) { println("ready"); }
    return 0;
}

var r = main();
sys_exit_group(r);
```

A longer tour is [docs/examples/basic.cyr](docs/examples/basic.cyr).

Log events are compiled in with `-D VANASPATI_LOGGING`; `vanaspati_log_init()` then reads their level from `VANASPATI_LOG`. They need the standard library's `sakshi`. The operations that sent an event in 1.0.1 send one. Constructors and presets send none, nor do look-ups and totals that had none there; a call that a guard answers, for a value that is no variant or an amount of 0, may send none either. A line that sakshi writes, on stderr or in a file, holds 256 bytes with its time and level, so an event of more than about 225 can lose its last numbers there; a hook set with `sakshi_set_emit_hook` gets it whole.

## Dependencies

The Cyrius standard library, and nothing else. The three optional bundles, `dist/vanaspati-weather.cyr`, `-thermo.cyr` and `-fluids.cyr`, need the library they stand on; [the guide](docs/guides/bridges.md) has a manifest for each.

## Consumers

| Consumer    | Usage                                              |
|-------------|----------------------------------------------------|
| **kiran**   | Vegetation in game worlds (forests, grass, crops)   |
| **joshua**  | Ecosystem simulation, agricultural modeling         |
| **garjan**  | Foliage rustling, branch creaking                   |
| **jantu**   | Habitat/food source for creature behavior           |

## Development

```bash
bash scripts/gates.sh                 # every check, on three targets
cyrius test tests/water.tcyr          # one suite
bash scripts/bench-history.sh "why"   # the benches, added to bench-history.csv
```

The gates need Python 3.11 or later with the system's MPFR (`libmpfr6`), `qemu-aarch64` and `wine`, and the first time a network, for the partners' tags. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Accuracy

- [The conflict register](docs/development/conflicts.md): where the code of 1.0.1 or 2.0.0 and a source or exact mathematics differ, with both values and the choice; and the numbers that are kept although a published one differs.
- [ADR 002](docs/adr/002-one-error-limit.md): the error limit, what of it is argued and what is measured.
- [ADR 003](docs/adr/003-accuracy-wins.md): what is changed, what is kept, and what becomes of a number without a source.

## Roadmap

See [docs/development/roadmap.md](docs/development/roadmap.md) for the work planned from 2.3.x on: better models and new features. What is done is in the [CHANGELOG](CHANGELOG.md).

## License

GPL-3.0-only. The text is in [LICENSE](LICENSE).
