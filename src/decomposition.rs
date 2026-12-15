use serde::{Deserialize, Serialize};

/// Litter type — determines base decomposition rate.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[non_exhaustive]
pub enum LitterType {
    /// Leaf litter (fast decay, 1–3 year turnover).
    Leaf,
    /// Fine root litter (moderate decay).
    FineRoot,
    /// Coarse woody debris (slow decay, 5–20 year turnover).
    Wood,
    /// Reproductive material — fruit, seeds (fastest decay).
    Reproductive,
}

/// Base annual decomposition rate constant at 25°C and optimal moisture (per year).
///
/// Based on global litter decomposition meta-analyses (Zhang et al. 2008, Cornwell et al. 2008).
///
/// - Leaf: k = 1.5/yr (typical broadleaf, ~8 month half-life)
/// - FineRoot: k = 0.8/yr (~10 month half-life)
/// - Wood: k = 0.1/yr (~7 year half-life)
/// - Reproductive: k = 3.0/yr (~3 month half-life)
#[must_use]
pub fn base_decomposition_rate(litter_type: LitterType) -> f32 {
    let rate = match litter_type {
        LitterType::Leaf => 1.5,         // per year
        LitterType::FineRoot => 0.8,     // per year
        LitterType::Wood => 0.1,         // per year
        LitterType::Reproductive => 3.0, // per year
    };
    tracing::trace!(?litter_type, rate, "base_decomposition_rate");
    rate
}

/// Temperature effect on decomposition (Q10 model).
///
/// `factor = Q10^((T - T_ref) / 10)`
///
/// Q10 = 2.0 (decomposition rate doubles per 10°C rise).
/// Reference temperature T_ref = 25°C.
/// Below 0°C, returns 0.0 (frozen soil halts decomposition).
///
/// - `temp_celsius` — soil/litter temperature (°C)
#[must_use]
#[inline]
pub fn temperature_decomposition_factor(temp_celsius: f32) -> f32 {
    let factor = q10_soil_factor(temp_celsius);
    tracing::trace!(temp_celsius, factor, "temperature_decomposition_factor");
    factor
}

/// Untraced core of [`temperature_decomposition_factor`], for crate callers
/// that trace the combined result themselves.
#[must_use]
#[inline]
pub(crate) fn q10_soil_factor(temp_celsius: f32) -> f32 {
    if temp_celsius < 0.0 {
        return 0.0;
    }
    let q10 = 2.0_f32;
    let t_ref = 25.0_f32;
    q10.powf((temp_celsius - t_ref) / 10.0)
}

/// Moisture effect on decomposition (0.0–1.0).
///
/// Bell curve with optimum at 60% moisture (field capacity).
/// Too dry (< 20%) or waterlogged (> 90%) both inhibit decomposition.
///
/// `factor = e^(-((moisture - 0.6)² / 0.08))`
///
/// σ² = 0.08 gives ≈ 0.14 at 0.2 and at 1.0 (saturated), and ≈ 0.01 at 0.0 (dry).
///
/// - `moisture_fraction` — soil moisture (0.0–1.0, where 0.6 ≈ field capacity)
#[must_use]
#[inline]
pub fn moisture_decomposition_factor(moisture_fraction: f32) -> f32 {
    let factor = soil_moisture_bell(moisture_fraction);
    tracing::trace!(moisture_fraction, factor, "moisture_decomposition_factor");
    factor
}

/// Untraced core of [`moisture_decomposition_factor`], for crate callers
/// that trace the combined result themselves.
#[must_use]
#[inline]
pub(crate) fn soil_moisture_bell(moisture_fraction: f32) -> f32 {
    let m = moisture_fraction.clamp(0.0, 1.0);
    let diff = m - 0.6;
    (-diff * diff / 0.08).exp()
}

