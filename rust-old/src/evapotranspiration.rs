//! Evapotranspiration — Penman-Monteith energy-balance model.
//!
//! Computes actual evapotranspiration from net radiation, air temperature,
//! humidity, wind speed, and canopy conductance. This bridges the stomata
//! module (conductance) to the water module (soil water removal).

/// Slope of saturation vapor pressure curve (kPa/°C).
///
/// `Δ = 4098 × e_s / (T + 237.3)²`
///
/// where e_s = saturation vapor pressure (Magnus formula).
///
/// - `temp_celsius` — air temperature (°C)
#[must_use]
#[inline]
pub fn svp_slope(temp_celsius: f32) -> f32 {
    let es = 0.6108 * (17.27 * temp_celsius / (temp_celsius + 237.3)).exp();
    let denom = (temp_celsius + 237.3) * (temp_celsius + 237.3);
    let slope = 4098.0 * es / denom;
    tracing::trace!(temp_celsius, es, slope, "svp_slope");
    slope
}

/// Psychrometric constant (kPa/°C).
///
/// `γ = c_p × P / (ε × λ)`
///
/// At standard pressure (101.3 kPa): γ ≈ 0.0665 kPa/°C.
///
/// - `pressure_kpa` — atmospheric pressure (kPa)
#[must_use]
#[inline]
pub fn psychrometric_constant(pressure_kpa: f32) -> f32 {
    // c_p = 1.013e-3 MJ/kg/°C, ε = 0.622, λ = 2.45 MJ/kg
    let gamma = 0.000665 * pressure_kpa;
    tracing::trace!(pressure_kpa, gamma, "psychrometric_constant");
    gamma
}

/// Specific heat of moist air at constant pressure (MJ/kg/°C, FAO-56).
const CP_AIR_MJ_KG_C: f32 = 1.013e-3;

/// Specific gas constant of dry air (kJ/kg/K, FAO-56 Eq. 3 note).
const R_DRY_AIR_KJ_KG_K: f32 = 0.287;

/// Latent heat of vaporization (MJ/kg, FAO-56 value at ~20 °C).
const LATENT_HEAT_MJ_KG: f32 = 2.45;

/// Seconds per day (s/day).
const SECONDS_PER_DAY: f32 = 86_400.0;

/// Grass-reference aerodynamic resistance numerator (s/m × m/s).
///
/// FAO-56 Eq. 4 for a 0.12 m crop with wind and humidity measured at 2 m:
/// `r_a = 208 / u₂`.
const GRASS_RA_COEFF: f32 = 208.0;

/// Mean air density at constant pressure (kg/m³).
///
/// FAO-56 (Eq. 3 note): `ρ_a = P / (T_kv × R)` with the virtual temperature
/// approximated as `T_kv = 1.01 × (T + 273)`.
///
/// - `temp_celsius` — air temperature (°C)
/// - `pressure_kpa` — atmospheric pressure (kPa)
#[inline]
fn air_density(temp_celsius: f32, pressure_kpa: f32) -> f32 {
    // kPa / (K × kJ/kg/K) = kJ/m³ / (kJ/kg) = kg/m³
    pressure_kpa / (1.01 * (temp_celsius + 273.0) * R_DRY_AIR_KJ_KG_K)
}

