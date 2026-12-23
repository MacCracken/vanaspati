# The bridges

vanaspati's core needs only the standard library. What it does together with another AGNOS library is a bundle of its
own, which a program lists beside the core's, after that library's. [ADR 004](../adr/004-bridges.md) has the reasons.

- **Take the core and its bridges from one tag.** A bridge uses the core's private functions, which may change in any
  release. One `[deps.vanaspati]` with both in `modules` is one tag.
- **Name hisab first, at the tag below**, where a manifest here has it. ushma's own manifest names an older one, and the
  program's comes before it.
- `cyrius build` puts every bundle in front of the program. It needs no `include`.
- **A program that takes several** lists hisab, then the partners, then vanaspati with each bundle in `modules`.
- **The error limit starts at the partner's numbers.** A soil temperature is as good as ushma's grid and its step, and a
  net radiation as badal's extraterrestrial one.

| Bundle | Stands on | Gives |
|---|---|---|
| `dist/vanaspati-weather.cyr` | badal, hisab | the air in the core's units; a day's net radiation |
| `dist/vanaspati-thermo.cyr` | ushma, hisab | a soil's heat properties by its water; the soil's temperature at a depth |
| `dist/vanaspati-fluids.cyr` | pravash | water that stands on the ground soaks into the soil |

## Weather, on badal

```toml
[build]
dce = true

[deps.hisab]
git = "https://github.com/MacCracken/hisab.git"
tag = "3.6.0"
modules = ["dist/hisab.cyr"]

[deps.badal]
git = "https://github.com/MacCracken/badal.git"
tag = "2.0.0"
modules = ["dist/badal.cyr"]

[deps.vanaspati]
git = "https://github.com/MacCracken/vanaspati.git"
tag = "2.1.0"
modules = ["dist/vanaspati.cyr", "dist/vanaspati-weather.cyr"]
```

badal's record of the air has kelvins, pascals and percent. The core's functions take degrees C, kPa and a fraction, and
a wrong unit gives them a number that looks right. `vanaspati_air_from_state` turns the record into fields that are named
as the core's parameters are. `vanaspati_daily_net_radiation` gives the evapotranspiration functions their first
argument, from a day's sunshine. Take the sunshine from a measurement, or from the hours of sun by FAO-56's Eq. 35 as
here:

```cyrius
fn main() {
    alloc_init();
    var err: BadalError;
    var state: BadalAtmosphericState;                             # 290.05 K, 100123 Pa, 73.5%, at 100 m
    if (badal_atmospheric_state_new(&state, 290.05, 100123.0, 73.5, 100.0, &err) != 0) { return 1; }

    # The latitude is in radians, as badal has it. The sun shone for 57% of the hours of daylight.
    var latitude: f64 = 0.8866;                                                          # 50.8 degrees north
    var above: f64 = badal_extraterrestrial_radiation_daily(latitude, 187);              # MJ/m2/day, 6 July
    var sun: f64 = (0.25 + 0.5 * 0.57) * above;                                          # 22.0 MJ/m2/day
    var net: f64 = vanaspati_daily_net_radiation(&state, sun, above, 0.23);              # 0.23: grass's albedo

    var air: VanaspatiAir = vanaspati_air_from_state(&state);     # 16.9 degrees C, 0.51 kPa of deficit, 0.735, 100.123 kPa
    var et: f64 = vanaspati_penman_monteith_et(net, 0.0, air.temp_celsius, air.vpd_kpa, 2.0, 70.0, air.pressure_kpa);
    if (air.vpd_kpa > 0.5 && air.vpd_kpa < 0.52 && et > 3.7 && et < 3.8) { println("ready"); }     # mm/day
    return 0;
}

var exit_code = main();
sys_exit_group(exit_code);
```

- **Not a share of `badal_clear_sky_insolation_daily`.** The net radiation tells the clouds from the sunshine, against
  FAO-56's clear day, (0.75 + 2 × 10⁻⁵ z) of what arrives above the air. badal's counts the direct beam alone: at 51° N
  and a transmittance of 0.7 it is 0.76 of that in June and 0.27 in December. A clear winter's day then looks overcast,
  and gains heat that it loses.
- The place and the day are those of FAO-56's Example 18, which has 3.88 mm from the day's two temperatures and its
  humidity at both. One state for the day gives a little less.
- The wind that evapotranspiration wants is at 2 m: `badal_log_wind_profile` brings a reading at another height there.
- `badal_frost_risk` has the seasons of the north alone. In the south use `vanaspati_frost_mortality`, which needs no
  day, and `vanaspati_dormancy_onset_triggered` with the hours of `vanaspati_daylight_hours_at`, which knows the south.