/// Effective daily decomposition rate constant (per day).
///
/// Combines base rate with temperature and moisture modifiers:
/// `k_daily = (k_annual / 365) × temp_factor × moisture_factor`
///
/// - `litter_type` — type of organic matter
/// - `temp_celsius` — soil/litter temperature (°C)
/// - `moisture_fraction` — soil moisture (0.0–1.0)
#[must_use]
pub fn daily_decomposition_rate(
    litter_type: LitterType,
    temp_celsius: f32,
    moisture_fraction: f32,
) -> f32 {
    let k_annual = base_decomposition_rate(litter_type);
    let temp_f = q10_soil_factor(temp_celsius);
    let moist_f = soil_moisture_bell(moisture_fraction);
    let k_daily = (k_annual / 365.0) * temp_f * moist_f;
    tracing::trace!(
        ?litter_type,
        k_annual,
        temp_f,
        moist_f,
        k_daily,
        "daily_decomposition_rate"
    );
    k_daily
}

/// Remaining mass after decomposition (exponential decay, kg).
///
/// `mass(t) = mass_0 × e^(-k × t)`
///
/// - `initial_mass_kg` — starting litter mass (kilograms)
/// - `rate_per_day` — daily decomposition rate constant (per day)
/// - `days` — elapsed time (days)
#[must_use]
#[inline]
pub fn remaining_mass(initial_mass_kg: f32, rate_per_day: f32, days: f32) -> f32 {
    if initial_mass_kg <= 0.0 || days <= 0.0 {
        return initial_mass_kg.max(0.0);
    }
    let mass = initial_mass_kg * (-rate_per_day * days).exp();
    tracing::trace!(initial_mass_kg, rate_per_day, days, mass, "remaining_mass");
    mass
}

/// Mass lost to decomposition over a period (kg).
///
/// `lost = mass_0 - mass_0 × e^(-k × t)`
///
/// - `initial_mass_kg` — starting litter mass (kilograms)
/// - `rate_per_day` — daily decomposition rate constant (per day)
/// - `days` — elapsed time (days)
#[must_use]
#[inline]
pub fn mass_decomposed(initial_mass_kg: f32, rate_per_day: f32, days: f32) -> f32 {
    if initial_mass_kg <= 0.0 || days <= 0.0 {
        return 0.0;
    }
    initial_mass_kg - remaining_mass(initial_mass_kg, rate_per_day, days)
}

/// Nitrogen released from decomposed litter (kg N).
///
/// `N_released = decomposed_mass / C:N_ratio × carbon_fraction`
///
/// Assumes ~45% of litter mass is carbon (standard for plant tissue).
/// C:N ratio determines how much nitrogen is locked in the organic matter.
///
/// Typical C:N ratios:
/// - Leaf litter: 30–60 (broadleaf ~40, conifer ~60)
/// - Fine roots: 40–60
/// - Wood: 200–500
/// - Reproductive: 15–30
///
/// - `decomposed_mass_kg` — mass lost to decomposition (kilograms)
/// - `carbon_nitrogen_ratio` — C:N ratio of the litter (dimensionless)
#[must_use]
pub fn nitrogen_release(decomposed_mass_kg: f32, carbon_nitrogen_ratio: f32) -> f32 {
    if decomposed_mass_kg <= 0.0 || carbon_nitrogen_ratio <= 0.0 {
        return 0.0;
    }
    let carbon_fraction = 0.45; // 45% of dry mass is carbon
    let n_released = decomposed_mass_kg * carbon_fraction / carbon_nitrogen_ratio;
    tracing::trace!(
        decomposed_mass_kg,
        carbon_nitrogen_ratio,
        n_released,
        "nitrogen_release"
    );
    n_released
}

/// Half-life of litter under given conditions (days).
///
/// `t_half = ln(2) / k_daily`
///
/// - `rate_per_day` — daily decomposition rate constant (per day)
#[must_use]
#[inline]
pub fn half_life_days(rate_per_day: f32) -> f32 {
    if rate_per_day <= 0.0 {
        return f32::INFINITY;
    }
    let t = 2.0_f32.ln() / rate_per_day;
    tracing::trace!(rate_per_day, t, "half_life_days");
    t
}

