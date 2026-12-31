# Vanaspati Roadmap

> Planned work alone. What is done is in the [CHANGELOG](../../CHANGELOG.md), from 0.1.0 on, and what was decided in
> [the conflict register](conflicts.md) and the [ADRs](../adr/README.md).

> **Vanaspati** (Sanskrit: lord of the forest, plant/tree) — botany and plant behavior engine for growth, photosynthesis, seasonal cycles, and ecosystems.

## Scope

Vanaspati owns the **science of plants**: growth models, photosynthesis, seasonal cycles, root systems, pollination, seed dispersal, and ecosystem dynamics. It provides the math; consumers decide what to do with it (render forests, simulate ecosystems, model agriculture).

Vanaspati does NOT own:
- **Math primitives** -> hisab (vectors, geometry, calculus)
- **Rendering** -> soorat/kiran (they consume vanaspati for vegetation visualization)
- **Animal behavior** -> jantu (animals interact with plants via bridges)
- **Weather/climate** -> badal (weather drives plant growth via bridges)
- **Sound synthesis** -> garjan (foliage rustling via garjan's bridge)

## How 2.x work lands

- **The lines below are an order, not a promise of dates.** Where one line needs another, the other comes first. A line
  may take several releases, and what nobody needs yet may wait.
- **A row "Today | Better" changes what a function answers.** The simplified models of 1.0.1 stay until then ([ADR
  003](../adr/003-accuracy-wins.md)). A change needs a source, or mathematics that decides it, a line in the register,
  and both values in the changelog and the migration guide. Section 6 of [the conflict register](conflicts.md) has the
  numbers that are kept although a published one differs, and why.
- **(API)** marks what needs another argument, field or variant. It comes as a function or a record beside the old one,
  so that no caller has to change: a minor release takes no name and no signature away.
- **Sources come first.** What is marked "to read" is read before a number of its line changes.

## 2.3.x — water, snow and frost in the soil

The layers come first: the heat of layers, and leaching in 2.7.x, stand on them.

- [ ] Multi-layer soil hydrology (2–3 layers)
- [ ] Snow accumulation and melt: M = C (T − T_b) a day, C 1.6 to 6.0 mm for each degree-day in C, 2.74 when nothing is
  known (USDA NEH 630, ch. 11, 2004). Today badal's snow soaks in as rain does: of 60 days of 3 mm at −8 °C and 30 days
  at 6 °C on 1 m of loam, 171 mm drain in the frost. Whether frozen soil takes water is to be settled with it
- [ ] Frozen soil: heat of fusion and the conductivity of ice in ushma's grid, without which frost goes too deep. A
  request to ushma first
- [ ] Heat properties of organic soil, and of layers, in `vanaspati_soil_material`, and a conductivity nearer to
  measured soils: Balland and Arp's (2005), which Dai et al. (2019) find the best of seven. Its paper is to be read
- [ ] **To read:** Rawls, Brakensiek & Saxton (1982) itself, for `saturated_conductivity`. Several papers that reprint
  its table agree

| Today | Better |
|---|---|
| **Saturated conductivity** is of 1982, and the soil's texture of 2006 | Saxton & Rawls's own, with their texture: 2594.4, 1207.2, 372, 103.2 and 26.4 mm/day. All five or none; measured means do not favour them |
| **Infiltration**: Kₛ (1 + deficit / depth) | Green & Ampt's (Kₛ / 2) (1 + ψ / depth), with ψ 49.5, 110.1, 88.9, 208.8 and 316.3 mm from sand to clay (Rawls, Brakensiek & Miller 1983) |
| **Drainage**: 60, 40, 25, 15 and 8% of the excess a day | 2.96 x² − 2.62 x + 0.85 of it for a field capacity of x (Suleiman's dissertation, for CERES), or 1 − e^(−Kₛ / (saturation − field capacity)) (SWAT) |
| **(API)** **Soil evaporation** goes with √(content / field capacity) | α√t since the soil was wet (Ritchie 1972) |
| **(API)** **Soil evaporation** stops at the wilting point | A surface layer that dries further (FAO-56's readily evaporable water) |

## 2.4.x — the air over a canopy, and drought

The two changes to `surface_resistance` come in one release.

- [ ] What plants do to wind and water: Manning's n from stems, drag of a canopy, wind at the canopy's top for the seeds
- [ ] **To read:** Campbell & Norman (1998), ch. 7, to confirm the 0.72 and the 1.4 of the boundary layer, which later
  papers quote
- [ ] **To read:** Bolton (1980) itself, for the saturation vapour pressure, whose numbers were read in later papers

| Today | Better |
|---|---|
| **(API)** **Boundary layer**: smooth flow | An argument for the wind's gusts: 1.4 times as much in the open (Campbell & Norman 1998), measured 1.0 to 2.5 |
| **(API)** **Tall canopies**: `penman_monteith_et` has the grass's aerodynamic resistance, 208 / u | Resistance from the canopy's height and roughness |
| **(API)** **The wind's profile** starts from the ground: ln(z / z₀) | ln((z − d) / z₀), with d two thirds of the canopy's height (FAO-56) |
| **`surface_resistance`** counts all the leaves | The active ones: half the leaf area index for dense clipped grass (FAO-56 Eq. 5), for twice the resistance |
| **(API)** **`surface_resistance`** takes 0.0224 m³ of gas a mole, its volume at 0 °C | 0.0241 at 20 °C, for 7% less resistance: volume from the air's temperature and pressure |
| **(API)** **Leaf cooling**: 2.5 °C for each mm/h, 15 °C at most | λE rₐ / (ρ cₚ), less what the leaf absorbs of the light |
| **(API)** **Drought** starts at one share of the soil's water, 0.4 and 0.56, and its lines go through 0 | Thresholds by crop, soil and evaporative demand, and a line that ends above 0 (Sadras & Milroy 1996) |

## 2.5.x — light and the calendar

The length of the day comes first, since a day's photosynthesis follows the sun's course.

- [ ] A day's photosynthesis from a day's light: the light curve over the sun's course, as an exact integral. For Pmax 20,
  α 0.05, 45° N, day 172 and 1952.29 µmol/m²/s at noon it is 0.940 mol/m²
- [ ] **To read:** Peel, Finlayson & McMahon (2007), for the tropics' seasons
- [ ] **To read:** McCree (1972), for light in photons, and Weinberger (1950), for chilling hours, whose numbers were
  read in later papers

| Today | Better |
|---|---|
| **(API)** **Day length** takes the sun's declination from one sine, and sunrise at the moment its centre crosses the horizon | The declination of Spencer (1971) with T = 2π (day − 0.5) / 365, and the angle below the horizon as an argument, as Forsythe et al. (1995) have it: 0, 0.833° for the sun's edge in the refracting air, or 6° for civil twilight. Against sunrise at 0.833° today's day is short by 7.0 minutes in the mean at 0°, 13.7 at 45° N, 7.0 at 45° S, 23.1 at 60° N and 10.7 at 60° S |
| **(API)** **Seasons** start on days 80, 172, 265 and 356 | The date by the year's own equinoxes and solstices |
| **(API)** **The tropics** have the four seasons of 45° N or 45° S | No warm and cold seasons where the climate is tropical, but wet and dry ones, by the rain. The map of Köppen and Geiger's climates (Peel et al. 2007) is to be read for it first |
| **C3 and CO₂**: `co2_factor` at 550 ppm is 1.132, with half-saturation constants that have no source | About 1.3: in the open air at 475 to 600 ppm, light-saturated photosynthesis of C3 plants rose by 31% in the mean (Ainsworth & Long 2005; Ainsworth & Rogers 2007), and C4 plants responded little. The Farquhar model gives it from biochemistry |
| **(API)** **Photosynthesis**: one saturating light curve | Farquhar, von Caemmerer & Berry (1980), beside the light curve |
| **Temperature's effect on photosynthesis**: bells e^(−(T − To)² / w) with w of 200, 150 and 250 | June, Evans & Farquhar (2004), e^(−((T − To) / 18)²), for electron transport |
| **(API)** **Quantum yields** are for a photon absorbed, and are multiplied by all that fall on a leaf | A leaf's absorptance, about 0.84, as an argument |

## 2.6.x — growth and upkeep

- [ ] Height by age for more trees than the oak: Forestry Commission Booklet 34 (1971) has tables for beech, for sycamore,
  ash and birch together, and for conifers
- [ ] A tree's biomass from its diameter by a published law: Jenkins et al. (2003), Tables 4 and 6. The signs in the
  tables are to be checked in the paper by eye

| Today | Better |
|---|---|
| **(API)** **Growth respiration**: 0.25 of the carbon for every tissue | By composition: 0.17 for wheat to 0.39 for soya (Penning de Vries et al. 1989, Table 11) |
| **Maintenance respiration**: Q10 of 2 | 1.5 in newer versions of CLM, by tuning |
| **(API)** **Upkeep of wood**: 0.010 kg C per kg of nitrogen in all the wood | By the sapwood's volume or its nitrogen, with Ryan's 0.218 |
| **(API)** **Leaf area from height**, c H³ | Leaf area by the sapwood's section, 5000 m² per m² for needle trees and 6000 for broadleaved ones (Smith et al. 2014, Eq. B2) |
| **(API)** **Critical nitrogen** is a constant of the tissue | A dilution curve that falls as the plant grows, as the nitrogen nutrition index has it |
| **Plant types** have round values | A sourced table: Smith et al. (2014), Tables B1 and B2; leaf area per mass and light-saturated rates from Kattge et al. (2011) |

## 2.7.x — carbon, nitrogen and phosphorus in the soil

CENTURY's rates come with its own factors for warmth, moisture and texture, or not at all.

- [ ] Phosphorus cycle
- [ ] Litter quality chemistry, the lignin to nitrogen ratio, which the rates of litter in the table stand on

| Today | Better |
|---|---|
| **(API)** **Soil carbon**: `som_turnover_rate` 0.5, 0.02 and 0.001 a year for the active, slow and passive pools, at 25 °C | CENTURY's greatest rates, 7.3, 0.2 and 0.0066 a year (Metherell et al. 1993), the active one times 1 − 0.75 × (silt + clay), with its own factors for temperature, best at 35 °C, and for moisture |
| **(API)** **Soil carbon**: the active pool respires 0.60 of what decays, whatever the soil | 0.85 − 0.68 × (silt + clay), and 0.004 of it straight to the passive pool (Parton et al. 1987) |
| **(API)** **Litter** decays at one rate for each type: 1.5, 0.8, 0.1 and 3 a year | Rates from the lignin to nitrogen ratio |
| **(API)** **Mineralization**: 2% of organic nitrogen a year, at 25 °C | Rates by soil and management; extension services give 1 to 3% a year in the field, which wants 0.050 to 0.057 a year at 25 °C where the mean is 10 °C |
| **(API)** **Nitrogen uptake**: 0.001 kg per kg of roots a day | 0.0028 per kg of roots' carbon for trees and 0.00551 for grasses (Smith et al. 2014, Eq. C14) |
| **(API)** **Leaching** from one well-mixed layer, P / (W + P) | Two or three layers, or Burns (1975): (P / (P + θ))^x, with P the drainage and x the depth in cm, half of it for nitrate that is spread through the soil, and θ the field capacity as a fraction |

## 2.8.x — death, seeds and animals

- [ ] Cover by the height of the animal, and how little a dense herd leaves for each of its own
- [ ] **To read:** Yoda et al. (1963) itself, for self-thinning, whose numbers were read in later papers

| Today | Better |
|---|---|
| **Self-thinning**: Yoda's −3/2, through 4 kg | Through 10 kg (Gorham 1979; White 1980), or −4/3, from metabolic scaling (Enquist et al. 1998) |
| **Thrown seeds** go 12 / √m metres | A distance that grows with the mass; about 42 m^(1/3), m in grams, comes near the greatest distances of two species |
| **(API)** **Insects' reach** is 500 m | By the bee's size (Greenleaf et al. 2007) |

## 2.x.x — when a consumer asks

Each is a part of its own, and wants a consumer's case before its shape is decided.

- [ ] Cohort/individual tracking (size/age-structured)
- [ ] Management operations (tillage, irrigation, harvest, thinning)
- [ ] Spatial grid / landscape processes

## Consumers

| Consumer | What it uses |
|----------|-------------|
| **kiran** | Vegetation in game worlds (forests, grass, crops) |
| **joshua** | Ecosystem simulation, agricultural modeling |
| **garjan** | Foliage rustling, branch creaking (via garjan's bridge) |
| **jantu** | Habitat/food source for creature behavior |

## Boundary with Other Libraries

| Feature | vanaspati | other |
|---------|-----------|-------|
| Plant growth math | Yes | -- |
| Weather/climate data | -- | badal |
| Animal behavior | -- | jantu |
| Fluid dynamics (sap flow) | -- | pravash (future) |
| Vector/matrix math | -- | hisab |
| Vegetation rendering | -- | soorat/kiran |
| Sound synthesis (rustling) | -- | garjan |