- **Two reference evapotranspirations** are in a program that has badal's own bridge to ushma as well.
  `vanaspati_reference_et` is FAO-56's grass at sea level, and counts a wind below 0.5 m/s as 0.5, as FAO-56 advises.
  `badal_penman_monteith_et0` takes the state's pressure, and the wind as it is. With 15 MJ/m2 of net radiation, 20
  degrees C and 50% humidity they give 4.50 and 4.18 mm/day in calm air, and 5.31 and 5.47 at 70 kPa and 2 m/s. For a
  crop coefficient take one of them and stay with it. For a place high up `vanaspati_penman_monteith_et` takes the
  pressure too.

## Thermo, on ushma

```toml
[build]
dce = true

[deps.hisab]
git = "https://github.com/MacCracken/hisab.git"
tag = "3.6.0"
modules = ["dist/hisab.cyr"]

[deps.ushma]
git = "https://github.com/MacCracken/ushma.git"
tag = "2.0.1"
modules = ["dist/ushma.cyr"]

[deps.vanaspati]
git = "https://github.com/MacCracken/vanaspati.git"
tag = "2.1.0"
modules = ["dist/vanaspati.cyr", "dist/vanaspati-thermo.cyr"]
```

Decomposition, respiration, roots and degree days all want the soil's temperature. ushma carries heat through a column of
nodes; vanaspati knows how well the soil conducts at the water it holds. The program makes the grid and steps it, and
tells it when the soil's water has changed:

```cyrius
fn main() {
    alloc_init();
    var soil: VanaspatiSoilWater = vanaspati_soil_water_new(VANASPATI_SOIL_TYPE_LOAM, 1.0);
    var matter: UsMaterial;
    if (vanaspati_soil_material(&soil, &matter) != VANASPATI_ERR_NONE) { return 1; }

    # 41 nodes over 2 m of soil at 10 degrees C, the air at 20 above it and nothing coming through the bottom.
    var top: UsBoundaryCondition;
    var bottom: UsBoundaryCondition;
    us_boundary_convective(&top, 15.0, 293.15, matter.conductivity);                     # 15 W/m2/K
    us_boundary_insulated(&bottom);
    var ground: UsGrid1D;
    var made, why = us_grid1d_new(&ground, 41, 2.0, us_material_diffusivity(&matter), 283.15, &top, &bottom);
    if (made == Err) { return 1; }

    var hour = 0;
    while (hour < 24) {
        if (hour == 12) {                                                                # 20 mm of rain at noon
            var runoff: f64 = vanaspati_soil_water_add_water(&soil, 20.0);
            if (vanaspati_soil_grid_update(&ground, &soil) != VANASPATI_ERR_NONE) { return 1; }
        }
        var stepped, trouble = us_grid1d_step_crank_nicolson(&ground, 3600.0);
        if (stepped == Err) { return 1; }
        hour = hour + 1;
    }

    var shallow: f64 = vanaspati_soil_grid_celsius(&ground, 0.05);                       # by lunch the day is felt here
    var deep: f64 = vanaspati_soil_grid_celsius(&ground, 1.5);                           # and not yet here
    var roots: f64 = vanaspati_soil_temperature_to_root_activity(vanaspati_soil_grid_kelvin(&ground, 0.3));
    if (shallow > 13.0 && shallow < 20.0 && deep > 9.9 && deep < 10.1 && roots > 0.0) { println("ready"); }
    return 0;
}

var exit_code = main();
sys_exit_group(exit_code);
```

- `_celsius` is for `vanaspati_temperature_decomposition_factor`, `vanaspati_daily_som_turnover`,
  `vanaspati_mineralization_rate`, `vanaspati_maintenance_respiration`, `vanaspati_chilling_contribution` and
  `vanaspati_growing_degree_days`; `_kelvin` for `vanaspati_soil_temperature_to_root_activity` and
  `vanaspati_soil_temperature_to_growth_factor`.
- A depth past the grid's end is NaN, and no silent guess.
- **The soil never freezes here.** ushma's grid has one diffusivity and no heat of fusion, so frost goes about twice as
  deep as in moist ground. The sand and clay have no organic matter in them either, which would conduct less.