// ── Soil organic carbon pools (CENTURY-style) ───────────────────────

/// Soil organic matter pool type (CENTURY model, Parton et al. 1987).
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[non_exhaustive]
pub enum SomPool {
    /// Active (microbial biomass) — fast turnover, 1–5 year residence time.
    Active,
    /// Slow (physically protected) — medium turnover, 20–50 year residence time.
    Slow,
    /// Passive (chemically recalcitrant) — very slow turnover, 200–1500 year residence time.
    Passive,
}

/// Soil organic carbon state (CENTURY-style three-pool model).
///
/// All values in kg C/m².
/// Typical temperate forest: active 0.5, slow 3.0, passive 8.0 kg C/m².
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SoilCarbon {
    /// Active pool — microbial biomass and labile SOM (kg C/m²).
    pub active: f32,
    /// Slow pool — physically protected, intermediate turnover (kg C/m²).
    pub slow: f32,
    /// Passive pool — chemically recalcitrant humus (kg C/m²).
    pub passive: f32,
}

impl SoilCarbon {
    /// Create a soil carbon pool.
    #[must_use]
    pub fn new(active: f32, slow: f32, passive: f32) -> Self {
        Self {
            active: active.max(0.0),
            slow: slow.max(0.0),
            passive: passive.max(0.0),
        }
    }

    /// Temperate forest soil carbon (typical values).
    #[must_use]
    pub fn temperate_forest() -> Self {
        Self {
            active: 0.5,
            slow: 3.0,
            passive: 8.0,
        }
    }

    /// Grassland soil carbon.
    #[must_use]
    pub fn grassland() -> Self {
        Self {
            active: 0.3,
            slow: 2.0,
            passive: 5.0,
        }
    }

    /// Total soil organic carbon (kg C/m²).
    #[must_use]
    #[inline]
    pub fn total(&self) -> f32 {
        self.active + self.slow + self.passive
    }
}

/// Turnover rate for a SOM pool (per year at 25°C, optimal moisture).
///
/// Set from field residence times of the CENTURY pools (Parton et al. 1987
/// report active 1–5 yr, slow 20–40 yr, passive 200–1500 yr):
/// - Active: k = 0.5/yr (2 year residence time)
/// - Slow: k = 0.02/yr (50 year residence time)
/// - Passive: k = 0.001/yr (1000 year residence time)
///
/// These are applied as the 25 °C, optimal-moisture rate and then reduced by
/// [`temperature_decomposition_factor`] and [`moisture_decomposition_factor`],
/// so field turnover under temperate conditions is roughly 3× slower than
/// the listed residence times. CENTURY's own maximum rates (about 7.3 /yr
/// for the active and 0.2 /yr for the slow pool) are higher for the same
/// reason.
///
/// - `pool` — SOM pool type
#[must_use]
#[inline]
pub fn som_turnover_rate(pool: SomPool) -> f32 {
    let rate = match pool {
        SomPool::Active => 0.5,
        SomPool::Slow => 0.02,
        SomPool::Passive => 0.001,
    };
    tracing::trace!(?pool, rate, "som_turnover_rate");
    rate
}

