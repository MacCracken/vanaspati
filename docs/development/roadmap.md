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

- [ ] Multi-layer soil hydrology (2–3 layers)
- [ ] Phosphorus cycle
- [ ] Snow accumulation and melt: M = C (T − T_b) a day, C 1.6 to 6.0 mm for each degree-day in C, 2.74 when nothing is
  known (USDA NEH 630, ch. 11, 2004). Today badal's snow soaks in as rain does: of 60 days of 3 mm at −8 °C and 30 days
  at 6 °C on 1 m of loam, 171 mm drain in the frost. It opens a question of its own, whether frozen soil takes water
- [ ] Frozen soil: heat of fusion and the conductivity of ice in ushma's grid, without which frost goes too deep. A
  request to ushma first
- [ ] Heat properties of organic soil, and of layers, in `vanaspati_soil_material`, and a conductivity nearer to
  measured soils: Balland and Arp's (2005), which Dai et al. (2019) find the best of seven. Its paper is to be read
- [ ] A day's photosynthesis from a day's light: the light curve over the sun's course, as an exact integral. For Pmax 20,
  α 0.05, 45° N, day 172 and 1952.29 µmol/m²/s at noon it is 0.940 mol/m²
- [ ] A tree's biomass from its diameter by a published law: Jenkins et al. (2003), Tables 4 and 6. The signs in the
  tables are to be checked in the paper by eye
- [ ] What plants do to wind and water: Manning's n from stems, drag of a canopy, wind at the canopy's top for the seeds
- [ ] Cover by the height of the animal, and how little a dense herd leaves for each of its own
- [ ] Litter quality chemistry (lignin:N ratio)
- [ ] Cohort/individual tracking (size/age-structured)
- [ ] Management operations (tillage, irrigation, harvest, thinning)
- [ ] Spatial grid / landscape processes

### Better models than the documented simplifications

The simplified models of 1.0.1 stay as they are ([ADR 003](../adr/003-accuracy-wins.md)). These are better, with both
values where a source gives one. Each is a change of behaviour, for a release of its own. Section 6 of [the conflict
register](conflicts.md) has the numbers that are kept although a published one differs, and why.

**Light, leaves and growth**

| Today | Better |
|---|---|
| **Day length** takes the sun's declination from one sine, and sunrise at the moment its centre crosses the horizon | The declination of Spencer (1971) with T = 2π (day − 0.5) / 365, and the angle below the horizon as an argument, as Forsythe et al. (1995) have it: 0, 0.833° for the sun's edge in the refracting air, or 6° for civil twilight. Against sunrise at 0.833° today's day is short by 7.0 minutes in the mean at 0°, 13.7 at 45° N, 7.0 at 45° S, 23.1 at 60° N and 10.7 at 60° S |
| **Seasons** start on days 80, 172, 265 and 356 | The date by the year's own equinoxes and solstices |
| **The tropics** have the four seasons of 45° N or 45° S | No warm and cold seasons where the climate is tropical, but wet and dry ones, by the rain. The map of Köppen and Geiger's climates (Peel et al. 2007) is to be read for it first |
| **C3 and CO₂**: `co2_factor` at 550 ppm is 1.132, with half-saturation constants that have no source | About 1.3: in the open air at 475 to 600 ppm, light-saturated photosynthesis of C3 plants rose by 31% in the mean (Ainsworth & Long 2005; Ainsworth & Rogers 2007), and C4 plants responded little. The Farquhar model gives it from biochemistry |
| **Photosynthesis**: one saturating light curve | Farquhar, von Caemmerer & Berry (1980), beside the light curve |
| **`light_compensation_point`** is Rd / α, by the curve's first slope: 20 µmol/m²/s for Rd 1, α 0.05 and Pmax 20 | The curve's own, −(Pmax / α) ln(1 − Rd / Pmax): 20.517 |
| **Temperature's effect on photosynthesis**: bells e^(−(T − To)² / w) with w of 200, 150 and 250 | June, Evans & Farquhar (2004), e^(−((T − To) / 18)²), for electron transport |
| **Quantum yields** are for a photon absorbed, and are multiplied by all that fall on a leaf | A leaf's absorptance, about 0.84, as an argument |
| **Growth respiration**: 0.25 of the carbon for every tissue | By composition: 0.17 for wheat to 0.39 for soya (Penning de Vries et al. 1989, Table 11) |
| **Maintenance respiration**: Q10 of 2 | 1.5 in newer versions of CLM, by tuning |
| **Upkeep below 0 °C** is a tenth of that at 20 °C, and at 0 °C it jumps to a quarter | 2^((T − 20) / 10) for every temperature, as in Biome-BGC |
| **Upkeep of wood**: 0.010 kg C per kg of nitrogen in all the wood | By the sapwood's volume or its nitrogen, with Ryan's 0.218 |
| **Leaf area from height**, c H³ | Leaf area by the sapwood's section, 5000 m² per m² for needle trees and 6000 for broadleaved ones (Smith et al. 2014, Eq. B2) |
| **`allocate`** puts grams of carbon into a pool of kilograms of biomass, 1000 to 1 | Divided by the carbon in dry matter: 0.50 for wood, 0.39 for crops (Ryan 1991) |
| **Drought** starts at one share of the soil's water, 0.4 and 0.56, and its lines go through 0 | Thresholds by crop, soil and evaporative demand, and a line that ends above 0 (Sadras & Milroy 1996) |
| **Critical nitrogen** is a constant of the tissue | A dilution curve that falls as the plant grows, as the nitrogen nutrition index has it |
| **`event_to_growth_stage`** calls leaf-out a seedling and bud break a germination | Stages for plants that live for years |
| **Plant types** have round values | A sourced table: Smith et al. (2014), Tables B1 and B2; leaf area per mass and light-saturated rates from Kattge et al. (2011) |

