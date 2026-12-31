# Conflicts: vanaspati 1.0.1, 2.0.0 and the accurate values

Each line has the inputs, what an earlier version returned, and what the library returns now. Every value in a column
**Now** or **Exact** is worked from `scripts/truth/model.py` in MPFR, or by exact arithmetic, and not taken from the
port; a NaN or an infinity follows from the rule beside it.

- **1.0.1** is the Rust crate, with its f32 results in the shortest form that reads back. They were taken from the
  compiled crate for this list alone. Those under "worked by hand" in section 2 were worked in f32 steps from its
  text, since the crate is not built again. No test or gate uses any of them.
- **2.0.0** is the first release in Cyrius. Its values come from the bundle it was released with.

Sections 1 to 5 were written for 2.0.0 and 2.0.1. Where 2.2.0 changed the model of a function they name, section 9 has
its values since.

The decisions are explained in [ADR 003](../adr/003-accuracy-wins.md), and the error limit in [ADR
002](../adr/002-one-error-limit.md).

| Section | |
|---|---|
| [1](#1-a-cited-source-says-otherwise-changed-in-200) | Constants that a cited source gives otherwise, changed in 2.0.0 |
| [2](#2-exact-mathematics-says-otherwise-changed-in-200) | What f32 lost, changed in 2.0.0 |
| [3](#3-the-points-that-200-left-open-settled) | The points that 2.0.0 left open, settled |
| [4](#4-found-in-200-changed) | What a review of 2.0.0 found, changed in 2.0.1 |
| [5](#5-numbers-that-200-computed-wrongly) | Numbers with which 2.0.0 missed the error limit |
| [6](#6-kept-although-a-published-number-differs) | What is kept although a published number differs |
| [7](#7-documented-simplifications-kept) | Documented simplifications |
| [8](#8-the-bridges-own-choices) | What the bridges of 2.1.0 choose for themselves |
| [9](#9-at-odds-with-itself-changed-in-220) | Where the library was at odds with itself, changed in 2.2.0 |
| [10](#10-height-by-age-added-in-221) | The heights of an oak and of a bamboo by their age, added in 2.2.1 |

## 1. A cited source says otherwise: changed in 2.0.0

### Soil texture: Saxton & Rawls (2006), Table 3

Read in the paper. By volume, as saturation / field capacity / wilting point:

| `SoilWater::new` | 1.0.1 | Now |
|---|---|---|
| sand | .43 / .10 / .05 | **.46** / .10 / .05 |
| sandy loam | .45 / .20 / .08 | .45 / **.18** / .08 |
| loam | .46 / .27 / .12 | .46 / **.28** / **.14** |
| clay loam | .48 / .32 / .18 | .48 / **.36** / **.22** |
| clay | .50 / .38 / .25 | .50 / **.42** / **.30** |

Nitrogen's moisture curve reads loam's pores from this table, so it moves too: `daily_nitrogen_balance` of 0.005 and
0.5 kg N/m² at 20 °C, demand 0.0005, roots 0.5, drainage 10 of 200 mm:

| Mineralized (kg N/m²/day) | 1.0.1 | Now |
|---|---|---|
| relative water content 0.6 | 1.4977428e-05 | 1.6512770948385464e-05 |
| relative water content 0.2 | 7.583804e-06 | 9.726299558681984e-06 |

The same table gives each texture's sand and clay, which `vanaspati_soil_material` takes since 2.1.0, in percent by
weight: 88 and 5, 65 and 10, 40 and 20, 30 and 35, 25 and 50, from sand to clay.

### Saturated conductivity: Rawls, Brakensiek & Saxton (1982)

**The paper itself was not read.** The class values are those that Ahuja et al. (2007), Table 1, and Ghanbarian et al.
(2017), Table 1, quote from it, in cm/h times 240. The point about clay is in section 3.

| `saturated_conductivity` (mm/day) | 1.0.1 | Now |
|---|---|---|
| sand | 1500 | 5040 |
| sandy loam | 600 | 621.6 |
| loam | 250 | 316.8 |
| clay loam | 80 | 55.2 |
| clay | 20 | 14.4 |
| `infiltration_rate`: loam, deficit 50 mm, front 100 mm, rain 60 mm/h | 15.625 | 19.8 |
| the same, sand, rain 500 mm/h | 93.75 | 315.0 |
| the same, clay, rain 60 mm/h | 1.25 | 0.9 |

### Reference evapotranspiration: FAO-56 Eq. 6

Read in FAO-56. Eq. 6 defines ET₀, with 0.408, 900 and 0.34. 1.0.1 used Eq. 3 with a surface resistance of 70 s/m, of
which Eq. 6 is the rounded form.

| `reference_et` (Rn, T, VPD, wind) | 1.0.1 | Now |
|---|---|---|
| 13.28, 16.9 °C, 0.589, 2.078 (FAO's Example 18, at sea level) | 3.8687844 | 3.8705787771424185 |
| 15, 20 °C, 1, 2 | 5.0335217 | 5.039123941311312 |
| 25, 35 °C, 3, 4 | 11.752135 | 11.776486658712878 |

### Chilling hours: Weinberger (1950)

The limit is 45 °F, 65/9 °C, which is 7.2222… and not 7.2.

| `chilling_contribution` | 1.0.1 | Now |
|---|---|---|
| 7.2 °C | 1 | 1 |
| 7.21 °C | 0 | 1 |
| 7.23 °C | 0 | 0 |

## 2. Exact mathematics says otherwise: changed in 2.0.0

| What, and at what | 1.0.1 | Now | Why |
|---|---|---|---|
| `soil_concentration(1, 0, 25, 0.6)` | 0.9772625 | 0.9771599684342459 | The documented half-life of 30 days is a rate of ln 2 / 30 = 0.0231049, not 0.023 |
| `surface_resistance(0, 3)` | 3.4028235e+38 | infinity | A canopy with nothing open lets nothing through |
| `daylight_hours_at(81, 90)` | 12.011666 | 12 | The declination is 0 that day; the pole has its equinox |
| `growth_modifier_at(81, 90)` | 0.5014583 | 0.5 | The same |
| `wet_bulb_to_heat_stress(308.15)` | 1 | 0.9999999999999968 | The f64 nearest 308.15 is 2.3e-14 below it |
| `atmosphere_to_photosynthesis_inputs(273.15, 0)`, temperature | 0 | -2.2737367544323207e-14 | The same, for 273.15 |
| `shaded_photosynthesis_rate(20, 0.05, 1, 8, 0.9)` | 3.695488e-05 | 3.7329255581957556e-05 | f32 lost digits in 1 − e^−x; 1% here |
| `photosynthesis_rate(20, 0.05, 0.001)` | 5.00679e-05 | 4.9999937500052084e-05 | The same |
| `growth_inhibition(0.001, 1)` | 0.0009995103 | 0.0009995001666250085 | The same |
| `allelopathy_growth_factor(1, 14)` | 8.34465e-07 | 8.315287191035679e-07 | The same |
| `allelopathy_growth_factor(1.5, 14)` | 0 | 7.582560427911907e-10 | The same |
| `humidity_to_vpd(25, 0.99999)` | 3.170967e-05 | 3.167429436172869e-05 | The same, in 1 − RH |
| `establishment_probability(0.8500000001, pioneer)` | 0 | 2.5819887176306124e-05 | f32 cannot tell the light from 0.85 |
| `establishment_probability(0.2, climax)` | 3.469447e-16 | 1.925929944387236e-34 | f32's error in 0.2, squared |
| `frost_mortality(20, -10)` | 0 | 7.667648073722e-53 | f32 underflows |
| `dispersal_probability(gravity, 400)` | 0 | 1.2418498224782118e-58 | The same |
| `remaining_mass(1, 0.05, 2100)` | 0 | 2.5065674758999387e-46 | The same |
| `daily_nitrogen_balance` above, leached (kg N/m²) | 0.00022452274 | 0.0002245958462356374 | f32 lost a day's small changes |

More of the kind, with 1.0.1's values **worked by hand** in f32 from its text:

| What, and at what | 1.0.1 | Now | Why |
|---|---|---|---|
| `daylight_hours_at(355, 66.56)` | 0.035091624 | 0.03480821965737839 | f32 lost digits beside the polar night |
| `drought_mortality(99.999, 100)` | 1.0027179e-10 | 1.0000000000095497e-10 | In 1 − x near 0 |
| `GrowthModel::oak().daily_growth(24.9999)` | 4.991869e-07 | 4.999979999988347e-07 | The same |
| `self_thinning_mortality(2.5199, 1)` | 2.3007393e-05 | 2.297718570319346e-05 | The same |
| `pollination_probability(insect, 499.99)` | 2.002716e-05 | 1.999999999998181e-05 | The same |
| `competition_growth(974.9, 0.1, 1000, 50, 0.5)` | 0.009744807 | 0.009749000000002218 | The same |
| `mass_decomposed(10, 0.0001, 1)` | 0.0010004044 | 0.000999950001666625 | In x − x e^−kt |
| `light_interception(0.0001, 0.5)` | 5.0008297e-05 | 4.9998750020833077e-05 | In 1 − e^−x |
| `daily_water_balance`, transpired: 140.001 mm in loam that wilts at 140 mm, demand 5 mm | 0.0010070801 | 0.0010000000000047748 | In x − y near 0 |
| `height_at_day(-1000000)`, 0.01 a day, of a plant of 25 m that began at 25 m | NaN | 25 | f32 overflows |
| `light_to_successional_advantage(1e-25)` | infinity | 5.711864023679134e+36 | f32 underflows, and is divided by |
| `wind_to_dispersal_speed(1, 1e300, 1e300, 1e-300)` | 0 | 1 | An f64 overflows |

**Away from such cancellations, thresholds and underflows** the two agree to f32's rounding, about 6e-8 of the value a
step: `photosynthesis_rate(20, 0.05, 800)` was 17.293295 and is 17.293294335267746.

An argument that was an f32 is itself another number. 1.0.1 put `growth_stage(0.95f32, 1)` in senescence, though that
f32 is 0.949999988; the port calls 0.949999988 fruiting and 0.95 senescence.

**Mistakes in 1.0.1's documentation**: leaf litter's rate of 1.5 a year is a half-life of 5.5 months, not "about 8".
The psychrometric constant at 101.3 kPa is 0.0674 kPa/°C, not 0.0665, which is its value at 100 kPa.

## 3. The points that 2.0.0 left open: settled

2.0.0 kept 1.0.1's choice in each and asked. The rule that settles them is [ADR 003](../adr/003-accuracy-wins.md)'s: a
source that states the number for this very quantity decides.

| What | Until 2.0.0 | The other value | Now | Source |
|---|---|---|---|---|
| Where drought starts to slow photosynthesis: `water_stress_factor(0.3)` | threshold 0.4: 0.75 | 0.3 or lower: 1 | **kept**: 0.75 | Sadras & Milroy (1996), Field Crops Research 47:253–266: gas exchange starts to fall at 0.40 (standard error 0.03) of the plant-available water, crops pooled. For forests 0.4 too (Granier et al. 1999, 2007). 0.3 to 0.2 is Sinclair & Ludlow's (1986), for the transpiration of grain legumes |
| Where drought starts to slow growth: `water_stress_growth_factor(0.3)` | threshold 0.6: 0.5 | 0.56: 0.5357142857142857 | **0.56** | Sadras & Milroy (1996): 0.56 is their mean for the expansion of tissue. Hsiao (1973), whom 1.0.1 cites, has the order, growth before gas exchange, and no number |
| the same at 0.5 | 0.8333333333333334 | 0.8928571428571429 | **0.8928571428571429** | `soil_water_to_growth_stress` follows |
| What `boundary_layer_conductance(2, 0.05)` does with a leaf's width (mol/m²/s) | takes it for the characteristic dimension d: 0.9297096320895035 | takes d = 0.72 of it: 1.095673308974897 | **1.095673308974897** | Campbell & Norman (1998), ch. 7: 0.147 √(u/d), d = 0.72 of the width, read in later papers that quote the book, which was not read itself. 1.0.1 calls the argument a width, and so does the library. `wind_to_boundary_conductance` follows |
| The sun's greatest declination: `daylight_hours_at(172, 60)` (h) | 23.44°: 18.489739807129105 | 23.45°: 18.49389597621384 | **kept**: 18.489739807129105 | The Earth's tilt is 23.44° to two places from 1956 to 2032 (IAU 2006), and the sun's greatest declination at noon in 2000 to 2027 is 23.434 to 23.441° (JPL DE441). With the sun's own declination on day 172 the same equation gives 18.4888 h. 23.45° is Cooper's (1969), as Duffie & Beckman quote him. 1.0.1 does not cite him |
| What building tissue respires of the carbon set aside | 0.25 | 0.20 to 0.26 | **kept**: 0.25 | A growth yield of 0.75 (McCree 1970; Thornley 2011, Annals of Botany 108:1365–1380). The range is what 2.0.0 quoted from Amthor & Baldocchi (2001), whose chapter could not be read again |
| the same for seeds and fruits: `growth_respiration_fraction(true)` | 0.35 | 0.25 | **0.25** | Penning de Vries et al. (1989), *Simulation of ecophysiological processes of growth in several annual crops*, Table 11: 0.17 (wheat, rice) to 0.39 (groundnut, soya), 0.254 in the mean of 14 seeds and fruits. Poorter & Villar (1997) agree that seeds cost about what leaves do. 0.35 fits seeds rich in oil or protein only |
| Clay's `saturated_conductivity` (mm/day) | 14.4 | 21.6 | **kept**: 14.4 | 0.06 cm/h in Ahuja et al. (2007), Ghanbarian et al. (2017), the HELP model's User's Guide, Table 4, and HELP 4.0. The 0.09 cm/h of HELP's Engineering Documentation, Table 1, is silty clay's, whose row is repeated there |

More of the boundary layer, in mol/m²/s: (1, 0.05) 0.6574039853849382 → 0.7747580267412529; (0.5, 0.02) 0.735 →
0.8662058069535207; (2, 1) 0.20788939366884499 → 0.245. A caller who passed 0.72 of the width to 2.0.0 passes the
width; otherwise the answer is 17.9% too large.

## 4. Found in 2.0.0: changed

In 2.0.1. 1.0.1 does as 2.0.0 does, in f32, unless the row says otherwise.

| What, and at what | 2.0.0 | Now | Why |
|---|---|---|---|
| `seed_profile_dandelion` | 0.001 g, 0.3 m/s | 0.00063 g, 0.39 m/s | Cummins et al. (2018), Nature 562:414–418: 0.63 mg and 39.1 cm/s |
| `soil_water_drain` for half a day, sand with 100 mm above field capacity (mm) | 30 | 36.754446796632415 | 1.0.1 documents an exponential, and computed a straight line. Two half days drain the 60 mm of a day; they drained 51. A whole day is as it was |
| `season_from_day_latitude(172, -45)` | Autumn | Winter | The south has the opposite season on the same days. Its seasons begin on days 80, 172, 265 and 356 like the north's, and began on 83, 174, 263 and 355 |
| `reference_et(15, -273.5, 1, 2)` (mm/day) | 6.12 | 0 | −273 °C is the equation's absolute zero, and the formula has no meaning from there down. 1.0.1 gave 0 here: the slope overflows f32, and `max` made 0 of the NaN |
| `penman_monteith_et(15, 0, 20, 1, 2, 70, -101.3)` (mm/day) | 14.87372525764074 | 0 | Nor has it at a pressure below 0 |
| `shannon_diversity` of a share of 2 | -1.3862943611198906 | 0 | A share above 1 counts as 1, which adds nothing |
| `soil_water_remove_water` of 1 mm from a content of -5 mm: taken | -5 | 0 | No flux and no removal is negative |
| `soil_nitrogen_remove_available` of 0.01 from a pool of -0.1 kg N/m²: taken | -0.1 | 0 | The same |
| `daily_nitrogen_balance` with an organic pool of -0.1 kg N/m²: mineralized | -0.1 | 0 | The same |
| `daily_water_balance` of loam with 100 mm, field capacity -5 and wilting point -10 mm, after 10 mm of rain: drained (mm) | 28.75 | 27.5 | A field capacity or a wilting point below 0 counts as 0 |
| `daily_nitrogen_balance` of section 1 at 0.6, with 0.004 kg N/m² available and endless soil water: available after | NaN | 0.0037165127709483854 | Endless water washes out nothing, as in 1.0.1 |
| `soil_water_drain` for half a day, loam with endless water: content after | NaN | infinity | A part of an endless store leaves it endless, in the daily balances of water, carbon and nitrogen too. 1.0.1 gives NaN, infinity less infinity |
| `soil_water_remove_water` of an endless amount from an endless content: content after | NaN | 0 | All there is was taken. The same for `soil_nitrogen_remove_available`. 1.0.1 gives NaN |
| `competition_growth(10, 0.1, infinity, 5, NaN)` | 1 | NaN | A NaN is passed on, as in 1.0.1 |
| `total_biomass_removed(infinity, 1, 1, 1, grazing, 0.5)` | NaN | infinity | The sum of `biomass_removal`'s parts, as in 1.0.1 |
| `height_at_day(-infinity)`, 0.01 a day, of a plant of 25 m that began at 30 m | NaN | 0 | The curve's limit, as in 1.0.1 |
| `co2_factor(0, 99)`, and nine more functions with a value that is no variant beside an argument that makes the answer 0 | 0 | NaN | What is no variant is answered first. Rust's types rule it out |
| `daylight_hours_at(70000, 45)` (h) | 8.637777465587687, day 365's | NaN | A day past 65,535 either way is no day; it is most likely an f64 passed for one. 1.0.1's days are `u16` |
| `accumulated_gdd`, `accumulated_chill` and `shannon_diversity` with an f64 for the count | reads past the array and crashes | NaN | A count below 0 or past 2^40 is none. 1.0.1 takes a slice |
| subnormal arguments in a program that has the processor take them for 0 | 68 of the 191 functions with a number answered otherwise | the same bits | Guards compare the numbers' bits |

The nine more are `dispersal_distance`, `dispersal_probability`, `daily_input`, `clonal_area_m2`, `parent_cost_kg`,
`enhanced_n_uptake`, `allocate`, `photosynthesis_rate_co2` and `infiltration_rate`.

## 5. Numbers that 2.0.0 computed wrongly

2.0.0 claimed the error limit for all finite arguments. Twelve functions missed it at some, where terms of opposite
sign cancel nearly all of 128 bits. They keep it in 2.0.1; [ADR 002](../adr/002-one-error-limit.md) says how. The two
rows of `windthrow_mortality` are of the model it had until 2.1.0, with its jump; both are 4.758098676964957e-17 now.

| Function and arguments | 2.0.0 | Exact |
|---|---|---|
| `self_thinning_mortality(4, 0.5)` | 1.1754943508222875e-38 | 0 |
| `self_thinning_mortality(4.000000115167117, 0.4999999784061664)` | 5.468458836494548e-24 | 5.468458836494533e-24 |
| `windthrow_mortality(2048.000506722844, 4623.0255532913825, 0.3799997308908648)` | 0 | 0.12500000000000006 |
| `windthrow_mortality(2457.5993899876257, 5060.536657417348, 0.09573284895853329)` | 0.12500000000000006 | 0 |
| `height_at_day(0.8325538895977929)` of K 10 m, r −0.832555332718228 a day, h₀ 20 m, beside the curve's pole | 6.093567863661455e+27 | 6.093567863652138e+27 |
| `ball_berry_conductance(-0.028102519998574053, 7.194245199571015, 7.194245039698901, 1, 1841.7267506265491)` | 4.283267233881213e-34 | 4.283267889509907e-34 |
| `total_biomass_removed(1e30, 1e-30, 0, -8e30, grazing, 1)` | 0 | 1e-31 |
| `herbivore_to_biomass_loss(1, 1e-40, 0, -8, 0.5, grazing)` | 0 | 4.9999999999999994e-42 |
| `daily_som_turnover` of 0.5, 0 and 0 kg C/m², no litter, 120.1175265376738 °C, moisture 0.6000000024253407: active pool after | 1.721973232245883e-24 | 1.72197323224588e-24 |
| `daily_nitrogen_balance` of 9.347209257667748e-22 and 0.5 kg N/m², 20 °C, moisture 0.6, demand 1.6512770948385464e-05, roots 5, drainage 0 of 200 mm: available after | 1.4109707868449727e-37 | 1.4109727923206868e-37 |
| `daily_water_balance` of loam with 1 mm (saturation 10, field capacity 5, wilting point 0 mm), rain 1e-40, transpiration 1 mm: content after | 2.938735877055719e-39 | 1e-40 |
| `soil_water_add_water` of 1 mm to a content of -1 mm that saturates at 1e-40 mm: content after | 1e-40 | 0 |
| `reference_et(1.2850982491363967e-19, -300, 5723099967487217, 2)` | 3.3671783731636756e-47 | 3.367178377126296e-47 by the formula; 0 since section 4 |
| `penman_monteith_et(1.0442221102184449e-19, 0, -300, 4701643626043512, 2, 0, 101.25)` | 2.2819645044689266e-47 | 2.2819645077261437e-47 by the formula; 0 since section 4 |
| `shannon_diversity` of shares of 2, 0.5, 0.5, 0.5, 0.5 | 2.938735877055719e-39 | 0 by the formula; 1.3862943611198906 since section 4 |

Only `self_thinning_mortality` missed at ordinary arguments. `herbivore_to_biomass_loss` shares the code of
`total_biomass_removed`; it is not counted among the twelve.

## 6. Kept, although a published number differs

These numbers are the library's own: 1.0.1 chose them, and names no source or names one that does not have them. A
number changes only where a source states it for this very quantity ([ADR 003](../adr/003-accuracy-wins.md)). Here the
published number is for another quantity, for one species or one condition, or belongs to a set of which the rest has
no source. The better models are on [the roadmap](roadmap.md).

| What | Kept | Published | Source of the published number, and why the library's stays |
|---|---|---|---|
| Self-thinning, Yoda's constant | 4 kg, log₁₀ 3.60 in grams: at most 2.5198 plants of 1 kg a m² | about 10 kg, log₁₀ 4: 4.6416 plants | Gorham (1979) and White (1980), as Weller (1985) quotes them. He gives 3.5 to 4.4 as the usual range, and 3.60 is inside it |
| Deaths by disease, a healthy plant | 1e-4 a day, 3.6% a year | about 3e-5 a day, 1.1% a year | Das, Stephenson & Davis (2016), Ecology 97:2616: trees in old forest that died with insects or disease as a cause. It is for trees alone, healthy ones and others |
| Mineralization of organic nitrogen | 2% a year as the rate at 25 °C and the best moisture | 1 to 3% a year in the field, in all | Oregon State University Extension EM 9281; Cornell gives 1.5 to 3.5%. To give 2% a year at 10 °C the rate at 25 °C would be 0.050 to 0.057 a year |
| Hyphal reach of arbuscular mycorrhiza | 1.5 m | 0.11 m after 47 days | Jakobsen, Abbott & Robson (1992), one fungus on clover. The other two, 3 m and 0.5 m, have no source, and the three are one set |
| Carbon that mycorrhiza costs: ecto-, arbuscular, ericoid | 0.20, 0.15, 0.12 of net primary productivity | ecto-: 0.01 to 0.21 of it; arbuscular: up to 0.20 of the carbon fixed; ecto- and ericoid in the arctic: 0.08 to 0.17 of the carbon fixed | Hobbie (2006); Parniske (2008); Hobbie & Hobbie (2006). They count from two different wholes, and no source has the set |
| Years between fires where plants are adapted to them | 15 | 15 for ponderosa pine savanna; 55 for chaparral (30 to 90) | USDA Forest Service, Fire Effects Information System. One number stands for all of them. The 200 years elsewhere have no source |
| How far a pod throws its seed | 12 / √m metres, m in grams: 10.95 m for 1.2 g, 75.9 m for 0.025 g | 45 m at most for 1.2 g; 4 to 12 m for 0.025 g | Swaine & Beer (1977), *Hura crepitans*; Box et al. (2024), squirting cucumber. Heavier seeds go further, by about 42 m^(1/3), which comes near the greatest distances of these two (44.6 and 12.3 m) and is no published law |
| Falling speed from a seed's mass | 4 m^0.3 m/s, m in grams: 2.0 for a maple key of 0.1 g | about 1.0 | Sipe & Linnerooth (1995): 0.99 m/s for silver maple. It has no source, and suits a seed without wings. The presets have speeds of their own, which `seed_profile_dispersal_distance` uses since 2.2.0 |
| Falling speed of an acorn and of a coconut | 8 and 12 m/s | about 16 to 23, and 35 to 50 | A sphere's drag, by arithmetic; no measured speed was found |
| What allelopathy hits first | germination, twice as sensitive as growth | the seedling's root or length | Haugland & Brandsæter (1996); Dornbos & Spencer (1990). They have the order the other way round, and no factor |
| Half-life of an allelochemical | 30 days at 25 °C | juglone goes far faster in living soil | Von Kiparski et al. (2007); Schmidt (1988). No number of days was found |
| Least light of a pioneer, a mid-successional and a climax species | 0.85, 0.5 and 0.2 of full light | eastern hemlock survives at 0.05; paper birch grows as much at 0.45 as in full light | USDA Forest Service, *Silvics of North America*. They are single species, and survival is not establishment |
| Usual life of the three | 30, 150 and 500 years | paper birch matures at 60 to 70 and few pass 140 to 200; sugar maple 300 to 400, hemlock 800 and more | The same |
| How much faster a pioneer grows, and slower a climax species | 2, 1 and 0.5 times | none found | |
| Upkeep of wood | 0.010 kg C per kg N a day | 0.218 for living tissue (Ryan 1991), of which a twentieth, about what of wood is alive, is 0.0109 | With wood's nitrogen of 0.2 to 0.5% it gives 2e-5 to 5e-5 kg C per kg of wood a day, and the stems of four conifers that Ryan et al. (1995) measured come to about 2e-5 to 6e-5 at 20 °C |
| Decay of litter at 25 °C: leaves, fine roots, wood, fruit | 1.5, 0.8, 0.1 and 3.0 a year | field means of about 0.8 for broad leaves, 0.4 for roots and 0.07 for wood, from 0.006 to 4.99 in all; none for fruit | Zhang et al. (2008), read off its Fig. 4, at whatever climate each site had, which is colder than 25 °C on the whole |
| Decay of the active, slow and passive pools of soil carbon | 0.5, 0.02 and 0.001 a year: 2, 50 and 1,000 years | in the field 1 to 5, 20 to 40 and 200 to 1,500 years; at CENTURY's best 7.3, 0.2 and 0.0066 a year | Parton et al. (1987) and, for CENTURY's greatest rates, its manual (Metherell et al. 1993). Those hold at 35 °C and are reduced by CENTURY's own factors for warmth, moisture and texture. The library has other factors, so it has CENTURY's pools and not its rates |
| Soil carbon presets: how a soil shares its carbon among the active, slow and passive pools | temperate forest 0.5, 3 and 8, grassland 0.3, 2 and 5 kg C/m²: 4%, 26 to 27% and 68 to 70% | about 2 to 4%, 55% and 30 to 40% | The CENTURY 4.0 manual (Metherell et al. 1993), p. 3-43, a way to start a run. The presets have no source |
| Infiltration | Kₛ (1 + deficit / depth): 19.8 mm/h for loam, deficit 50 and front 100 mm | (Kₛ / 2) (1 + ψ / depth): 12.4674 mm/h, with ψ = 88.9 mm | Rawls, Brakensiek & Miller (1983), the model of Green and Ampt. The library's leaves out the suction at the wetting front, and is not that model |
| Nitrogen that roots can take up | 0.001 kg N per kg of roots a day | 0.0028 per kg of roots' carbon for trees and 0.00551 for grasses, 0.00132 and 0.00259 per kg of roots | Smith et al. (2014), Biogeosciences 11:2027–2054, Eq. C14, a model's setting. The library does not tell trees from grasses here |
| Drainage above field capacity: sand, sandy loam, loam, clay loam, clay | 60, 40, 25, 15 and 8% a day | about 62, 47, 35, 29 and 27% | Suleiman's dissertation (Michigan State University), a fit of 2.96 x² − 2.62 x + 0.85 to field capacity x, for CERES, whose form the library's is |
| Roots' depth in the plant types | 3.0, 2.5, 2.0, 1.5, 0.5, 1.0 and 2.0 m | the deepest found: tropical evergreen forest 7.3, temperate deciduous 2.9, temperate conifer 3.9, boreal 2.0, grassland 2.6, shrubs 5.1 m | Canadell et al. (1996). The library's are the depths that hold the working roots; temperate grass has 80 to 90% of its roots in the top 0.3 m (Jackson et al. 1996) |
| Leaf area for a mass in the plant types: deciduous tree, C3 grass, C4 grass, temperate and boreal conifer | 25, 30, 28, 8 and 6 m²/kg | means of 15.40, 20.12, 19.23 and, for both conifers, 5.00 | Kattge et al. (2011), Table 5, one standard deviation being a factor of 1.3 to 1.7. One value of each type's set, of which the rest has no source |
| The other values of the plant types, the biomass and litter pools, the shares of allocation | round values | others, for other types | Smith et al. (2014), Tables B1 and B2, for LPJ-GUESS. The approach is the same, the numbers are not from there |
| The ceiling of the leaf area index: conifers, tropical plants, the rest | 10, 8 and 7 | greatest found, outliers left out: 15.0, 8.0 and, for temperate deciduous forest, 8.8 | Scurlock, Asner & Gower (2001), ORNL/TM-2001/268, Table 6. The library's are round ceilings, not records |
| A season's hours of daylight | 12.5, 15, 11.5 and 9 h | means at 45° N: 14.07, 14.10, 9.85 and 9.86 h | By the library's own formula. The kept ones are about what 45° N has as each season begins: 11.95, 15.43, 11.92 and 8.58 h |
| Growth of an oak, and of a bamboo: `growth_model_oak` and `growth_model_bamboo` | 0.005 and 0.05 a day | about 0.00045 a day over the calendar; about 0.26 for a culm | Worked from the oak curves of Forestry Commission Booklet 16 (1966), Graph 13, and from Yen (2016), Botanical Studies 57:10. The oak's is the rate of a day of full growth, which the day's growing conditions multiply; alone it is half grown in 3 years. The trees of the plant types have similar rates, so the presets alone cannot change. Since 2.2.1 the measured heights are beside them, in section 10 |
| Quantum yields of C3, C4 and CAM | 0.05, 0.06 and 0.04 | 0.052 ± 0.003, 0.057 ± 0.006 and 0.033 ± 0.017 | A survey in the Journal of Experimental Botany, most likely Skillman's (2008), with six measurements of CAM. The kept ones are inside its spread. They are for a photon absorbed, and a leaf absorbs about 0.84 of those that fall on it |
| Light-saturated rates of C3, C4 and CAM | 20, 40 and 10 µmol CO₂/m²/s | means of 13.25 for C3 grasses, 19.78 for C4 grasses and 9.34 for deciduous trees | Kattge et al. (2011), Global Change Biology 17:2905–2935, Table 5. The library's are a productive crop's. The table has no CAM |
| Width of the bell that temperature draws for C3, C4 and CAM: w in e^(−(T − To)² / w) | 200, 150 and 250 °C² | 324, the square of 18 °C | June, Evans & Farquhar (2004), for electron transport, which is one part of photosynthesis |
| Photosynthesis of C3 at 550 ppm of CO₂, against 400: `co2_factor` | 1.1323529411764706, with half of the greatest rate at 300 ppm | about 1.3 | Ainsworth & Rogers (2007), Plant, Cell & Environment 30:258–270: light-saturated photosynthesis of C3 plants rose by 31% in the mean of the experiments in the open air. Twelve of these had 475 to 600 ppm (Ainsworth & Long 2005). The 300 ppm, and the 30 and 200 of C4 and CAM, are one set without a source |

## 7. Documented simplifications: kept

These are models that 1.0.1 documents as simplified. They were ported as they are, and stay so until a release takes a
better one from [the roadmap](roadmap.md), which has both values where there are two. Section 9 has those of 2.2.0.

## 8. The bridges' own choices

New in 2.1.0. Where the source of a model leaves something open or says it otherwise, the function's comment says so, and
here are both values.

| What | The library's | The other | Where the other comes from, and why it is not taken |
|---|---|---|---|
| The temperature of a day in `vanaspati_daily_net_radiation` | one, the state's: 13.2968 MJ/m² for FAO-56's Example 18, at the mean of its two temperatures and of its two humidities | 13.2824, printed as 13.28: the mean of T⁴ at the highest and the lowest temperature, and of the vapour pressure at both | FAO-56, Eq. 39 and 17. A badal state is the air of one moment |
| How cloudy a day can be there: the least part of a clear day's sunshine in the sky's heat | 0.3: −0.3310 MJ/m² for the air of that day without any sun | no lower limit: 2.1067, a sky warmer than the ground below 0.26 | FAO-56, Eq. 39 has none; the 0.3 is Eq. 18 of ASCE-EWRI (2005) |
| The same part when a clear day has no sunshine, as in the polar night | 1, a clear sky | the last day's that had some | ASCE-EWRI (2005), for hours at night. A function has no last day |
| The Stefan-Boltzmann constant there | 4.903 × 10⁻⁹ MJ/(K⁴ m² day): 13.2968 MJ/m² on that day | 4.901 × 10⁻⁹: 13.2983 | ASCE-EWRI (2005). The equation is FAO-56's |
| Degrees C in kelvins there | the state's own kelvins, 273.15 more: 13.2968 | 273.16 more: 13.2963 | FAO-56, Eq. 39. The scale has 273.15 |
| How well a wet soil conducts, in `vanaspati_soil_material`: saturated sand, sandy loam, loam, clay loam, clay | the Community Land Model's: 2.450, 2.440, 2.181, 1.876 and 1.668 W/(m K) | 2.270, 1.931, 1.546, 1.380 and 1.285 | The scheme of Johansen (1975) as Dai et al. (2019), arXiv:1908.04579, print it, with solids of 8.8 W/(m K) for quartz and 2.0 for the rest, and with the sand taken for the quartz. They compare such schemes with measured soils: CLM's is significantly too high at most saturations. It is kept as the one whose every number was read in its own source; the better one is on the roadmap |
| The logarithm in how its conductivity grows with water | log₁₀: 1.7534 W/(m K) for loam at field capacity | "log" as printed, 1.1966 if natural | CLM5.0's Technical Note, Eq. 2.6.83, prints log; its code (SoilTemperatureMod) has log10, which alone is 0 at a tenth of saturation, where Johansen's form for fine soils begins (Dai et al. 2019, Eq. 2) |
| Density of a dry soil in `vanaspati_soil_material`: sand, sandy loam, loam, clay loam, clay | 1,458, 1,485, 1,458, 1,404 and 1,350 kg/m³ | 1,430, 1,460, 1,430, 1,390 and 1,330 | Saxton & Rawls (2006), Table 3, whose grains have 2,650 kg/m³. The heat properties are CLM5.0's (Technical Note, 2.6.3), whose grains have 2,700, a number that its formula for the conductivity of dry soil has in it too |
| How long a rate lasts in `vanaspati_soak_ground` | the step: 261.7 mm soak into a metre of sand at 100 mm in an hour of six steps, 258.0 of sixty | 257.6 for the same rate followed second by second | Arithmetic. The rate falls as the soil fills, and a step has the one of its start. The guide asks for a step of a minute |
| The straight line between two nodes in `vanaspati_soil_grid_celsius` | linear | a curve through more nodes | ushma's own scheme is of second order, as the line is |

## 9. At odds with itself: changed in 2.2.0

Units that did not meet, a jump where nothing jumps, a probability that was none. The column **2.1.0** is from the
bundle it was released with, and 1.0.1 has the same models.

### Five functions answer differently

| Function and arguments | 2.1.0 | Now | Why |
|---|---|---|---|
| `allocate(1000, balanced)`: leaf, stem, root, reproductive (kg) | 0.3, 0.35, 0.3, 0.05: carbon, in a pool of dry mass | 0.6403415154749199, 0.7309941520467836, 0.6573181419807187, 0.11108642523883581 | Ma et al. (2018), Biogeosciences 15:693–702, Table 1, all plants: 46.85% of a leaf's dry mass is carbon, 47.88% of a stem's, 45.64% of a root's and 45.01% of a reproductive organ's |
| `age_mortality_rate(0, 36500)` | 0 | 4.0165339818053417e-14 | The hazard at one moment is no probability of a day. Weibull's own is 1 − e^(−(H(t + 1) − H(t))), H(t) = (t / s)³, with s the same 0.8 of the greatest age |
| `age_mortality_rate(30000, 36500)` | 0.0001084464175087464 | 0.00010844415193731017 | |
| `age_mortality_rate(9, 10)` | 0.474609375 | 0.4109810219195675 | |
| `maintenance_respiration(1, 1, −5)` (kg C a day) | 0.0218 | 0.03853731957466684 | A tenth of the rate at 20 °C below 0 °C and a quarter at 0 °C was a jump. Biome-BGC 4.2 has the one Q10 at every temperature, in `maint_resp.c` too. `partitioned_maintenance_respiration` follows |
| `maintenance_respiration(1, 1, −20)` | 0.0218 | 0.013625 | |
| `windthrow_mortality(15.1, 30, 0)` | 0.1275167037037037 | 0.002876232804232794 | r³ from half the critical speed on, and 0 below, jumped by 0.125 there |
| `windthrow_mortality(24, 30, 0)` | 0.512 | 0.4422857142857143 | |

**Settled by the maintainer: the shape of `windthrow_mortality`.** That the jump goes follows from the model's own words, a threshold and a
certain fall. What replaces it does not: no source gives the probability for a tree in this form. Both of these are 0 at
half the critical speed and 1 at it:

| Wind over critical speed | 2.1.0: r³ | Now: (8 r³ − 1) / 7 | The other: (2 r − 1)³ |
|---|---|---|---|
| 0.5 | 0 | 0 | 0 |
| 0.6 | 0.216 | 0.104 | 0.008 |
| 0.75 | 0.421875 | 0.3392857142857143 | 0.125 |
| 0.8 | 0.512 | 0.4422857142857143 | 0.216 |
| 0.9 | 0.729 | 0.6902857142857143 | 0.512 |
| 1 | 1 | 1 | 1 |

The first is the least change: the same cube, less its value at the half. The second is the form that Klawa & Ulbrich
(2003), Natural Hazards and Earth System Sciences 3:725–732, have for insured losses in storms, the cube of what the
wind has above a threshold; it is for buildings, and starts far more gently. The maintainer had both and kept the first,
on 2026-12-23.

**Not taken: other shares of carbon.** The roadmap named 0.50 for wood and 0.39 for crops (Ryan 1991), which gives 2,000
and 2,564 g of dry mass for 1,000 g of carbon where the library now gives 2,140. `allocate` does not know a tree from a
crop, and Ma et al. have a number for each organ. In the same table woody plants have 47.4 to 48.6% and crops 38.2 to
43.3%.

### Four functions beside the old ones

The old ones are as they were, since each says what it does.

| What | The old one | The new one |
|---|---|---|
| Light that pays for respiration of 1, quantum yield 0.05, 20 at most (µmol/m²/s) | `light_compensation_point`: 20, by the curve's first slope | `light_compensation_point_saturating`: 20.517317755020212, where `photosynthesis_rate` gives 1 |
| How far the wind takes a maple key from 20 m up at 5 m/s | `dispersal_distance`: 49.88155787422199 m, falling at the 2.0 m/s of its mass | `seed_profile_dispersal_distance`: 111.11111111111111 m, at its own 0.9 m/s |
| What the slow and the passive pool give back to the active one | `daily_som_turnover`: in the pools, and not in its record | `daily_som_budget`: `slow_to_active` and `passive_to_active` too |
| A tree at bud break and at leaf-out | `event_to_growth_stage`: germination and seedling, as in a first year | `event_to_growth_stage_perennial`: vegetative growth |

## 10. Height by age: added in 2.2.1

kiran found an oak grown in ten years. It had taken `growth_model_oak`, whose 0.005 is the rate of a day of full growth,
and multiplied it by the season alone, which leaves half of a year, and not by the day's warmth and light too. With all
three, in a made-up year of 2 to 18 °C and 25 to 205 W/m² at 51° N, the tree is half grown in 29 years. So the preset
is as it was. What no preset had was an oak's height at an age, and the logistic curve cannot give it: from 0.1 m to
25 m, at the best rate for it, 0.00043 a day, it is up to 6.3 m off the table below. Chapman's and Richards' curve, A (1 −
e^(−k t))^p, goes through it.

| Age (years) | Yield table (m) | `height_curve_oak` (m) | `growth_model_oak` by the days alone (m) |
|---|---|---|---|
| 10 | none | 3.9857 | 25.0 |
| 20 | 8.4 | 8.3637 | 25.0 |
| 50 | 18.1 | 18.0935 | 25.0 |
| 100 | 25.2 | 25.2366 | 25.0 |
| 150 | 27.4 | 27.4524 | 25.0 |

- **Oak**: Hamilton & Christie (1971), *Forest Management Tables (Metric)*, Forestry Commission Booklet 34, Table 70, p.
  179, top height of Yield Class 6 at 27 ages from 20 to 150 years. Read in the scan that Forest Research keeps, by eye.
  28.4 m, 0.0000665 a day and 1.28 were fitted to it here, and are nowhere more than 0.07 m off. The age counts from
  planting, and the top height is that of the thickest trees of a stand. Below 20 years the booklet has a curve in
  Graph 13, p. 22, which begins at 10, and no numbers.
- **Bamboo**: Yen (2016), Botanical Studies 57:10, Table 2, class V: A 15.66 m, k 0.0987 a day and m 0.8547, for A (1 −
  e^(−k t))^(1 / (1 − m)), fitted by its author to six culms with an error of 0.2050 m. It is one culm's height, not a
  grove's from its seed on.
- **Grass**: `growth_model_grass` is half grown in 39 days of full growth. No source was read, and it stays.