/// Transfer fractions between SOM pools during decomposition.
///
/// When a pool decomposes, carbon is partitioned:
/// - Some is respired as CO₂ (heterotrophic respiration)
/// - Some transfers to the next slower pool
/// - The rest is recycled into the active (microbial) pool
///
/// Returns `(fraction_to_next_pool, fraction_respired)`; the recycled
/// fraction is `1 − to_next − respired`.
///
/// CENTURY coefficients (Parton et al. 1987):
/// - Active: 0.40 → slow, 0.60 respired (CENTURY's 0.85 − 0.68 × silt+clay
///   at silt+clay ≈ 0.37; its 0.4% → passive is folded into slow)
/// - Slow: 0.03 → passive, 0.55 respired, 0.42 recycled to active
/// - Passive: 0.55 respired, 0.45 recycled to active
///
/// Until 1.0.1 the slow pool respired 0.97 and the passive pool 1.0 of what
/// decomposed, with no recycling to the active pool.
///
/// - `pool` — source SOM pool
#[must_use]
pub fn som_transfer_fractions(pool: SomPool) -> (f32, f32) {
    let fracs = match pool {
        SomPool::Active => (0.40, 0.60),
        SomPool::Slow => (0.03, 0.55),
        SomPool::Passive => (0.0, 0.55),
    };
    tracing::trace!(
        ?pool,
        transfer = fracs.0,
        respired = fracs.1,
        "som_transfer_fractions"
    );
    fracs
}

/// Daily SOM decomposition flux summary (kg C/m²).
///
/// The CENTURY recycling of slow- and passive-pool carbon back into the
/// active pool happens inside [`daily_som_turnover`] and is not reported as
/// a separate flux; it moves carbon between pools without changing the
/// total, so `Δtotal = litter_to_active − heterotrophic_respiration`.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SomFluxes {
    /// Carbon respired as CO₂ (heterotrophic respiration, kg C/m²).
    pub heterotrophic_respiration: f32,
    /// Carbon transferred from active → slow (kg C/m²).
    pub active_to_slow: f32,
    /// Carbon transferred from slow → passive (kg C/m²).
    pub slow_to_passive: f32,
    /// Litter carbon entering active pool (kg C/m²).
    pub litter_to_active: f32,
}

/// Run a daily soil carbon turnover step.
///
/// Processes:
/// 1. Litter input enters active pool
/// 2. Each pool decomposes at its rate × temperature × moisture factor
///    (computed from the pools after the litter input)
/// 3. Decomposed carbon is respired, passed to the next slower pool, or
///    recycled into the active pool, per [`som_transfer_fractions`]
///
/// All rates modulated by temperature and moisture (same factors as litter decomposition).
///
/// - `soil_c` — mutable soil carbon pools
/// - `litter_input_kg_c_m2` — daily litter carbon input (kg C/m²)
/// - `temp_celsius` — soil temperature (°C)
/// - `moisture_fraction` — soil moisture (0.0–1.0, where 0.6 ≈ field capacity)
#[must_use]
pub fn daily_som_turnover(
    soil_c: &mut SoilCarbon,
    litter_input_kg_c_m2: f32,
    temp_celsius: f32,
    moisture_fraction: f32,
) -> SomFluxes {
    let temp_f = q10_soil_factor(temp_celsius);
    let moist_f = soil_moisture_bell(moisture_fraction);
    let env_modifier = temp_f * moist_f;

    // 1. Litter → active pool
    let litter_in = litter_input_kg_c_m2.max(0.0);
    soil_c.active += litter_in;

    // 2. Decomposition of each pool (explicit daily step, from current pools)
    let decomposed = |pool_c: f32, pool: SomPool| {
        let k_daily = som_turnover_rate(pool) / 365.0 * env_modifier;
        (pool_c * k_daily).clamp(0.0, pool_c.max(0.0))
    };
    let active_decomposed = decomposed(soil_c.active, SomPool::Active);
    let slow_decomposed = decomposed(soil_c.slow, SomPool::Slow);
    let passive_decomposed = decomposed(soil_c.passive, SomPool::Passive);

    // 3. Partition into transfer, respiration and recycling
    let (active_transfer, active_resp_frac) = som_transfer_fractions(SomPool::Active);
    let (slow_transfer, slow_resp_frac) = som_transfer_fractions(SomPool::Slow);
    let (_, passive_resp_frac) = som_transfer_fractions(SomPool::Passive);

    let active_to_slow = active_decomposed * active_transfer;
    let slow_to_passive = slow_decomposed * slow_transfer;
    let active_resp = active_decomposed * active_resp_frac;
    let slow_resp = slow_decomposed * slow_resp_frac;
    let passive_resp = passive_decomposed * passive_resp_frac;
    // Recycled to the active pool: whatever is neither transferred nor respired
    let slow_to_active = slow_decomposed - slow_to_passive - slow_resp;
    let passive_to_active = passive_decomposed - passive_resp;

    soil_c.active += slow_to_active + passive_to_active - active_decomposed;
    soil_c.slow += active_to_slow - slow_decomposed;
    soil_c.passive += slow_to_passive - passive_decomposed;

    let fluxes = SomFluxes {
        heterotrophic_respiration: active_resp + slow_resp + passive_resp,
        active_to_slow,
        slow_to_passive,
        litter_to_active: litter_in,
    };

    tracing::trace!(
        litter_input = litter_in,
        temp_celsius,
        moisture_fraction,
        rh = fluxes.heterotrophic_respiration,
        slow_to_active,
        passive_to_active,
        active = soil_c.active,
        slow = soil_c.slow,
        passive = soil_c.passive,
        "daily_som_turnover"
    );

    fluxes
}

