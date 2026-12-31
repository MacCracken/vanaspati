# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [2.2.1] - 2026-12-31

An oak's height by its age, from forestry's yield tables. No name, signature or value of 2.2.0 has changed. kiran had
filed that `growth_model_oak` is grown in ten years. That is what its rate, for days of full growth, comes to when the
season alone multiplies it, and there was nothing to take instead. [The conflict
register](docs/development/conflicts.md#10-height-by-age-added-in-221) has the numbers and the sources.

### Added
- **growth**: `VanaspatiHeightCurve`, Chapman's and Richards' curve A (1 − e^(−k t))^p, with its JSON
- **growth**: `height_curve_oak` — 28.4 m, 0.0000665 a day and 1.28, within 0.07 m of the top heights of oak from 20 to 150
  years in the Forestry Commission's Booklet 34 (1971), Table 70, Yield Class 6: 8.4 m after 20 years, 18.1 after 50 and
  25.2 after 100
- **growth**: `height_curve_bamboo` — a culm of moso bamboo, 13.7 m tall on day 40 (Yen 2016, Table 2)
- **growth**: `height_curve_height_at_day` — the height on a day since the plant began
- **growth**: `height_curve_height_after` — how tall a plant of some height is so many days later. Steps of any length come
  to the same height
- An event for each of the two, truth rows, edges, fuzzing and benches

### Changed
- **docs**: `growth_model_oak` says what its rate wants: the whole of `growing_conditions_to_growth_multiplier`, with which
  the tree is half grown in 29 years of a made-up English climate, and not the season alone, with which it takes 6

## [2.2.0] - 2026-12-23

Where the library was at odds with itself: units that did not meet, a field that nothing used, a jump where nothing
jumps. No name or signature has changed, but five functions answer differently. [The conflict
register](docs/development/conflicts.md#9-at-odds-with-itself-changed-in-220) has both values and the sources.

### Breaking
What a caller has to do is in [the migration guide](docs/guides/migration-from-rust.md#from-210-to-220).
- **biomass**: `allocate` gives dry mass, as its pool says, and not the carbon in it: 1,000 g of carbon, balanced, make
  2.140 kg where 2.1.0 gave 1 kg. **Whoever divided by the carbon must stop.** By organ, from Ma et al. (2018): 0.4685
  of a leaf, 0.4788 of a stem, 0.4564 of a root and 0.4501 of a reproductive organ
- **mortality**: `age_mortality_rate` is the probability of the day, 1 − e^(−(H(t + 1) − H(t))), and not the hazard at
  its start. At 30,000 of 36,500 days: 0.0001084464175087464 → 0.00010844415193731017; at birth 0 →
  4.0165339818053417e-14; on the last of ten days, at the age 9, 0.474609375 →
  0.4109810219195675
- **mortality**: `windthrow_mortality` rises from 0 at half the critical speed, where it jumped to 0.125: r³ →
  (8 r³ − 1) / 7. At 0.8 of that speed: 0.512 → 0.4422857142857143. The shape is the library's own, chosen
  over (2 r − 1)³; the register has both
- **respiration**: `maintenance_respiration` and `partitioned_maintenance_respiration` have one Q10 at every
  temperature, as Biome-BGC has it, and no jump at 0 °C. Of the rate at 20 °C at −5 °C: 0.1 → 0.177; at −20 °C: 0.1 → 0.0625

### Added
- **photosynthesis**: `light_compensation_point_saturating` — the light at which the curve of `photosynthesis_rate` pays
  for respiration, where `light_compensation_point` goes by its first slope
- **dispersal**: `seed_profile_dispersal_distance` — how far a seed goes that falls at its own `terminal_velocity`
- **decomposition**: `daily_som_budget`, with the record `SomBudget` and its JSON — the day of `daily_som_turnover`,
  with what the slow and the passive pool give back to the active one, so that each pool's own balance closes
- **phenology**: `event_to_growth_stage_perennial` — bud break and leaf-out are vegetative growth in a plant that lives
  for years
- An event for each of the first three
- **num**: ln(1 + x) next to x = 0, for the light that pays for a little respiration, with rows of its own in `num.tcyr`

### Changed
- **docs**: the roadmap holds planned work alone, in release lines from 2.3.x to 2.x.x. What was under "Completed" is in
  this changelog
- **docs**: `scripts/docs.py` fails when SECURITY.md does not list the release's line as supported
- **truth**: `gen.py` compares the pools of a function that hands them to a private one to change

### Performance
2.1.0 and 2.2.0 in turns on one host, three runs each, the least time of a call. Over 91 benches the median is 1.003 of
2.1.0's.
- age_mortality_rate: 459 ns → 1,113 ns (+142%), for the exponential that a probability takes
- windthrow_mortality: 888 ns → 1,007 ns (+13%)
- New: light_compensation_point_saturating 1.49 µs, seed_profile_dispersal_distance 0.28 µs, daily_som_budget 5.02 µs,
  where daily_som_turnover takes 5.05, and event_to_growth_stage_perennial 4 ns

## [2.1.0] - 2026-12-23

The bridges: three optional bundles that stand on badal, ushma and pravash themselves. The core is as it was. It needs
the standard library alone, and no name, signature or value of 2.0.1 has changed. [The guide](docs/guides/bridges.md) has
a manifest and a program for each, [ADR 004](docs/adr/004-bridges.md) the reasons.

### Added
- **weather**, the bundle `dist/vanaspati-weather.cyr`, on badal 2.0.0:
  - `vanaspati_air_from_state` — a badal state's temperature, vapour pressure deficit, humidity and pressure, in the
    units and under the names of the core's parameters
  - `vanaspati_daily_net_radiation` — a day's net radiation (MJ/m²) from its sunshine, by FAO-56 Eq. 11 and 37 to 40, the
    argument that `penman_monteith_et` and `reference_et` want first
- **thermo**, the bundle `dist/vanaspati-thermo.cyr`, on ushma 2.0.1:
  - `vanaspati_soil_material` — a soil's conductivity, specific heat and density at the water it holds, by CLM5.0, as a
    material of ushma
  - `vanaspati_soil_grid_update` — gives them to an ushma grid when the water has changed
  - `vanaspati_soil_grid_celsius`, `vanaspati_soil_grid_kelvin` — the soil's temperature at a depth of that grid
- **fluids**, the bundle `dist/vanaspati-fluids.cyr`, on pravash 2.0.1:
  - `vanaspati_soak_ground` — water that stands on pravash's ground soaks into a soil in each cell, by the rate, the
    water and the room there is; what leaves the one is in the other
- **herbivory**: `biomass_pool_remove_forage` — animals eat what they want of what they can reach, and leave what they
  spare; the pool changes, and what each organ lost comes back
- **wide**: a quotient and a square root, for the net radiation next to its roots
- Examples `year` (a meadow through a year with badal and ushma), `slope` (a shower on a slope, with pravash) and `herd`
  (cattle on a hectare of grass)

### Changed
- **bridge**: the comments say where a partner's unit is another: percent, kelvins, radians, mm a day. No code changed
- `lib/` holds badal, hisab, ushma and pravash too, at the tags of `cyrius.cyml`. A program that takes the core alone
  vendors and compiles none of them. On x86_64 with `dce = true`, one that uses nothing new is the same to the byte.
  `lib/` is 6.4 MB larger, and the clone of the tag that `cyrius deps` keeps about 8.5 MB, since git's packed copy of it
  is there too
- `cyrius distlib --all` makes the bundles. It exits 1, since a bridge does not compile alone; `--check` exits 0
- `scripts/gates.sh` holds the lock to the partners' tags, which takes a network or cyrius's cache; builds the bundles
  together, and each bridge as the guide's reader has it, on three targets; and has suites, truth rows, a sweep, fuzzing
  and benches for every bridge
- `scripts/version-bump.sh` says why a bundle does not compile, and exits 1; Ctrl-C ends what `scripts/gates.sh` started
- **logging**: the comment and the README say that sakshi's lines, on stderr or in a file, cut a long event

## [2.0.1] - 2026-12-23

The points that 2.0.0 left open are settled by their sources, and an audit of the whole library found functions that
missed the error limit 2.0.0 claimed. They hold it now. [The audit's report](docs/audit/2026-12-23-audit.md) says what
was looked at, [the conflict register](docs/development/conflicts.md) has both values of every number, and [the migration
guide](docs/guides/migration-from-rust.md#from-200-to-201) what a caller must do.

### Breaking
- **stomata**, **bridge**: `boundary_layer_conductance` and `wind_to_boundary_conductance` take the leaf's **width**, as
  in 1.0.1, and take its characteristic dimension, 0.72 of it, inside (Campbell & Norman 1998). In 2.0.0 they took that
  dimension. 2 m/s and 0.05 m: 0.9297 → 1.0957 mol/m²/s. Pass the width: whoever goes on passing 0.72 of it gets 17.9%
  too much, and the compiler does not notice
- `#must_use` on the JSON functions, the daily balances, the functions that put water or nitrogen in and take it out, and
  those that fill or copy a drawing record: a program that drops such a result gets a warning

### Added
- **wide** — numbers of 256 to 2,560 bits, for the few arguments at which a formula's terms cancel more than 60 of the
  128 bits ([ADR 002](docs/adr/002-one-error-limit.md))
- Suites `edges` (every threshold at it and on both sides, and NaN, the infinities, 0 and -1 for every argument), `flush`
  (every truth row with the processor flushing subnormal numbers to zero), `owned` (every allocation refused in turn,
  live blocks counted) and `wide`; the truth of the drawing records and of the wide numbers in `scripts/truth/`
- 26 log events that 1.0.1 sent and 2.0.0 left out
- **docs**: the audit's report; what is kept although a published number differs, with both values; the better models and
  their sources on the roadmap; the migration guide's section on 2.0.1 and an example of JSON
- **LICENSE**: the text of the GNU GPL version 3, where there was a link

### Changed
- **growth**, **bridge**: growth slows below 0.56 of the plant-available water, not 0.6 (Sadras & Milroy 1996):
  `water_stress_growth_factor(0.3)` 0.5 → 0.5357. `soil_water_to_growth_stress` follows
- **respiration**: seeds and fruits respire 0.25 of the carbon set aside for them, not 0.35 (Penning de Vries et al. 1989,
  Table 11: 14 crops, 0.17 to 0.39, mean 0.254)
- **dispersal**: a dandelion's seed weighs 0.00063 g and falls at 0.39 m/s, not 0.001 g and 0.3 m/s (Cummins et al. 2018)
- **water**: `soil_water_drain` for part of a day is the exponential that 1.0.1 documents, so two halves make a day: sand
  100 mm above field capacity, half a day, 30 → 36.75 mm. A whole day is as it was
- **season**, **soorat**: the south's seasons begin on days 80, 172, 265 and 356 like the north's, not on 83, 174, 263 and
  355: day 172 at 45° S is winter, not autumn
- **evapotranspiration**: 0 at −273 °C and below, and for a pressure below 0, where a meaningless number came
- **ecosystem**: a share above 1 counts as 1 in `shannon_diversity`, and does not take from the sum
- **water**, **nitrogen**: no flux and no removal is negative; a field capacity or wilting point below 0 counts as 0
- A value that is no variant gives NaN whatever the other arguments are; ten functions gave 0 beside an argument that makes
  the answer 0
- A day past 65,535 either way, which is what an f64 passed for one looks like, gives NaN, or −1 for a season; it was day 1
  or 365
- Kept, with sources: photosynthesis slows below 0.4 of the plant-available water; the declination's 23.44°; growth
  respiration of 0.25; clay's conductivity of 14.4 mm/day

### Fixed
- **The error limit.** Twelve functions missed it where terms of opposite sign cancel nearly all of 128 bits:
  `self_thinning_mortality`, at ordinary arguments too (4 plants/m² of 0.5 kg: 1.2e-38 → 0), `windthrow_mortality` next to
  its jump, `growth_model_height_at_day`, `ball_berry_conductance`, `total_biomass_removed`, `daily_som_turnover`,
  `daily_nitrogen_balance`, `daily_water_balance`, `soil_water_add_water`, `penman_monteith_et`, `reference_et` and
  `shannon_diversity`
- A program that has the processor take subnormal numbers for 0 gets the same bits; 68 of 191 functions answered it
  otherwise
- **phenology**, **ecosystem**: a count of elements below 0 or past 2^40 gives NaN; an f64 passed for one crashed
- **ecosystem**: `competition_growth` with an infinite carrying capacity gives NaN for a competitor, a share or a population
  that is infinite or NaN; it left them out
- **water**, **nitrogen**, **decomposition**: NaN was left of an endless store. It stays endless when a part of it leaves,
  and is 0 when all does
- **herbivory**, **growth**, **nitrogen**: NaN where an infinite argument has an answer: `total_biomass_removed` of an
  infinite organ, `height_at_day` for endless time run backwards, `daily_nitrogen_balance` with endless soil water
- **json**, **soorat**, **error**: a reader that succeeds makes `err` no error; a map with a negative count is refused, where
  the text was no JSON; a value that is no variant is always `VANASPATI_ERR_INVALID_PARAMETER`, also when memory runs out;
  `vanaspati_error_display` without a record is refused, where it crashed; the drawing records hold the one NaN and +0
- The quick starts of the README and the migration guide build in a consumer's project: they include `lib/vanaspati.cyr`
- Comments and documents: sources that do not say what they were cited for are gone, coefficients without a source are
  called the library's own, and `infiltration_rate` is no longer called Green and Ampt's model
- **scripts/gates.sh** let a broken tree pass: a suite with two summaries, an exit code beside a good summary, a deleted
  suite, a stale log, a compiler's warning, a source file in no list, a function without truth whose name begins like a
  drawing record's. It builds the documents' programs as a consumer does, too, and asks that every public function is run
- **scripts/version-bump.sh** writes the version in every place, or changes nothing. **CI**: actions for Node 24, the
  installer from the pinned version's tag, checksums under the released names

### Performance
2.0.0 and 2.0.1 in turns on one busy host, the medians of twelve runs each. The 89 benches that take over 200 ns need
0.44 of 2.0.0's time in the geometric mean, and none of them more than before.
- daylight_hours_at_45n: 75.7 µs → 11.2 µs (−85%)
- shannon_diversity_20sp: 250 µs → 57 µs (−77%)
- photosynthesis_rate: 9.0 µs → 2.3 µs (−74%)
- reference_et: 17.9 µs → 6.1 µs (−66%)
- som_turnover_365_days: 8.5 ms → 3.0 ms (−65%)
- nitrogen_balance_365_days: 5.2 ms → 2.3 ms (−56%)
- water_balance_365_days: 2.4 ms → 1.9 ms (−23%)
- Slower by 15 to 46 ns: event_reached 16 → 62 ns, pathway_params 11 → 31 ns, bark_protection 10 → 28 ns,
  from_day_latitude_south 20 → 38 ns, root_stabilization_factor 48 → 63 ns

## [2.0.0] - 2026-12-22

vanaspati is now written in Cyrius (6.7.24). Every feature of the Rust crate 1.0.1 is here. Each number returned lies
less than one ulp from the exact value of its documented model, and is the same on x86_64, aarch64 and Windows.

### Breaking
- **Language**: a Cyrius library, `dist/vanaspati.cyr`, in place of a Rust crate. Names, shapes and how to include it are
  in [the migration guide](docs/guides/migration-from-rust.md); the decision is
  [ADR 001](docs/adr/001-cyrius-port.md).
- **f64 throughout**, where 1.0.1 had f32. Results differ from 1.0.1's in the seventh digit nearly everywhere.
- `boundary_layer_conductance`, `wind_to_boundary_conductance`: the parameter `leaf_width_m` is `leaf_dimension_m`, the
  leaf's characteristic dimension, about 0.72 of its width. The formula is unchanged.
- An enum value that is no variant gives NaN.

### Added
- **num** — 128-bit floating point on integer instructions, in which every formula is worked before one rounding
  ([ADR 002](docs/adr/002-one-error-limit.md))
- **scripts/truth** — every formula stated from its definition and evaluated in MPFR, which the suites are held to
- **scripts/gates.sh** — every check, on three targets, by hand and in CI
- **docs/development/conflicts.md** — each place where 1.0.1 and the accurate value differ, with both

### Changed
Both values for more inputs are in [the conflict register](docs/development/conflicts.md).
- **water**: soil texture is Saxton & Rawls (2006), Table 3. In hundredths, saturation / field capacity / wilting point:
  sand 43/10/5 → 46/10/5, sandy loam 45/20/8 → 45/18/8, loam 46/27/12 → 46/28/14, clay loam 48/32/18 → 48/36/22, clay
  50/38/25 → 50/42/30
- **water**: `saturated_conductivity` is Rawls et al. (1982), as quoted by Ahuja et al. (2007), in mm/day: sand
  1500 → 5040, sandy loam 600 → 621.6, loam 250 → 316.8, clay loam 80 → 55.2, clay 20 → 14.4. `infiltration_rate` follows
- **nitrogen**: `daily_nitrogen_balance` reads loam's pore space from the new table: mineralization at 20 °C and relative
  water content 0.6, 1.4977e-5 → 1.6513e-5 kg N/m²/day for 0.5 kg N/m²
- **evapotranspiration**: `reference_et` is FAO-56 Eq. 6, not Eq. 3 with 70 s/m: up to 1% either way (15 MJ, 20 °C,
  1 kPa, 2 m/s: 5.0335 → 5.0391 mm/day)
- **evapotranspiration**: `surface_resistance` with nothing open: 3.4028235e38 → infinity
- **phenology**: the chilling hours' upper limit is 45 °F: 7.2 → 7.2222 °C

### Fixed
- **allelopathy**: `soil_concentration` decays with the documented half-life of 30 days (a rate of 0.023 → ln 2 / 30)
- **season**: `daylight_hours_at(81, 90)`: 12.0117 → 12 hours, and `growth_modifier_at` there 0.50146 → 0.5
- Digits that f32 lost where terms cancel or underflow: `shaded_photosynthesis_rate`, `photosynthesis_rate` in faint light,
  `growth_inhibition`, `allelopathy_growth_factor`, `establishment_probability` near its threshold, `humidity_to_vpd` in
  nearly saturated air, `frost_mortality`, `dispersal_probability`, `remaining_mass`, and the daily balances of water and
  nitrogen
- **growth**, **bridge**: a logistic curve and a light ratio that overflowed gave NaN; they give their limits
- Documentation: leaf litter's half-life is 5.5 months (it said about 8), and the psychrometric constant at 101.3 kPa is
  0.0674 kPa/°C (it said 0.0665). Hsiao (1973) does not give `water_stress_growth_factor`'s threshold

### Removed
- The Rust sources, kept in `rust-old/` to read; publishing to crates.io; the dependencies hisab, serde, thiserror and
  tracing. `soorat-compat` is no longer a feature: its records are always there

### Performance
- Slower by design, for accuracy and equal bits. Least of seven windows, against criterion's figures for 1.0.1:
  photosynthesis_rate 5 ns → 4.9 µs, reference_et 13 ns → 9.8 µs, daylight_hours_at_45n 31 ns → 40.5 µs,
  water_balance_365_days 5.4 µs → 1.41 ms, som_turnover_365_days 9.4 µs → 4.86 ms

## [1.0.1] - 2026-12-15

P(-1) hardening pass: toolchain and dependency refresh, a review of every
module against its cited sources (FAO-56, Ryan 1991, Parton et al. 1987,
West–Brown–Enquist 1999 / Shinozaki 1964, Weinberger 1950), and a fix for
each confirmed finding. No public item was removed and no signature
changed. Several fixes change numerical results; read **Behavior changes**
before upgrading.

### Behavior changes (migration)
- **evapotranspiration**: `penman_monteith_et` multiplied the aerodynamic
  term by an extra γ and used ρ_a c_p = 1.013 kJ/m³/°C (ρ_a = 1), so the
  drying-power term was ~18× too small. It now follows FAO-56 Eq. 3 with
  ρ_a = P / (1.01 (T + 273) R), and with r_s = 70 s/m agrees with FAO-56
  Eq. 6 within 1%. FAO-56 Example 18 (Brussels): 2.87 → 3.88 mm/day
  (FAO: 3.9); Rn 15, G 1.5, 25 °C, VPD 1.5 kPa, 2 m/s: 3.56 → 5.45 mm/day.
  `reference_et` changes with it. Zero VPD no longer returns 0: the
  radiation term still evaporates (Rn 15, 25 °C: 0 → 3.83 mm/day).
- **respiration**: the live-tissue maintenance coefficient is Ryan's
  (1991) 0.218 kg C/kg N/day at 20 °C (0.0106 mol C/mol N/h; the CLM and
  Biome-BGC base rate). It was 0.025, ~9× too low, so leaf maintenance
  respiration came to ~1% of GPP instead of ~10%. `maintenance_respiration`
  and the non-woody `organ_respiration_coefficient` / leaf term of
  `partitioned_maintenance_respiration` rise by 8.72×. The whole-wood
  coefficient (0.010) is unchanged and documented as an effective rate for
  mostly-dead wood; `maintenance_respiration` is documented as being for
  live tissue (use the partitioned form for whole trees).
- **decomposition**: CENTURY flows (Parton et al. 1987). The slow pool
  respired 0.97 and the passive pool 1.0 of what decomposed; CENTURY
  respires 0.55 of each and recycles 0.42 (slow) and 0.45 (passive) to the
  active pool. `som_transfer_fractions(Slow)` (0.03, 0.97) → (0.03, 0.55),
  `(Passive)` (0.0, 1.0) → (0.0, 0.55); the remainder is the recycled
  fraction. `daily_som_turnover` recycles it and now decomposes all pools
  from the same post-litter state (it was sequential). Day-one
  heterotrophic respiration of `SoilCarbon::temperate_forest()` at 20 °C,
  moisture 0.5: 0.370 → 0.320 g C/m². `Δtotal = litter − Rh` still holds.
- **herbivory**: `compensatory_growth_factor` is the hump-shaped grazing
  optimization curve: 1 + 8c·d(0.5 − d) up to 50% defoliation, then the
  old linear branch. An undamaged plant (d = 0) now gets 1.0; it got the
  largest bonus, 1 + c. Values at 25% (1 + c/2), 50% (1.0) and above are
  unchanged; at 10% with c = 0.3: 1.24 → 1.096.
- **biomass**: `height_to_diameter` uses D ∝ H^1.5 (elastic similarity,
  H ∝ D^(2/3), as in the cited West–Brown–Enquist 1999). The exponent was
  0.67 — the inverse relation, under which doubling height added only 59%
  to diameter. `height_to_leaf_area` uses leaf area ∝ H³ (pipe model, leaf
  area ∝ D²) instead of H^1.5, which gave a 1 m seedling 8 m² of leaves.
  Documented coefficients change: diameter oak 0.04 → 0.0048 m^-0.5
  (25 m → 0.60 m), leaf area 8.0 → 0.04 m^-1 (25 m → 625 m²). Callers
  passing their own coefficients must refit them.
- **nitrogen**: `daily_nitrogen_balance` takes relative water content (as
  documented) and passed it unconverted into the mineralization moisture
  curve, which is on the water-filled-pore-space scale (optimum 0.6 ≈ field
  capacity). Mineralization peaked at RWC 0.6 and fell to 13.5% of optimum
  at field capacity. RWC is now mapped to loam-reference WFPS
  (0.26 at wilting point, 0.59 at field capacity) for mineralization; uptake
  still uses RWC. Mineralization relative to optimum: RWC 1.0 0.135 → 0.998,
  RWC 0.6 1.0 → 0.77, RWC 0.0 0.011 → 0.24.
- **water**: `daily_water_balance` no longer evaporates below wilting point.
  Evaporation continued at ~2/3 of potential at wilting point and could
  empty a 1 m column, after which rain first had to refill that dead water.
  Results are unchanged while the soil is above wilting point.
- **water**: `infiltration_rate` treats a negative deficit as 0 (a soil
  wetter than saturation returned a negative rate).
- **integration/soorat**: `SeasonalColor::at_day` uses the hemisphere of
  its latitude (it used the northern-hemisphere season everywhere: day 180
  at 45°S was summer green). `GrowthVisualization::from_model` uses the
  corrected allometry with broadleaf defaults: a 25 m tree is 0.60 m thick
  with 625 m² of leaves (was 0.43 m and 37.5 m²). `EcosystemMap::uniform`
  returns an empty `[0, 0]` map when `nx × ny` overflows (it panicked in
  debug builds and wrapped in release).
- **growth**: `growth_stage` returns `Seed` for NaN heights (was
  `Senescence`); `GrowthModel::height_at_day` returns 0 for a non-positive
  `max_height` (was NaN at day 0).
- **photosynthesis**: `light_compensation_point` returns 0 for a
  non-positive respiration rate (was negative).

### Changed
- **MSRV raised to 1.100** (edition 2024 remains the latest edition). The
  toolchain is stable 1.100.1; CI's MSRV job runs on 1.100.
- Dependencies set to their latest releases: hisab 1.4.0, serde 1.0.230,
  thiserror 2.0.21, tracing 0.1.45, tracing-subscriber 0.3.24.
  Dev-dependencies: criterion 0.8.2 (benches use `std::hint::black_box`),
  serde_json 1.0.157.
- `hisab` is built with `features = ["transforms", "num"]` (was also
  `calc`): vanaspati only uses `inverse_lerp`. hisab 1.4.0's `transforms`
  does not compile without `num`, so `num` stays.
- The Q10 soil temperature factor and the soil moisture bell curve exist
  once: `temperature_decomposition_factor` / `moisture_decomposition_factor`
  wrap untraced crate-private cores that `daily_decomposition_rate`,
  `daily_som_turnover`, `nitrogen::mineralization_rate` and
  `allelopathy::soil_concentration` call directly (the last two had private
  copies; results are identical). The respiration
  temperature factor and coefficients live in one place, and
  `partitioned_maintenance_respiration` uses `organ_respiration_coefficient`.
  `SoilWater::new` reads its texture table from a shared
  `volumetric_fractions` (also used by the nitrogen WFPS mapping).
- Docs corrected: `SoilNitrogen` units (0.001 kg N/m² is 1 g/m² = 10 kg N/ha,
  not 10 g/m²); the chill model is Weinberger's (1950) Chilling Hours model,
  not the Utah model; `Season::from_day` uses astronomical, not
  meteorological, season boundaries; `windthrow_mortality`'s
  `critical_speed_ms` is where mortality reaches 1.0 (the 50% point is
  0.79×); `RootSystem::water_uptake_mm` takes the rate as mm/day for 1 m²
  (it is not scaled by area); `RootVisualization::water_uptake_rate` is
  liters/day (was documented as m³/s); `GrowthVisualization::leaf_area` is
  total leaf area in m² (was documented as LAI); `surface_resistance`'s
  0.0224 m³/mol is the molar volume at 0 °C, not 20 °C;
  `net_benefit_ratio`'s formula; `boundary_layer_conductance` cites
  Campbell & Norman (1998); `soil_temperature_to_root_activity` is 0.32 at
  5 °C (not "nearly inactive"); `moisture_decomposition_factor`'s tails;
  `dispersal_distance` notes that it does not use
  `SeedProfile::terminal_velocity`; `lib.rs` lists every module.
- Removed the redundant `package.homepage` (cargo 1.100 warns when it
  equals `repository`); docs.rs builds with all features.
- CI: `actions/checkout` v7, `codecov-action` v7, `action-gh-release` v3;
  `cargo install --locked`.
- cargo-deny checks all features, allows unused licenses in the allow-list
  (policy, not inventory) and denies wildcard dependencies.
- `scripts/bench-history.sh` writes a `# <date> <rev> <label>` header before
  each run and keeps only result lines.
- SECURITY.md lists 1.0.x as supported (it still listed 0.1.x).

### Added
- Regression tests for every fix above (701 → 728 tests): FAO-56 Example 18
  and Eq. 6 agreement for Penman-Monteith, Ryan's rate, CENTURY fractions
  and 30-year carbon conservation, the compensation hump, elastic
  similarity and pipe-model consistency, field-capacity mineralization,
  the wilting-point floor, southern-hemisphere colors, map overflow, and
  NaN guards.
- Benchmarks: `som_turnover_365_days`, `water_balance_365_days`,
  `nitrogen_balance_365_days` (cost per simulated year),
  `partitioned_maintenance_respiration`, `light_compensation_point`.

### Performance
Measured as an A/B on one machine: the 1.0.0 source and this release,
both built with rustc 1.100.1 and criterion 0.8.2, pinned to one core
(`taskset -c 15`), two interleaved rounds of 3 s measurements, means. The
full-suite runs are in `bench-history.csv` under the baseline (criterion
0.5), post-review and final headers.

| Benchmark | 1.0.0 | 1.0.1 | Change |
|---|---:|---:|---|
| `daily_som_turnover` | 30.3 ns | 23.8 ns | −21%: pools decomposed from one state, untraced shared soil factors |
| `som_turnover_365_days` | 10.27 µs | 9.16 µs | −11% |
| `daily_decomposition_rate` | 10.8 ns | 9.3 ns | −14%: untraced shared soil factors |
| `soil_concentration` | 14.9 ns | 14.4 ns | −3% |
| `partitioned_maintenance_respiration` | 8.54 ns | 8.28 ns | −3% |
| `mineralization_rate` | 9.46 ns | 9.22 ns | −3% |
| `daily_water_balance` | 23.3 ns | 22.8 ns | −2% |
| `maintenance_respiration` | 5.78 ns | 5.69 ns | −2% |
| `compensatory_growth_factor` | 1.55 ns | 1.53 ns | −1% |
| `water_balance_365_days` | 5.28 µs | 5.35 µs | +1% |
| `penman_monteith_et` | 14.1 ns | 14.5 ns | +3%: air density from P and T |
| `reference_et` | 13.7 ns | 14.1 ns | +3% |
| `daily_nitrogen_balance` | 24.8 ns | 26.5 ns | +7%: RWC → WFPS mapping for mineralization |
| `nitrogen_balance_365_days` | 8.15 µs | 8.96 µs | +10% |
| `light_compensation_point` | 0.79 ns | 1.96 ns | +146%: now traced, like every other operation |

The nitrogen mapping was +13% / +19% as first written; precomputing the
loam constants (no division on the hot path) brought it to +7% / +10%.


## [1.0.0] - 2026-03-29

### Added
- **respiration** — `maintenance_respiration` (Ryan 1991, N-proportional × Q10 temperature), `growth_respiration` (Penning de Vries 1975, 25% construction cost), `partitioned_maintenance_respiration` (organ-specific coefficients), `total_autotrophic_respiration`, `net_primary_productivity_carbon` (NPP = GPP - Ra), `organ_respiration_coefficient`, `growth_respiration_fraction`
- **lai** — `LeafHabit` enum (Deciduous, Evergreen, DroughtDeciduous), `lai_from_biomass` (SLA-based), `seasonal_lai_multiplier` (hemisphere-aware phenology), `drought_leaf_retention` (habit-dependent), `frost_leaf_loss`, `effective_lai` (combining all factors), `max_lai`
- **evapotranspiration** — Penman-Monteith `penman_monteith_et` (FAO-56 energy balance), `reference_et` (grass reference), `surface_resistance` (stomatal conductance → canopy resistance), `svp_slope`, `psychrometric_constant`
- **pft** — `PftType` enum (7 types: TropicalBroadleafEvergreen, TemperateBroadleafDeciduous, TemperateNeedleleafEvergreen, BorealNeedleleafEvergreen, C3Grass, C4Grass, Shrub), `PftParams` complete parameter struct (photosynthesis, growth, leaf, allocation, root, mortality, N), `from_type` preset loader
- **photosynthesis** — `co2_factor` (Michaelis-Menten CO₂ fertilization, C3/C4/CAM-specific half-saturation), `photosynthesis_rate_co2` (CO₂-sensitive photosynthesis)
- **decomposition** — CENTURY-style `SoilCarbon` 3-pool model (active/slow/passive SOM), `SomPool` enum, `som_turnover_rate`, `som_transfer_fractions`, `daily_som_turnover` with heterotrophic respiration, `SomFluxes` summary
- **water** — `SoilType` enum (Sand, SandyLoam, Loam, ClayLoam, Clay), `SoilWater` struct with hydraulic properties (Saxton & Rawls 2006), presets (sand, loam, clay), `add_water`/`remove_water`/`drain` state mutation, `relative_water_content`, `available_water_mm`, `deficit_mm`, `saturated_conductivity` (Rawls 1982), `infiltration_rate` (Green-Ampt), `soil_evaporation` (Philip stage-2), `WaterFluxes` summary struct, `daily_water_balance` combining rainfall→infiltration→drainage→transpiration→evaporation
- **root** — `root_zone_fraction(soil_depth)` scales water access by root depth vs soil depth; `water_uptake_mm(soil, demand)` extracts water limited by root capacity, zone available water, and transpiration demand
- **photosynthesis** — `water_stress_factor(rwc)` direct drought stress on photosynthesis (Sinclair & Ludlow 1986 threshold at RWC=0.4)
- **growth** — `water_stress_growth_factor(rwc)` drought stress on growth (Hsiao 1973, threshold at RWC=0.6 — growth declines before photosynthesis); `growth_stage(height, max_height)` maps height fraction to lifecycle stage
- **nitrogen** — `SoilNitrogen` struct (available + organic N pools), presets (fertile, forest, poor), `mineralization_rate` (Q10 temp + moisture bell curve), `nitrogen_uptake` (demand/root/moisture-limited), `nitrogen_leaching` (Burns 1980 mixing model), `nitrogen_stress_factor` (Ågren 1985 critical N dilution), `critical_n_concentration` (conifer vs broadleaf), `plant_n_demand`, `NitrogenFluxes` summary, `daily_nitrogen_balance` combining mineralization→uptake→leaching
- **herbivory** — `HerbivoryType` enum (Grazing, Browsing, Frugivory, RootFeeding), `organ_vulnerability` target fractions, `biomass_removal` and `total_biomass_removed` per-organ removal, `compensatory_growth_factor` (overcompensation at light defoliation), `herbivory_mortality` (threshold at 70% defoliation)
- **succession** — `SuccessionalStage` enum (Pioneer, MidSuccessional, Climax), `shade_tolerance`, `max_growth_rate_multiplier`, `typical_lifespan_years`, `establishment_probability` (light-dependent with stage-specific response curves), `competitive_displacement`, `effective_growth_multiplier` (pioneer-climax crossover under canopy)
- **reproduction** — `VegetativeMethod` enum (Runner, Rhizome, RootSprout, Layering), `spread_distance_m`, `base_ramet_rate`, `ramet_cost_fraction`, `resource_limited_ramets` (water/N-limited), `clonal_area_m2` (radial expansion), `parent_cost_kg` (biomass investment capped at parent mass)
- **mycorrhiza** — `MycorrhizalType` enum (Ectomycorrhizal, Arbuscular, Ericoid), `nutrient_enhancement` (N/P multipliers from Hoeksema 2010), `carbon_cost_fraction`, `colonization_rate` (P-dependent), `enhanced_n_uptake`, `net_benefit_ratio` (cost-benefit analysis), `hyphal_reach_m`
- **allelopathy** — `AllelopathicPotency` enum (None, Mild, Moderate, Strong), `production_rate`, `soil_concentration` (accumulation + Q10/moisture decay), `growth_inhibition` and `germination_inhibition` (dose-response curves), `daily_input`
- **fire** — `FireStrategy` enum (Sensitive, Resprouter, ThickBarked, Serotinous), `bark_protection`, `resprout_vigor` (intensity-dependent), `serotinous_release`, `post_fire_establishment` (advantage multiplier), `fire_return_interval_years`
- **mortality** — added `fire_mortality` (intensity × bark protection), `disease_mortality` (stress-amplified background rate), `windthrow_mortality` (cubic wind response, soil saturation effect); added `Fire` and `Windthrow` to `MortalityCause` enum
- **bridge** — `herbivore_to_biomass_loss` jantu feeding bridge, `light_to_successional_advantage` succession bridge, `nitrogen_to_growth_stress` N stress bridge; `soil_water_to_photosynthesis_stress(rwc)` and `soil_water_to_growth_stress(rwc)` water stress bridges; pravash bridges: `wind_to_boundary_conductance`, `humidity_to_vpd`
- **stomata** — Ball-Berry stomatal conductance model (`ball_berry_conductance`), `saturation_vapor_pressure` (Magnus-Tetens), `vapor_pressure_deficit`, `transpiration_rate`, `instantaneous_wue`, `drought_stomatal_factor` (anisohydric/isohydric), `vpd_stomatal_factor`, `boundary_layer_conductance` (Jones 2014), `total_leaf_conductance` (series resistance), `StomatalBehavior` enum
- **phenology** — `PhenologicalEvent` enum (DormancyBreak, BudBreak, LeafOut, Flowering, FruitSet, LeafSenescence, DormancyOnset), `growing_degree_days` and `accumulated_gdd` heat sum accumulation, `gdd_threshold` with literature values for temperate deciduous trees, `event_reached` and `phenological_progress`, `chilling_contribution` and `accumulated_chill` (Utah model, 0–7.2°C), `dormancy_broken`, `senescence_triggered` (photoperiod + temperature), `dormancy_onset_triggered` (short days or frost), `event_to_growth_stage` mapping

### Fixed
- **photosynthesis** — negative `quantum_yield` now returns 0 instead of negative rate
- **photosynthesis** — negative `extinction_k` in canopy functions now guarded (was exponential overflow)
- **season** — `daylight_hours_at` at ±90° latitude no longer produces wrong results (tan singularity clamped)
- **root** — added `RootSystem::mangrove()` preset for adventitious root type
- **Cargo.toml** — restored `hisab` dependency for math primitives (inverse_lerp, remap, transforms)

## [0.2.0] - 2026-03-29

### Added
- **dispersal** — `DispersalMethod` enum (Wind, Animal, Gravity, Water, Explosive), `SeedProfile` struct with presets (dandelion, maple, acorn, coconut), `dispersal_distance` with method-specific formulas, `dispersal_probability` with exponential decay kernel
- **biomass** — `BiomassPool` struct with presets (oak, bamboo, grass), `AllocationStrategy` enum (Balanced, StressedRoot, Reproductive), `allocate` carbon partitioning, `height_to_diameter` and `height_to_leaf_area` allometric scaling
- **mortality** — `MortalityCause` enum, `age_mortality_rate` (Weibull hazard), `self_thinning_mortality` (Yoda's -3/2 power law), `frost_mortality` (logistic threshold), `drought_mortality` (quadratic deficit)
- **photosynthesis** — `PhotosynthesisPathway` enum (C3, C4, CAM), `pathway_params`, `temperature_factor_c4` (σ²=150, optimum 32°C), `temperature_factor_cam` (σ²=250, optimum 28°C); Beer-Lambert canopy light: `canopy_light_at_depth`, `understory_light_fraction`, `light_interception`, `shaded_photosynthesis_rate`
- **season** — `daylight_hours_at(day, latitude)` using sunrise equation, `growth_modifier_at(day, latitude)` continuous daylight-based modifier, `Season::from_day_latitude` hemisphere-aware
- **decomposition** — `LitterType` enum (Leaf, FineRoot, Wood, Reproductive), Q10 temperature factor, moisture bell curve, exponential decay (`remaining_mass`, `mass_decomposed`), `nitrogen_release` with C:N ratio, `half_life_days`
- **bridge** — 13 cross-crate bridge functions: badal (solar_to_par, atmosphere_to_photosynthesis_inputs, rainfall_to_water_supply, frost_risk_to_mortality, frost_to_dormancy, wind_to_dispersal_speed, growing_conditions_to_growth_multiplier), ushma (soil_temperature_to_root_activity, soil_temperature_to_growth_factor, evapotranspiration_cooling, wet_bulb_to_heat_stress), jantu (canopy_to_habitat_score, seed_production_to_food)
- **integration/soorat** — feature-gated `soorat-compat` visualization: `GrowthVisualization`, `RootVisualization`, `EcosystemMap`, `SeasonalColor`

## [0.1.0] - 2026-03-29

### Added
- **growth** — `GrowthStage` enum, `GrowthModel` struct with logistic growth, presets (oak, bamboo, grass)
- **photosynthesis** — light response curve, light compensation point, water use efficiency, temperature factor
- **season** — `Season` enum, day-of-year mapping (NH), daylight hours, growth modifiers
- **root** — `RootType` enum, `RootSystem` struct with depth/spread/uptake, presets (oak, grass), stabilization factor
- **pollination** — `PollinationMethod` enum, distance-based probability
- **ecosystem** — Lotka-Volterra competition, Shannon-Wiener diversity, net primary productivity
- **error** — `VanaspatiError` enum, `Result` type alias
- **logging** — optional tracing subscriber via `logging` feature
- **docs** — README.md, CLAUDE.md, CHANGELOG.md, CONTRIBUTING.md, SECURITY.md, architecture overview
- **lib** — complete re-exports for all public types and functions
- **all modules** — tracing instrumentation, unit documentation with physical units

### Changed
- **season** — `from_day` clamps input to 1–365 instead of silently mapping invalid days
- **logging** — `init()` uses `try_init()` to avoid panic on double initialization
- **pollination** — guard against negative distances
- **Cargo.toml** — deprecated SPDX identifier `GPL-3.0` → `GPL-3.0-only`
