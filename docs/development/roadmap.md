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

- [ ] **Farquhar (FvCB) photosynthesis** — Rubisco/RuBP/TPU-limited biochemical model (feature-gated alongside simplified light response)
- [ ] Multi-layer soil hydrology (2–3 layers)
- [ ] Phosphorus cycle
- [ ] Snow accumulation/melt
- [ ] Soil temperature model
- [ ] Litter quality chemistry (lignin:N ratio)
- [ ] Cohort/individual tracking (size/age-structured)
- [ ] Management operations (tillage, irrigation, harvest, thinning)
- [ ] Spatial grid / landscape processes

### Audit follow-ups (from the 1.0.1 P(-1) review)

Found in review, not fixed in 1.0.1 because they need an API change, a
recalibration decision, or a source check:

- [ ] **SOM rate constants** — `som_turnover_rate` applies field residence
  times (2 / 50 / 1000 yr) as the 25 °C optimum rate, so temperate turnover
  is ~3× slower than Parton et al. (1987) report (slow 50 yr is also above
  their 20–40 yr). Recalibrate against CENTURY's maximum rates and its
  abiotic multipliers.
- [ ] **`SomFluxes` recycled flows** — report slow → active and passive →
  active (needs new fields: a struct change, so 1.1).
- [ ] **`SeedProfile::terminal_velocity` unused** — `dispersal_distance`
  estimates v_t from mass (maple 2.0 m/s vs the preset's 0.9). Add a
  profile-based wind distance (new API, 1.1).
- [ ] **Soil hydraulic table** — `SoilWater::new` cites Saxton & Rawls
  (2006) but differs from their texture-class table for several classes
  (e.g. loam wilting point 0.12 vs ~0.14). Check against the paper and
  align, with K_sat (Rawls et al. 1982).
- [ ] **C3 CO₂ response** — `co2_factor` (K = 300 ppm) gives +13% at
  550 ppm; FACE light-saturated photosynthesis is ~+30% (Ainsworth & Long
  2005). Revisit K or move to Farquhar.
- [ ] **Tall-canopy ET** — `penman_monteith_et` uses the grass-reference
  aerodynamic resistance (208/u₂); forests need r_a from canopy height and
  roughness.
- [ ] **`windthrow_mortality` step** — risk jumps from 0 to 0.125 at half
  the critical speed; consider a continuous threshold.
- [ ] **`event_to_growth_stage`** — maps `LeafOut` to `Seedling` and
  `BudBreak` to `Germination`, which reads oddly for mature perennials.
- [ ] **Soil evaporation layer** — evaporation now stops at wilting point;
  a surface layer (FAO-56 total/readily evaporable water) would let the top
  10 cm air-dry.
- [ ] **hisab feature gating (upstream)** — hisab 1.4.0's `transforms`
  feature fails to compile without `num`; report upstream, then drop `num`.

---

## Completed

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