#[cfg(test)]
mod tests {
    use super::*;

    // --- Base rates ---

    #[test]
    fn leaf_decomposes_faster_than_wood() {
        assert!(
            base_decomposition_rate(LitterType::Leaf) > base_decomposition_rate(LitterType::Wood)
        );
    }

    #[test]
    fn reproductive_fastest() {
        let repro = base_decomposition_rate(LitterType::Reproductive);
        assert!(repro > base_decomposition_rate(LitterType::Leaf));
        assert!(repro > base_decomposition_rate(LitterType::FineRoot));
        assert!(repro > base_decomposition_rate(LitterType::Wood));
    }

    #[test]
    fn all_base_rates_positive() {
        for lt in [
            LitterType::Leaf,
            LitterType::FineRoot,
            LitterType::Wood,
            LitterType::Reproductive,
        ] {
            assert!(base_decomposition_rate(lt) > 0.0);
        }
    }

    // --- Temperature factor ---

    #[test]
    fn temp_factor_at_reference() {
        let f = temperature_decomposition_factor(25.0);
        assert!(
            (f - 1.0).abs() < 0.01,
            "at 25°C factor should be 1.0, got {f}"
        );
    }

    #[test]
    fn temp_factor_doubles_at_35() {
        let f = temperature_decomposition_factor(35.0);
        assert!((f - 2.0).abs() < 0.01, "Q10=2 → factor=2 at 35°C, got {f}");
    }

    #[test]
    fn temp_factor_halves_at_15() {
        let f = temperature_decomposition_factor(15.0);
        assert!(
            (f - 0.5).abs() < 0.01,
            "Q10=2 → factor=0.5 at 15°C, got {f}"
        );
    }

    #[test]
    fn temp_factor_frozen() {
        assert_eq!(temperature_decomposition_factor(-5.0), 0.0);
    }

    #[test]
    fn temp_factor_increases_with_temperature() {
        let cold = temperature_decomposition_factor(10.0);
        let warm = temperature_decomposition_factor(30.0);
        assert!(warm > cold);
    }

    // --- Moisture factor ---

    #[test]
    fn moisture_optimal_near_one() {
        let f = moisture_decomposition_factor(0.6);
        assert!(
            (f - 1.0).abs() < 0.01,
            "at field capacity, factor should be ~1.0, got {f}"
        );
    }

    #[test]
    fn moisture_dry_low() {
        let f = moisture_decomposition_factor(0.1);
        assert!(f < 0.3, "very dry should inhibit decomposition, got {f}");
    }

    #[test]
    fn moisture_waterlogged_low() {
        let f = moisture_decomposition_factor(0.95);
        assert!(f < 0.3, "waterlogged should inhibit decomposition, got {f}");
    }