**Water and air**

| Today | Better |
|---|---|
| **Boundary layer**: smooth flow | An argument for the wind's gusts: 1.4 times as much in the open (Campbell & Norman 1998), measured 1.0 to 2.5 |
| **Tall canopies**: `penman_monteith_et` has the grass's aerodynamic resistance, 208 / u | Resistance from the canopy's height and roughness |
| **The wind's profile** starts from the ground: ln(z / z₀) | ln((z − d) / z₀), with d two thirds of the canopy's height (FAO-56) |
| **`surface_resistance`** counts all the leaves | The active ones: half the leaf area index for dense clipped grass (FAO-56 Eq. 5), for twice the resistance |
| **`surface_resistance`** takes 0.0224 m³ of gas a mole, its volume at 0 °C | 0.0241 at 20 °C, for 7% less resistance: volume from the air's temperature and pressure |
| **Leaf cooling**: 2.5 °C for each mm/h, 15 °C at most | λE rₐ / (ρ cₚ), less what the leaf absorbs of the light |
| **Saturated conductivity** is of 1982, and the soil's texture of 2006 | Saxton & Rawls's own, with their texture: 2594.4, 1207.2, 372, 103.2 and 26.4 mm/day. All five or none; measured means do not favour them |
| **Infiltration**: Kₛ (1 + deficit / depth) | Green & Ampt's (Kₛ / 2) (1 + ψ / depth), with ψ 49.5, 110.1, 88.9, 208.8 and 316.3 mm from sand to clay (Rawls, Brakensiek & Miller 1983) |
| **Drainage**: 60, 40, 25, 15 and 8% of the excess a day | 2.96 x² − 2.62 x + 0.85 of it for a field capacity of x (Suleiman's dissertation, for CERES), or 1 − e^(−Kₛ / (saturation − field capacity)) (SWAT) |
| **Soil evaporation** goes with √(content / field capacity) | α√t since the soil was wet (Ritchie 1972) |
| **Soil evaporation** stops at the wilting point | A surface layer that dries further (FAO-56's readily evaporable water) |

**Carbon and nitrogen in the soil**

| Today | Better |
|---|---|
| **Soil carbon**: `som_turnover_rate` 0.5, 0.02 and 0.001 a year for the active, slow and passive pools, at 25 °C | CENTURY's greatest rates, 7.3, 0.2 and 0.0066 a year (Metherell et al. 1993), the active one times 1 − 0.75 × (silt + clay), with its own factors for temperature, best at 35 °C, and for moisture |
| **Soil carbon**: the active pool respires 0.60 of what decays, whatever the soil | 0.85 − 0.68 × (silt + clay), and 0.004 of it straight to the passive pool (Parton et al. 1987) |
| **`SomFluxes`** leaves out what the slow and passive pools give back to the active one | Two more fields |
| **Litter** decays at one rate for each type: 1.5, 0.8, 0.1 and 3 a year | Rates from the lignin to nitrogen ratio |
| **Mineralization**: 2% of organic nitrogen a year, at 25 °C | Rates by soil and management; extension services give 1 to 3% a year in the field, which wants 0.050 to 0.057 a year at 25 °C where the mean is 10 °C |
| **Nitrogen uptake**: 0.001 kg per kg of roots a day | 0.0028 per kg of roots' carbon for trees and 0.00551 for grasses (Smith et al. 2014, Eq. C14) |
| **Leaching** from one well-mixed layer, P / (W + P) | Two or three layers, or Burns (1975): (P / (P + θ))^x, with P the drainage and x the depth in cm, half of it for nitrate that is spread through the soil, and θ the field capacity as a fraction |

**Life and death, and seeds**

| Today | Better |
|---|---|
| **Self-thinning**: Yoda's −3/2, through 4 kg | Through 10 kg (Gorham 1979; White 1980), or −4/3, from metabolic scaling (Enquist et al. 1998) |
| **`age_mortality_rate`** is the hazard of a day, up to 1 | The probability of a day, 1 − e^(−(H(t + 1) − H(t))) with H(t) = (t / s)³ |
| **`windthrow_mortality`** jumps from 0 to 0.125 at half the critical speed | A continuous threshold |
| **Wind dispersal** takes the falling speed from the seed's mass: 2.0 m/s for a maple's | `SeedProfile`'s own `terminal_velocity`, 0.9 m/s, which nothing uses yet |
| **Thrown seeds** go 12 / √m metres | A distance that grows with the mass; about 42 m^(1/3), m in grams, comes near the greatest distances of two species |
| **Insects' reach** is 500 m | By the bee's size (Greenleaf et al. 2007) |

### Sources still to be read

- [ ] Rawls, Brakensiek & Saxton (1982) itself, for `saturated_conductivity`. Several papers that reprint its table
  agree.
- [ ] Campbell & Norman (1998), ch. 7, to confirm the 0.72 and the 1.4 of the boundary layer, which later papers
  quote.
- [ ] Peel, Finlayson & McMahon (2007), for the tropics' seasons.
- [ ] Bolton (1980), McCree (1972), Weinberger (1950) and Yoda et al. (1963), whose numbers were read in later papers.

No choice is open: what was is in [the conflict register](conflicts.md), section 3.

---

## Completed

### V2.1.0 — the bridges

- Three optional bundles on badal, ushma and pravash themselves ([ADR 004](../adr/004-bridges.md), [the
  guide](../guides/bridges.md)): the air of a badal state and a day's net radiation, the soil's heat properties and its
  temperature in ushma's grid, which was "Soil temperature model" in the backlog, and water that soaks in from pravash's
  ground
- Animals that eat of a pool what they want and leave what they spare
- The core as before: the standard library alone, and no name, signature or value changed

### V2.0.1 — a review of the port

- Every number less than 1 ulp from the exact value of its model where terms cancel too, which 2.0.0 missed in twelve
  functions: exact sums, and a second tier of up to 2,560 bits ([ADR 002](../adr/002-one-error-limit.md))
- The points left open are settled by their sources, and numbers that are kept although a published one differs are
  listed with both ([the conflict register](conflicts.md))

### V2.0.0 — the port to Cyrius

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
- **phenology** — PhenologicalEvent enum, GDD accumulation, chilling hours (Weinberger's model), event thresholds, dormancy break, senescence/dormancy triggers, event_to_growth_stage mapping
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