- The conductivity is the Community Land Model's. Measured soils conduct less, above all wet ones (Dai et al. 2019), so
  warmth goes down somewhat too fast. [The register](../development/conflicts.md#8-the-bridges-own-choices) has numbers.

## Fluids, on pravash

```toml
[build]
dce = true

[deps.pravash]
git = "https://github.com/MacCracken/pravash.git"
tag = "2.0.1"
modules = ["dist/pravash.cyr"]

[deps.vanaspati]
git = "https://github.com/MacCracken/vanaspati.git"
tag = "2.1.0"
modules = ["dist/vanaspati.cyr", "dist/vanaspati-fluids.cyr"]
```

Rain that stands on pravash's ground soaks into a soil of vanaspati's in each cell, as fast as the soil takes it, and as
long as there is water and room. What does not soak in stays for pravash to move:

```cyrius
fn main() {
    alloc_init();
    var water: PvShallowWater;
    var made, why = PvShallowWater_new(3, 3, 1.0, 0.05, &water);   # 5 cm of water on 3 by 3 cells of 1 m
    if (made == Err) { return 1; }
    water.damping = 1.0;                                           # pravash's default drains speed
    water.use_riemann = 1;                                         # and this scheme keeps the water's volume

    var sand: VanaspatiSoilWater = vanaspati_soil_water_new(VANASPATI_SOIL_TYPE_SAND, 1.0);
    var soils = alloc(9 * sizeof(VanaspatiSoilWater));             # one for each cell, row by row
    var i = 0;
    while (i < 9) {
        memcpy(soils + i * sizeof(VanaspatiSoilWater), &sand, sizeof(VanaspatiSoilWater));
        i = i + 1;
    }

    if (vanaspati_soak_ground(&water, soils, 9, 600.0) != VANASPATI_ERR_NONE) { return 1; }        # ten minutes
    var left: f64 = water.depth_at(1, 1);                          # m: the sand took 47.6 of the 50 mm
    PvShallowWater_drop(&water);
    if (left > 0.0023 && left < 0.0025) { println("ready"); }
    return 0;
}

var exit_code = main();
sys_exit_group(exit_code);
```

- A step of it: the rain onto `height`, then `vanaspati_soak_ground`, then `water.step(dt)`. badal's bridge to pravash
  has `badal_add_rainfall` for the first.
- **Count the rain once.** On such a ground `vanaspati_daily_water_balance` gets 0 mm of rain for the same day.
- The ring of cells around the field is pravash's wall. Nothing soaks in there.
- It takes some microseconds a cell. Call it once a minute of the simulated time, and not in every step of the water.

## A day, in order

1. The air: `badal_atmospheric_state_new`, `vanaspati_air_from_state`, `vanaspati_daily_net_radiation`.
2. What the plants use: conductance, photosynthesis, evapotranspiration.
3. Rain, and what stands on the ground: `vanaspati_soak_ground`, or `vanaspati_daily_water_balance` with the day's rain.
4. The soil's warmth: `vanaspati_soil_grid_update` after the water has changed, then ushma's steps.
5. What lives in the soil: decomposition, mineralization, roots, at the temperature of their depth.

[docs/examples/year.cyr](../examples/year.cyr) goes through a year of such days with badal and ushma, and
[docs/examples/slope.cyr](../examples/slope.cyr) lets a shower run down a slope on pravash.

## Where no bridge is needed

These take and give plain numbers, in the units that the comment of each function names.

**garjan, for the sound of leaves.** Wind makes leaves sound, not growth. The share of its leaves that a plant has now is
`vanaspati_effective_lai` with both leaf areas 1, and the wind comes from `bridge_wind_speed_normalized`:

```text
var leaves: f64 = vanaspati_effective_lai(1.0, 1.0, seasonal, drought_retention, frost_loss);    # 0 to 1
var wind: f64 = bridge_wind_speed_normalized(speed);         # 0 to 1, from the wind at the leaves in m/s
foliage_set_wind_speed(f, wind * leaves);
foliage_set_contact_intensity(f, wind * leaves);
```

garjan's functions do not say that they return an f64, so `wind` needs its type. Without it the product is one of whole
numbers, and the leaves are silent or at full wind by chance.

**jantu, for animals that eat and hide**, with its bundle of f64s, `dist/jantu-f64.cyr`:

```text
cover     = vanaspati_canopy_to_habitat_score(lai)
risk      = jnt64_perceived_risk(predators, cover, distance_to_refuge)
left      = jnt64_giving_up_density(risk, metabolic_cost, what can be reached of the ungrazed stand, kg/m2)
bite      = vanaspati_biomass_pool_remove_forage(&pool, type, wanted_kg, left * the patch's area in m2)
```

`cover` goes straight into `jnt64_perceived_risk`, which takes 0.8 of it; `jnt64_canopy_to_concealment` takes the same
0.8, for other uses. [docs/examples/herd.cyr](../examples/herd.cyr) grazes a hectare through a season.