    #[test]
    fn moisture_clamps_input() {
        let below = moisture_decomposition_factor(-0.5);
        let at_zero = moisture_decomposition_factor(0.0);
        assert_eq!(below, at_zero, "negative should clamp to 0");

        let above = moisture_decomposition_factor(1.5);
        let at_one = moisture_decomposition_factor(1.0);
        assert_eq!(above, at_one, ">1 should clamp to 1");
    }

    #[test]
    fn moisture_symmetric_around_optimum() {
        let dry = moisture_decomposition_factor(0.4); // 0.2 below optimum
        let wet = moisture_decomposition_factor(0.8); // 0.2 above optimum
        assert!((dry - wet).abs() < 0.01, "should be symmetric");
    }

    // --- Daily rate ---

    #[test]
    fn daily_rate_leaf_warm_moist() {
        let k = daily_decomposition_rate(LitterType::Leaf, 25.0, 0.6);
        // k_annual=1.5, temp=1.0, moist=1.0 → k_daily = 1.5/365 ≈ 0.00411
        assert!((k - 0.00411).abs() < 0.001, "got {k}");
    }

    #[test]
    fn daily_rate_frozen_is_zero() {
        let k = daily_decomposition_rate(LitterType::Leaf, -5.0, 0.6);
        assert_eq!(k, 0.0, "frozen → no decomposition");
    }

    #[test]
    fn daily_rate_wood_slower_than_leaf() {
        let leaf = daily_decomposition_rate(LitterType::Leaf, 20.0, 0.5);
        let wood = daily_decomposition_rate(LitterType::Wood, 20.0, 0.5);
        assert!(leaf > wood);
    }

    // --- Remaining mass ---

    #[test]
    fn remaining_mass_decreases() {
        let early = remaining_mass(100.0, 0.01, 30.0);
        let late = remaining_mass(100.0, 0.01, 365.0);
        assert!(early > late);
        assert!(late > 0.0);
    }

    #[test]
    fn remaining_mass_zero_days() {
        assert_eq!(remaining_mass(100.0, 0.01, 0.0), 100.0);
    }

    #[test]
    fn remaining_mass_zero_initial() {
        assert_eq!(remaining_mass(0.0, 0.01, 365.0), 0.0);
    }

    #[test]
    fn remaining_mass_known_value() {
        // 100 × e^(-0.01 × 100) = 100 × e^(-1) ≈ 36.79
        let m = remaining_mass(100.0, 0.01, 100.0);
        assert!((m - 36.79).abs() < 0.5, "got {m}");
    }

    // --- Mass decomposed ---

    #[test]
    fn mass_decomposed_complement() {
        let initial = 100.0;
        let remaining = remaining_mass(initial, 0.01, 100.0);
        let lost = mass_decomposed(initial, 0.01, 100.0);
        assert!((remaining + lost - initial).abs() < 0.01);
    }

    #[test]
    fn mass_decomposed_zero_days() {
        assert_eq!(mass_decomposed(100.0, 0.01, 0.0), 0.0);
    }

    #[test]
    fn mass_decomposed_zero_mass() {
        assert_eq!(mass_decomposed(0.0, 0.01, 100.0), 0.0);
    }

    // --- Nitrogen release ---

    #[test]
    fn nitrogen_release_basic() {
        // 10 kg decomposed, C:N = 45 → N = 10 × 0.45 / 45 = 0.1 kg
        let n = nitrogen_release(10.0, 45.0);
        assert!((n - 0.1).abs() < 0.001, "got {n}");
    }

    #[test]
    fn nitrogen_release_zero_mass() {
        assert_eq!(nitrogen_release(0.0, 40.0), 0.0);
    }

    #[test]
    fn nitrogen_release_zero_cn() {
        assert_eq!(nitrogen_release(10.0, 0.0), 0.0);
    }

