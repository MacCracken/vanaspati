# Vanaspati Roadmap

> **Vanaspati** (Sanskrit: lord of the forest, plant/tree) — botany and plant behavior engine for growth, photosynthesis, seasonal cycles, and ecosystems.

## Scope

Vanaspati owns the **science of plants**: growth models, photosynthesis, seasonal cycles, root systems, pollination, seed dispersal, and ecosystem dynamics. It provides the math; consumers decide what to do with it (render forests, simulate ecosystems, model agriculture).

Vanaspati does NOT own:
- **Math primitives** -> hisab (vectors, geometry, calculus)
- **Rendering** -> soorat/kiran (they consume vanaspati for vegetation visualization)
- **Animal behavior** -> jantu (animals interact with plants via bridges)
- **Weather/climate** -> badal (weather drives plant growth via bridges)
- **Sound synthesis** -> garjan (foliage rustling via garjan's bridge)

---

## Backlog

> Not scheduled — demand-gated.

### High Priority

- [x] **Water/soil moisture system** — precipitation, soil water storage, root uptake, drought stress on growth/photosynthesis. Single biggest missing piece — water is the primary limiting factor for plant growth in most terrestrial ecosystems
- [x] **Nutrient system (nitrogen)** — soil N pool, uptake, effect on growth rate. Nitrogen is the most commonly limiting nutrient
### Medium Priority

- [x] Mycorrhizal network (plant-fungal nutrient exchange)
- [x] Allelopathy (chemical competition between plants)
- [x] Fire ecology (fire-adapted species, post-fire regeneration)
- [x] **Herbivory pressure** — grazing/browsing biomass removal
- [x] **Vegetative reproduction** — runners, rhizomes, root sprouting (clonal spread)
- [x] **Succession dynamics** — pioneer vs. climax species, shade tolerance, lifespan classes
- [x] Remaining mortality types — fire, disease, windthrow

### Post-v1.0

- [ ] Multi-layer soil hydrology (2–3 layers)
- [ ] Phosphorus cycle
- [ ] Snow accumulation/melt
- [ ] Soil temperature model
- [ ] Litter quality chemistry (lignin:N ratio)
- [ ] Cohort/individual tracking (size/age-structured)
- [ ] Management operations (tillage, irrigation, harvest, thinning)
- [ ] Spatial grid / landscape processes

### Better models than the documented simplifications

The port keeps 1.0.1's simplified models as they are ([ADR 003](../adr/003-accuracy-wins.md)). These are better, with
both values where a source gives one. Each is a change of behaviour, for a release of its own.

| Now | Better |
|---|---|
| **Soil carbon**: `som_turnover_rate` 0.5, 0.02 and 0.001 a year for the active, slow and passive pools, at 25 °C | CENTURY's greatest rates, 7.3, 0.2 and 0.0066 a year, with its own factors for temperature and moisture (Parton et al. 1987, not read; from later descriptions) |
| **Soil carbon**: the active pool respires 0.60 of what decays, whatever the soil | 0.85 − 0.68 × (silt + clay), and 0.004 of it straight to the passive pool (the same) |
| **`SomFluxes`** leaves out what the slow and passive pools give back to the active one | two more fields |
| **Litter** decays at one rate for each type: 1.5, 0.8, 0.1 and 3 a year | rates from the lignin to nitrogen ratio |
| **Mineralization**: 2% of organic nitrogen a year | rates by soil and management; extension services give 1 to 3% |
| **Leaching** from one well-mixed layer | two or three layers, or Burns (1975) |
| **C3 and CO₂**: `co2_factor` at 550 ppm is 1.132 | about 1.3: +34% for C3 and +11% for C4 light-saturated uptake at 475 to 600 ppm in the open (Ainsworth & Long 2005). The Farquhar model gives it from biochemistry |
| **Photosynthesis**: one saturating light curve | Farquhar, von Caemmerer & Berry (1980), beside the light curve |
| **Tall canopies**: `penman_monteith_et` has the grass's aerodynamic resistance, 208 / u | resistance from the canopy's height and roughness |
| **`surface_resistance`** takes 0.0224 m³ of gas a mole, its volume at 0 °C | 0.0241 at 20 °C, for 7% less resistance: volume from the air's temperature and pressure |
| **`windthrow_mortality`** jumps from 0 to 0.125 at half the critical speed | a continuous threshold |
| **Wind dispersal** takes the falling speed from the seed's mass: 2.0 m/s for a maple's | `SeedProfile`'s own `terminal_velocity`, 0.9 m/s, which nothing uses yet |
| **Self-thinning**: Yoda's −3/2 | −4/3, from metabolic scaling (Enquist et al. 1998) |
| **Boundary layer**: still, laminar air | 1.4 times as much in the gusts of open air (Campbell & Norman 1998) |
| **Maintenance respiration**: Q10 of 2 | 1.5 in newer versions of CLM |
| **Seasons** start on days 80, 172, 265 and 356 | the date by the year's own equinoxes and solstices |
| **Soil evaporation** stops at the wilting point | a surface layer that dries further (FAO-56's readily evaporable water) |
| **`event_to_growth_stage`** calls leaf-out a seedling and bud break a germination | stages for plants that live for years |

### Sources still to be read

- [ ] Rawls et al. (1982), for `saturated_conductivity`: clay is 14.4 or 21.6 mm/day.
- [ ] Campbell & Norman (1998), ch. 7, for the length in `boundary_layer_conductance`.
- [ ] Parton et al. (1987), for the rates above.
- [ ] Sinclair & Ludlow (1986) in full, for the threshold of `water_stress_factor`.

The open choices are in [the conflict register](conflicts.md), section 3.

---

## Completed

### Unreleased — the port to Cyrius

- Every feature of 1.0.1 in Cyrius 6.7.24, f64 throughout, each number less than 1 ulp from the exact value of its model
  and the same on x86_64, aarch64 and Windows ([ADR 001](../adr/001-cyrius-port.md), [ADR 002](../adr/002-one-error-limit.md))
- Constants brought to their sources: soil texture (Saxton & Rawls 2006), saturated conductivity (Rawls et al. 1982),
  FAO-56 Eq. 6, the 45 °F of chilling hours

### V0.1.0 — Foundation

- **growth** — GrowthStage enum, GrowthModel (logistic curve), presets (oak, bamboo, grass), `height_at_day`, `daily_growth`, `growth_stage`
- **photosynthesis** — light response curve, light compensation point, water use efficiency, temperature factor (C3)
- **season** — Season enum, day-of-year mapping (NH), daylight hours, growth modifiers
- **root** — RootType enum, RootSystem with depth/spread/uptake, presets (oak, grass, mangrove), stabilization factor
- **pollination** — PollinationMethod enum, distance-based probability
- **ecosystem** — Lotka-Volterra competition, Shannon-Wiener diversity, net primary productivity
- **error** — VanaspatiError enum, Result type
- **logging** — optional tracing subscriber via `logging` feature

### V0.1.1 — Scaffold Hardening (P-1)

- Full `cargo fmt` cleanup, tracing on all operations, complete lib.rs re-exports
- CHANGELOG, CONTRIBUTING, SECURITY, architecture overview documentation
- Fixed: deprecated SPDX identifier, season test boundary, logging panic on double-init
- Tests: 28 → 61, real benchmarks replacing placeholders

### V0.2.0 — Modules & Bridges

- **dispersal** — DispersalMethod enum (Wind, Animal, Gravity, Water, Explosive), SeedProfile presets, exponential decay kernel
- **biomass** — BiomassPool with presets, AllocationStrategy, allometric scaling (height→diameter, height→leaf area)
- **mortality** — MortalityCause enum, age (Weibull), drought (quadratic), frost (logistic), self-thinning (Yoda -3/2)
- **photosynthesis** — C4/CAM pathways (PhotosynthesisPathway enum, pathway_params, type-specific temperature factors); Beer-Lambert canopy light competition (canopy_light_at_depth, understory_light_fraction, light_interception, shaded_photosynthesis_rate)
- **season** — latitude-parameterized: daylight_hours_at (sunrise equation), growth_modifier_at, from_day_latitude (hemisphere-aware)
- **decomposition** — LitterType enum, Q10 temperature factor, moisture bell curve, exponential decay, nitrogen release with C:N ratio, half-life
- **phenology** — PhenologicalEvent enum, GDD accumulation, chilling hours (Utah model), event thresholds, dormancy break, senescence/dormancy triggers, event_to_growth_stage mapping
- **stomata** — Ball-Berry conductance, VPD, transpiration, drought/VPD factors, boundary layer, total leaf conductance
- **bridge** — 15 cross-crate functions: badal (solar→PAR, weather→growth, frost→dormancy, wind→dispersal), ushma (soil temp→root activity, ET cooling, wet bulb stress), pravash (wind→boundary conductance, humidity→VPD), jantu (canopy→habitat, seeds→food)
- **integration/soorat** — feature-gated visualization: GrowthVisualization, RootVisualization, EcosystemMap, SeasonalColor

### V1.0.1 — P(-1) Hardening

- Toolchain/deps: MSRV 1.100, hisab 1.4.0, criterion 0.8.2, CI actions refreshed
- Fixed against cited sources: Penman-Monteith aerodynamic term (FAO-56), maintenance respiration rate (Ryan 1991), CENTURY slow/passive recycling (Parton 1987), allometric exponents (WBE 1999, pipe model), RWC→WFPS for N mineralization, wilting-point floor for evaporation, hump-shaped compensatory growth, soorat southern-hemisphere colors
- Tests: 701 → 728; benchmarks: +5 (year-long daily loops)

### V1.0.0 — Ecosystem Completion & Competitive Parity

- **water** — SoilType/SoilWater, infiltration, drainage, transpiration, evaporation, daily_water_balance
- **root** — root_zone_fraction, water_uptake_mm (root-limited water extraction)
- **photosynthesis** — water_stress_factor, co2_factor (Michaelis-Menten CO₂ fertilization), photosynthesis_rate_co2
- **growth** — water_stress_growth_factor (Hsiao 1973)
- **nitrogen** — SoilNitrogen 2-pool model, mineralization, uptake, leaching, nitrogen_stress_factor, daily_nitrogen_balance
- **respiration** — maintenance (Ryan 1991, N×Q10), growth (25% construction cost), partitioned organ-specific, NPP = GPP - Ra
- **decomposition** — CENTURY-style SoilCarbon 3-pool SOM (active/slow/passive), daily_som_turnover, heterotrophic respiration
- **lai** — LeafHabit enum, lai_from_biomass (SLA), seasonal_lai_multiplier (hemisphere-aware), drought/frost leaf loss, effective_lai
- **evapotranspiration** — Penman-Monteith FAO-56, surface_resistance, reference_et, svp_slope
- **pft** — PftType enum (7 types), PftParams complete parameterization (photosynthesis through mortality)
- **herbivory** — HerbivoryType, biomass_removal, compensatory_growth_factor, herbivory_mortality
- **succession** — SuccessionalStage, shade_tolerance, establishment_probability, effective_growth_multiplier
- **reproduction** — VegetativeMethod, clonal spread, resource-limited ramets, parent cost
- **fire** — FireStrategy, bark_protection, resprout_vigor, serotinous_release, post_fire_establishment
- **mycorrhiza** — MycorrhizalType, nutrient_enhancement, colonization_rate, enhanced_n_uptake, net_benefit_ratio
- **allelopathy** — AllelopathicPotency, soil_concentration, growth/germination_inhibition
- **mortality** — fire_mortality, disease_mortality, windthrow_mortality
- **bridge** — 23+ functions: fire_weather_risk, mycorrhiza_enhanced_uptake, allelopathy_growth_factor, herbivore_to_biomass_loss, light_to_successional_advantage, nitrogen/water stress bridges

---

## Consumers

| Consumer | What it uses |
|----------|-------------|
| **kiran** | Vegetation in game worlds (forests, grass, crops) |
| **joshua** | Ecosystem simulation, agricultural modeling |
| **garjan** | Foliage rustling, branch creaking (via garjan's bridge) |
| **jantu** | Habitat/food source for creature behavior |

## Boundary with Other Crates

| Feature | vanaspati | other |
|---------|-----------|-------|
| Plant growth math | Yes | -- |
| Weather/climate data | -- | badal |
| Animal behavior | -- | jantu |
| Fluid dynamics (sap flow) | -- | pravash (future) |
| Vector/matrix math | -- | hisab |
| Vegetation rendering | -- | soorat/kiran |
| Sound synthesis (rustling) | -- | garjan |