/// Penman-Monteith evapotranspiration (mm/day).
///
/// FAO-56 Eq. 3, with the aerodynamic resistance of the grass reference
/// surface (`r_a = 208 / u₂`, FAO-56 Eq. 4):
///
/// ```text
///          Δ(Rn − G) + ρ_a c_p VPD / r_a
/// λET = ─────────────────────────────────
///            Δ + γ(1 + r_s / r_a)
/// ```
///
/// with `ρ_a = P / (1.01 (T + 273) R)` and the energy terms in MJ/m²/day
/// (the aerodynamic term is multiplied by 86 400 s/day). With
/// `r_s = 70 s/m` this reduces to the FAO-56 Eq. 6 reference ET₀ within
/// about 1% (Eq. 6 rounds the combined constant 891 to 900).
///
/// Zero VPD still gives positive ET from the radiation term (saturated air
/// over a sunlit surface). Negative available energy (`Rn < G`) is treated
/// as zero, and the result is never negative (dew is not modelled).
/// Wind below 0.5 m/s is raised to 0.5 m/s, as FAO-56 recommends.
///
/// The grass-reference `r_a` makes this a short-canopy formulation; tall,
/// rough canopies (forests) are more tightly coupled to the air than `r_a`
/// assumes.
///
/// - `net_radiation_mj_m2_day` — net radiation (MJ/m²/day)
/// - `ground_heat_flux_mj_m2_day` — soil heat flux (MJ/m²/day, ≈ 0 for daily steps)
/// - `temp_celsius` — mean daily air temperature (°C)
/// - `vpd_kpa` — vapor pressure deficit (kPa)
/// - `wind_speed_m_s` — wind speed at 2 m height (m/s)
/// - `surface_resistance_s_m` — canopy surface resistance (s/m, from stomatal conductance)
/// - `pressure_kpa` — atmospheric pressure (kPa, ~101.3 at sea level)
#[must_use]
pub fn penman_monteith_et(
    net_radiation_mj_m2_day: f32,
    ground_heat_flux_mj_m2_day: f32,
    temp_celsius: f32,
    vpd_kpa: f32,
    wind_speed_m_s: f32,
    surface_resistance_s_m: f32,
    pressure_kpa: f32,
) -> f32 {
    let delta = svp_slope(temp_celsius);
    let gamma = psychrometric_constant(pressure_kpa);

    // Aerodynamic resistance (s/m), grass reference (FAO-56 Eq. 4).
    // FAO-56 floors u₂ at 0.5 m/s; f32::max also maps NaN wind to 0.5.
    let wind = wind_speed_m_s.max(0.5);
    let r_a = GRASS_RA_COEFF / wind;

    // Available energy (MJ/m²/day)
    let rn_g = (net_radiation_mj_m2_day - ground_heat_flux_mj_m2_day).max(0.0);

    // Aerodynamic (drying power) term: ρ_a c_p VPD / r_a, converted from
    // MJ kPa/(m² s °C) to MJ kPa/(m² day °C).
    let rho_a = air_density(temp_celsius, pressure_kpa);
    let aero_term = SECONDS_PER_DAY * rho_a * CP_AIR_MJ_KG_C * vpd_kpa.max(0.0) / r_a;

    let numerator = delta * rn_g + aero_term;
    let denominator = delta + gamma * (1.0 + surface_resistance_s_m.max(0.0) / r_a);

    if denominator.is_nan() || denominator <= 0.0 {
        return 0.0;
    }

    // λET (MJ/m²/day) → ET (mm/day = kg/m²/day)
    let et = (numerator / denominator) / LATENT_HEAT_MJ_KG;
    let result = et.max(0.0);

    tracing::trace!(
        net_radiation_mj_m2_day,
        ground_heat_flux_mj_m2_day,
        temp_celsius,
        vpd_kpa,
        wind_speed_m_s,
        surface_resistance_s_m,
        delta,
        gamma,
        rho_a,
        et = result,
        "penman_monteith_et"
    );
    result
}

/// Surface resistance from stomatal conductance (s/m).
///
/// Converts stomatal conductance (mol/m²/s) to surface resistance (s/m)
/// for use in Penman-Monteith.
///
/// `r_s = 1 / (g_s × LAI × 0.0224)`
///
/// 0.0224 m³/mol is the molar volume of air at 0 °C and 101.3 kPa
/// (`R T / P`); at 20 °C it is 0.0241 m³/mol, so this conversion gives a
/// resistance about 7% high in warm conditions. Leaf conductance is scaled
/// to the canopy by multiplying by LAI ("big leaf").
///
/// - `stomatal_conductance_mol_m2_s` — stomatal conductance (mol H₂O/m²/s)
/// - `lai` — leaf area index (m²/m²)
#[must_use]
#[inline]
pub fn surface_resistance(stomatal_conductance_mol_m2_s: f32, lai: f32) -> f32 {
    if stomatal_conductance_mol_m2_s <= 0.0 || lai <= 0.0 {
        return f32::MAX; // infinite resistance = no conductance
    }
    let canopy_conductance = stomatal_conductance_mol_m2_s * lai * 0.0224;
    let r_s = 1.0 / canopy_conductance;
    tracing::trace!(
        stomatal_conductance_mol_m2_s,
        lai,
        canopy_conductance,
        r_s,
        "surface_resistance"
    );
    r_s
}