    #[test]
    fn nitrogen_release_high_cn_less_nitrogen() {
        let low_cn = nitrogen_release(10.0, 30.0); // leaf-like
        let high_cn = nitrogen_release(10.0, 300.0); // wood-like
        assert!(low_cn > high_cn, "low C:N should release more nitrogen");
    }

    // --- Half-life ---

    #[test]
    fn half_life_known_value() {
        // k=0.01/day → t_half = ln(2)/0.01 ≈ 69.3 days
        let t = half_life_days(0.01);
        assert!((t - 69.3).abs() < 0.5, "got {t}");
    }

    #[test]
    fn half_life_zero_rate() {
        assert_eq!(half_life_days(0.0), f32::INFINITY);
    }

    #[test]
    fn half_life_negative_rate() {
        assert_eq!(half_life_days(-0.01), f32::INFINITY);
    }

    #[test]
    fn half_life_fast_rate_short() {
        let fast = half_life_days(0.1);
        let slow = half_life_days(0.001);
        assert!(fast < slow);
    }

    #[test]
    fn half_life_matches_remaining_mass() {
        let k = 0.005;
        let t_half = half_life_days(k);
        let remaining = remaining_mass(100.0, k, t_half);
        assert!(
            (remaining - 50.0).abs() < 0.5,
            "at half-life, mass should be ~50%, got {remaining}"
        );
    }

    // --- SOM pools ---

    #[test]
    fn som_total_sums() {
        let sc = SoilCarbon::new(0.5, 3.0, 8.0);
        assert!((sc.total() - 11.5).abs() < 0.01);
    }

    #[test]
    fn som_forest_preset() {
        let sc = SoilCarbon::temperate_forest();
        assert!(sc.active < sc.slow);
        assert!(sc.slow < sc.passive);
    }

    #[test]
    fn som_turnover_ordering() {
        assert!(som_turnover_rate(SomPool::Active) > som_turnover_rate(SomPool::Slow));
        assert!(som_turnover_rate(SomPool::Slow) > som_turnover_rate(SomPool::Passive));
    }

    #[test]
    fn som_transfer_fractions_match_century() {
        // Parton et al. (1987): slow → 0.55 CO₂, 0.03 passive, 0.42 active;
        // passive → 0.55 CO₂, 0.45 active.
        let expected = [
            (SomPool::Active, 0.40, 0.60, 0.0),
            (SomPool::Slow, 0.03, 0.55, 0.42),
            (SomPool::Passive, 0.0, 0.55, 0.45),
        ];
        for (pool, to_next, respired, recycled) in expected {
            let (t, r) = som_transfer_fractions(pool);
            assert!((t - to_next).abs() < 1e-6, "{pool:?} transfer {t}");
            assert!((r - respired).abs() < 1e-6, "{pool:?} respired {r}");
            assert!((1.0 - t - r - recycled).abs() < 1e-6, "{pool:?} recycled");
        }
    }

    #[test]
    fn som_passive_has_no_slower_pool() {
        let (transfer, _) = som_transfer_fractions(SomPool::Passive);
        assert_eq!(
            transfer, 0.0,
            "passive is the slowest pool — no onward transfer"
        );
    }

    #[test]
    fn som_slow_respires_55_percent_and_recycles_to_active() {
        let mut sc = SoilCarbon::new(0.0, 10.0, 0.0);
        let f = daily_som_turnover(&mut sc, 0.0, 25.0, 0.6);
        // 25 °C and moisture 0.6 are the reference: env modifier = 1
        let decomposed = 10.0 * som_turnover_rate(SomPool::Slow) / 365.0;
        assert!((f.heterotrophic_respiration / decomposed - 0.55).abs() < 1e-4);
        assert!((f.slow_to_passive / decomposed - 0.03).abs() < 1e-4);
        assert!(
            (sc.active / decomposed - 0.42).abs() < 1e-4,
            "recycled to active"
        );
    }

