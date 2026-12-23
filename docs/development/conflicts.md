# Conflicts between vanaspati 1.0.1 and the accurate values

Each line has the inputs, what the Rust crate 1.0.1 returns (its f32, in the shortest form that reads back) and what the
port returns. 1.0.1's values were taken from the compiled crate for this list alone; no test or gate uses them.
The decisions are explained in [ADR 003](../adr/003-accuracy-wins.md).

## 1. A cited source says otherwise: changed

### Soil texture: Saxton & Rawls (2006), Table 3

Read in the paper. By volume, as saturation / field capacity / wilting point:

| `SoilWater::new` | 1.0.1 | Now |
|---|---|---|
| sand | .43 / .10 / .05 | **.46** / .10 / .05 |
| sandy loam | .45 / .20 / .08 | .45 / **.18** / .08 |
| loam | .46 / .27 / .12 | .46 / **.28** / **.14** |
| clay loam | .48 / .32 / .18 | .48 / **.36** / **.22** |
| clay | .50 / .38 / .25 | .50 / **.42** / **.30** |

Nitrogen's moisture curve reads loam's pores from this table, so it moves too:
`daily_nitrogen_balance` of 0.005 and 0.5 kg N/m² at 20 °C, demand 0.0005, roots 0.5, drainage 10 of 200 mm:

| Mineralized (kg N/m²/day) | 1.0.1 | Now |
|---|---|---|
| relative water content 0.6 | 1.4977428e-05 | 1.6512770948385464e-05 |
| relative water content 0.2 | 7.583804e-06 | 9.726299558681984e-06 |

### Saturated conductivity: Rawls et al. (1982)

**The paper itself was not read.** The values are those that Ahuja et al. (2007), Table 1, quote from it, in cm/h times 240.
The manual of the HELP model gives clay 0.09 cm/h (21.6 mm/day) instead of 0.06.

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

## 2. Exact mathematics says otherwise: changed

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

**Everywhere else** the two agree to f32's rounding, some 6e-8 of the value: `reference_et` aside,
`photosynthesis_rate(20, 0.05, 800)` was 17.293295 and is 17.293294335267746.

An argument that was an f32 is itself another number. 1.0.1 put `growth_stage(0.95f32, 1)` in senescence, though that
f32 is 0.949999988; the port calls 0.949999988 fruiting and 0.95 senescence.

**Mistakes in 1.0.1's documentation**: leaf litter's rate of 1.5 a year is a half-life of 5.5 months, not "about 8". The
psychrometric constant at 101.3 kPa is 0.0674 kPa/°C, not 0.0665, which is its value at 100 kPa.

## 3. Open: kept as 1.0.1 has it, for the maintainer to decide

| What | Kept | The other value | Source |
|---|---|---|---|
| Where drought starts to slow photosynthesis, `water_stress_factor(0.3)` | threshold 0.4: 0.75 | threshold 0.3 or lower: 1.0 | Sinclair & Ludlow (1986), which 1.0.1 cites; its abstract gives 0.3 to 0.2, for the transpiration of grain legumes |
| The length in `boundary_layer_conductance`, a leaf 5 cm wide in 2 m/s | the length is taken as passed. Passing the width: 0.9297096320895035 | the characteristic dimension, 0.72 × width = 0.036 m: 1.095673308974897 | Campbell & Norman (1998), through two later papers; the book was not read. The parameter is now called `leaf_dimension_m` |
| Clay's `saturated_conductivity` | 14.4 mm/day | 21.6 mm/day | Ahuja et al. (2007) against the HELP manual, both quoting Rawls |
| The sun's greatest declination, `daylight_hours_at(172, 60)` | 23.44°: 18.489739807129105 h | 23.45°: 18.49389597621384 h | 23.4393° is the Earth's tilt at J2000; Cooper (1969), whose formula this is, has 23.45 |
| Growth respiration's share | 0.25 | 0.20 to 0.26 | Amthor & Baldocchi (2001); 0.25 is inside the range |

`water_stress_growth_factor`'s threshold of 0.6 is a value 1.0.1 chose. Hsiao (1973), whom it cited, does not give it;
the comment says so now.

## 4. Documented simplifications: kept, better ones listed

These are models that 1.0.1 documents as simplified. They are ported as they are, and the better ones are on
[the roadmap](roadmap.md), with both values where there are two.