/// Reference evapotranspiration (ET₀) using FAO-56 short crop method (mm/day).
///
/// Penman-Monteith for the hypothetical grass reference surface
/// (height 0.12 m, r_s = 70 s/m, albedo 0.23 — the albedo enters through
/// `net_radiation_mj_m2_day`) at sea-level pressure (101.3 kPa).
///
/// Useful as a baseline — actual ET = ET₀ × crop coefficient.
///
/// - `net_radiation_mj_m2_day` — net radiation (MJ/m²/day)
/// - `temp_celsius` — mean daily temperature (°C)
/// - `vpd_kpa` — vapor pressure deficit (kPa)
/// - `wind_speed_m_s` — wind speed at 2m (m/s)
#[must_use]
#[inline]
pub fn reference_et(
    net_radiation_mj_m2_day: f32,
    temp_celsius: f32,
    vpd_kpa: f32,
    wind_speed_m_s: f32,
) -> f32 {
    penman_monteith_et(
        net_radiation_mj_m2_day,
        0.0, // G ≈ 0 for daily timestep (FAO-56)
        temp_celsius,
        vpd_kpa,
        wind_speed_m_s,
        70.0,  // grass reference: 70 s/m
        101.3, // standard pressure
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    // --- svp_slope ---

    #[test]
    fn svp_slope_at_20c() {
        let s = svp_slope(20.0);
        // Expected: ~0.145 kPa/°C
        assert!((s - 0.145).abs() < 0.01, "got {s}");
    }

    #[test]
    fn svp_slope_increases_with_temp() {
        let cool = svp_slope(10.0);
        let warm = svp_slope(30.0);
        assert!(warm > cool);
    }

    // --- psychrometric constant ---

    #[test]
    fn psychrometric_at_sea_level() {
        let gamma = psychrometric_constant(101.3);
        assert!((gamma - 0.0674).abs() < 0.002, "got {gamma}");
    }

    // --- penman-monteith ---

    #[test]
    fn pm_typical_summer_day() {
        // Typical temperate summer: Rn=15 MJ/m²/day, T=25°C, VPD=1.5 kPa, u=2 m/s
        let et = penman_monteith_et(15.0, 1.5, 25.0, 1.5, 2.0, 70.0, 101.3);
        // ET₀ should be ~4-6 mm/day in summer
        assert!((2.0..=8.0).contains(&et), "typical summer ET, got {et}");
    }

    #[test]
    fn pm_zero_vpd_keeps_radiation_term() {
        // Saturated air over a sunlit surface still evaporates:
        // ET = Δ(Rn − G) / (λ (Δ + γ(1 + r_s/r_a)))
        let et = penman_monteith_et(15.0, 0.0, 25.0, 0.0, 2.0, 70.0, 101.3);
        let delta = svp_slope(25.0);
        let gamma = psychrometric_constant(101.3);
        let expected = delta * 15.0 / (delta + gamma * (1.0 + 70.0 / 104.0)) / 2.45;
        assert!(
            (et - expected).abs() < 1e-4,
            "got {et}, expected {expected}"
        );
        assert!(et > 3.0, "radiation alone drives ~3.8 mm/day, got {et}");
    }

    #[test]
    fn pm_zero_radiation_keeps_aerodynamic_term() {
        // Advection only: hot, dry, windy air with no net radiation.
        let et = penman_monteith_et(0.0, 0.0, 30.0, 3.0, 5.0, 70.0, 101.3);
        assert!(et > 5.0, "dry wind alone drives ~7 mm/day, got {et}");
    }

    /// FAO-56 Eq. 6 (the grass reference closed form), for cross-checking.
    fn fao56_eq6(rn: f32, temp: f32, vpd: f32, u2: f32, pressure: f32) -> f32 {
        let delta = svp_slope(temp);
        let gamma = psychrometric_constant(pressure);
        (0.408 * delta * rn + gamma * 900.0 / (temp + 273.0) * u2 * vpd)
            / (delta + gamma * (1.0 + 0.34 * u2))
    }

    #[test]
    fn pm_matches_fao56_eq6() {
        // Full Eq. 3 with ρ_a from the gas law and r_s = 70 s/m must agree with
        // FAO-56's rounded Eq. 6 (constant 900 vs 891) to about 1%.
        for &(rn, t, vpd, u2, p) in &[
            (15.0, 25.0, 1.5, 2.0, 101.3),
            (3.0, 5.0, 0.3, 1.0, 101.3),
            (0.0, 30.0, 3.0, 5.0, 101.3),
            (20.0, 35.0, 4.0, 4.0, 90.0),
            (13.28, 16.9, 0.589, 2.078, 100.1),
        ] {
            let pm = penman_monteith_et(rn, 0.0, t, vpd, u2, 70.0, p);
            let eq6 = fao56_eq6(rn, t, vpd, u2, p);
            assert!(
                (pm / eq6 - 1.0).abs() < 0.01,
                "Rn={rn} T={t} VPD={vpd} u2={u2} P={p}: PM {pm} vs Eq. 6 {eq6}"
            );
        }
    }

    #[test]
    fn pm_fao56_example_18() {
        // FAO-56 Example 18 (Brussels, 6 July): T = 16.9 °C, P = 100.1 kPa,
        // Rn = 13.28 MJ/m²/day, G = 0, u₂ = 2.078 m/s, es − ea = 0.589 kPa
        // → ET₀ = 3.9 mm/day. (1.0.0 returned 2.87 mm/day.)
        let et0 = penman_monteith_et(13.28, 0.0, 16.9, 0.589, 2.078, 70.0, 100.1);
        assert!((et0 - 3.88).abs() < 0.03, "got {et0}");
    }

    #[test]
    fn pm_never_negative_or_nan() {
        assert_eq!(
            penman_monteith_et(-5.0, 0.0, 10.0, -1.0, 2.0, 70.0, 101.3),
            0.0
        );
        let et = penman_monteith_et(10.0, 0.0, 20.0, 1.0, f32::NAN, 70.0, 101.3);
        assert!(
            et.is_finite() && et > 0.0,
            "NaN wind floors to 0.5 m/s, got {et}"
        );
    }

    #[test]
    fn pm_higher_vpd_more_et() {
        let low = penman_monteith_et(15.0, 0.0, 25.0, 0.5, 2.0, 70.0, 101.3);
        let high = penman_monteith_et(15.0, 0.0, 25.0, 3.0, 2.0, 70.0, 101.3);
        assert!(high > low);
    }

    #[test]
    fn pm_higher_resistance_less_et() {
        let open = penman_monteith_et(15.0, 0.0, 25.0, 1.5, 2.0, 50.0, 101.3);
        let closed = penman_monteith_et(15.0, 0.0, 25.0, 1.5, 2.0, 500.0, 101.3);
        assert!(open > closed, "closed stomata should reduce ET");
    }

    #[test]
    fn pm_more_radiation_more_et() {
        let cloudy = penman_monteith_et(5.0, 0.0, 25.0, 1.5, 2.0, 70.0, 101.3);
        let sunny = penman_monteith_et(20.0, 0.0, 25.0, 1.5, 2.0, 70.0, 101.3);
        assert!(sunny > cloudy);
    }

    // --- surface resistance ---

    #[test]
    fn surface_resistance_basic() {
        // gs = 0.25 mol/m²/s, LAI = 4
        let rs = surface_resistance(0.25, 4.0);
        // canopy_g = 0.25 × 4 × 0.0224 = 0.0224, rs = 1/0.0224 ≈ 44.6
        assert!((rs - 44.6).abs() < 1.0, "got {rs}");
    }

    #[test]
    fn surface_resistance_zero_conductance() {
        let rs = surface_resistance(0.0, 4.0);
        assert_eq!(rs, f32::MAX);
    }

    #[test]
    fn surface_resistance_zero_lai() {
        let rs = surface_resistance(0.25, 0.0);
        assert_eq!(rs, f32::MAX);
    }

    #[test]
    fn surface_resistance_decreases_with_lai() {
        let sparse = surface_resistance(0.25, 1.0);
        let dense = surface_resistance(0.25, 6.0);
        assert!(dense < sparse, "more leaves = less resistance");
    }

    // --- reference ET ---

    #[test]
    fn reference_et_summer() {
        let et0 = reference_et(15.0, 25.0, 1.5, 2.0);
        // FAO-56 Eq. 6 gives 5.85 mm/day for these inputs
        assert!((et0 - 5.85).abs() < 0.05, "got {et0}");
    }

    #[test]
    fn reference_et_winter_low() {
        let et0 = reference_et(3.0, 5.0, 0.3, 1.0);
        assert!(et0 < 2.0, "winter ET should be low, got {et0}");
    }
}