    #[test]
    fn som_passive_recycles_to_active() {
        let mut sc = SoilCarbon::new(0.0, 0.0, 100.0);
        let f = daily_som_turnover(&mut sc, 0.0, 25.0, 0.6);
        let decomposed = 100.0 * som_turnover_rate(SomPool::Passive) / 365.0;
        assert!((f.heterotrophic_respiration / decomposed - 0.55).abs() < 1e-4);
        assert!((sc.active / decomposed - 0.45).abs() < 1e-4);
    }

    #[test]
    fn som_turnover_litter_enters_active() {
        let mut sc = SoilCarbon::new(0.0, 0.0, 0.0);
        let f = daily_som_turnover(&mut sc, 0.01, 25.0, 0.6);
        assert!((f.litter_to_active - 0.01).abs() < 0.001);
        // Active pool should have litter minus what decomposed
        assert!(sc.active > 0.0);
    }

    #[test]
    fn som_turnover_produces_co2() {
        let mut sc = SoilCarbon::temperate_forest();
        let f = daily_som_turnover(&mut sc, 0.0, 25.0, 0.6);
        assert!(
            f.heterotrophic_respiration > 0.0,
            "SOM decomposition should produce CO2"
        );
    }

    #[test]
    fn som_turnover_active_feeds_slow() {
        let mut sc = SoilCarbon::new(1.0, 0.0, 0.0);
        let f = daily_som_turnover(&mut sc, 0.0, 25.0, 0.6);
        assert!(f.active_to_slow > 0.0, "active should feed slow pool");
        assert!(sc.slow > 0.0);
    }

    #[test]
    fn som_turnover_frozen_no_decomposition() {
        let mut sc = SoilCarbon::temperate_forest();
        let before = sc.total();
        let f = daily_som_turnover(&mut sc, 0.0, -5.0, 0.6);
        assert_eq!(f.heterotrophic_respiration, 0.0);
        assert!((sc.total() - before).abs() < 0.0001);
    }

    #[test]
    fn som_turnover_conservation() {
        let mut sc = SoilCarbon::temperate_forest();
        let before = sc.total();
        let f = daily_som_turnover(&mut sc, 0.01, 20.0, 0.5);
        let after = sc.total();
        // total_after = total_before + litter_in - respired
        let expected = before + f.litter_to_active - f.heterotrophic_respiration;
        assert!(
            (after - expected).abs() < 0.0001,
            "carbon conservation: after={after}, expected={expected}"
        );
    }

    #[test]
    fn som_conservation_over_decades() {
        let mut sc = SoilCarbon::grassland();
        let start = sc.total();
        let (mut litter, mut rh) = (0.0_f64, 0.0_f64);
        for day in 0..(365 * 30) {
            let temp = 10.0 + 12.0 * (day as f32 / 365.0 * std::f32::consts::TAU).sin();
            let f = daily_som_turnover(&mut sc, 0.0008, temp, 0.55);
            litter += f64::from(f.litter_to_active);
            rh += f64::from(f.heterotrophic_respiration);
        }
        let expected = f64::from(start) + litter - rh;
        assert!(
            (f64::from(sc.total()) - expected).abs() < 1e-3,
            "total {} vs {expected}",
            sc.total()
        );
        assert!(sc.active >= 0.0 && sc.slow >= 0.0 && sc.passive >= 0.0);
    }

    #[test]
    fn som_multi_year_reaches_equilibrium() {
        let mut sc = SoilCarbon::new(0.0, 0.0, 0.0);
        // Add constant litter for 10 years
        for _ in 0..(365 * 10) {
            let _ = daily_som_turnover(&mut sc, 0.005, 20.0, 0.5);
        }
        // Active pool should reach quasi-equilibrium
        let active_before = sc.active;
        for _ in 0..365 {
            let _ = daily_som_turnover(&mut sc, 0.005, 20.0, 0.5);
        }
        let change = (sc.active - active_before).abs() / active_before;
        assert!(
            change < 0.05,
            "active pool should be near equilibrium after 10yr, change={change}"
        );
    }
}
