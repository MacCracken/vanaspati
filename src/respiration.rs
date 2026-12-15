//! Plant respiration — maintenance and growth respiration for carbon budget.
//!
//! Plants consume a significant fraction (40–60%) of gross photosynthesis
//! for their own metabolic needs. Net primary productivity (NPP) is what
//! remains: NPP = GPP - Ra (autotrophic respiration).
//!
//! Two components:
//! - **Maintenance respiration** — cost of keeping existing tissue alive
//! - **Growth respiration** — cost of constructing new tissue

use serde::{Deserialize, Serialize};

/// Respiration component type.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[non_exhaustive]
pub enum RespirationComponent {
    /// Maintenance — metabolic cost of existing tissue.
    Maintenance,
    /// Growth — construction cost of new tissue.
    Growth,
}

/// Maintenance respiration per unit tissue N of live tissue at 20 °C
/// (kg C / kg N / day).
///
/// Ryan (1991): 0.0106 mol C / mol N / h = 0.0106 × (12/14) × 24
/// = 0.218 kg C / kg N / day. The same base rate is used by Biome-BGC and
/// CLM (2.525 × 10⁻⁶ g C / g N / s).
const LIVE_TISSUE_MR_PER_N: f32 = 0.218;

/// Effective maintenance respiration per unit N of whole woody tissue at
/// 20 °C (kg C / kg N / day).
///
/// Only sapwood parenchyma respires; heartwood and dead xylem carry N but
/// no metabolism. Applied to total stem/coarse-root mass and N, the Ryan
/// rate scaled to a ~5% live share gives ≈ 0.010.
const WHOLE_WOOD_MR_PER_N: f32 = 0.010;

/// Q10 of maintenance respiration (Ryan 1991).
const MR_Q10: f32 = 2.0;

/// Reference temperature of the maintenance coefficients (°C).
const MR_REFERENCE_C: f32 = 20.0;

/// Maintenance respiration below 0 °C as a fraction of the 20 °C rate
/// (dormant metabolism).
const MR_FROZEN_FACTOR: f32 = 0.1;

/// Temperature multiplier for maintenance respiration (dimensionless).
///
/// `Q10^((T − 20)/10)` above 0 °C; a flat 0.1 (dormant) below 0 °C.
#[inline]
fn maintenance_temperature_factor(temp_celsius: f32) -> f32 {
    if temp_celsius < 0.0 {
        MR_FROZEN_FACTOR
    } else {
        MR_Q10.powf((temp_celsius - MR_REFERENCE_C) / 10.0)
    }
}

/// Maintenance respiration rate (kg C/day).
///
/// Proportional to tissue nitrogen content and temperature (Ryan 1991).
///
/// `R_m = biomass × N_concentration × r_m × Q10^((T - 20) / 10)`
///
/// where r_m = 0.218 kg C / kg N / day at 20 °C (Ryan 1991; also Biome-BGC
/// and CLM) and Q10 = 2. Until 1.0.1 this used 0.025, about 9× too low.
///
/// The rate applies to **live** tissue: leaves, fine roots, sapwood. For a
/// tree whose stem is mostly heartwood, use
/// [`partitioned_maintenance_respiration`], whose woody coefficient accounts
/// for the small live fraction.
///
/// Maintenance respiration increases with:
/// - More biomass (more tissue to maintain)
/// - Higher tissue N (metabolically active tissue costs more)
/// - Higher temperature (enzyme kinetics)
///
/// Below 0°C, maintenance respiration is a flat 10% of the 20 °C rate
/// (dormant metabolism).
///
/// - `biomass_kg` — live biomass (kg dry matter)
/// - `nitrogen_concentration` — tissue N (kg N / kg biomass, typically 0.005–0.020)
/// - `temp_celsius` — air/tissue temperature (°C)
#[must_use]
pub fn maintenance_respiration(
    biomass_kg: f32,
    nitrogen_concentration: f32,
    temp_celsius: f32,
) -> f32 {
    if biomass_kg <= 0.0 || nitrogen_concentration <= 0.0 {
        return 0.0;
    }
    let temp_factor = maintenance_temperature_factor(temp_celsius);
    let r_m = biomass_kg * nitrogen_concentration * LIVE_TISSUE_MR_PER_N * temp_factor;
    tracing::trace!(
        biomass_kg,
        nitrogen_concentration,
        temp_celsius,
        temp_factor,
        r_m,
        "maintenance_respiration"
    );
    r_m
}

/// Growth respiration (kg C respired from the carbon allocated to growth).
///
/// Construction cost of converting photosynthate into structural biomass.
/// Approximately 25% of carbon allocated to growth is respired (Penning de
/// Vries 1975), meaning growth efficiency is ~75%: 1 kg C allocated builds
/// 0.75 kg C of tissue and respires 0.25 kg C.
///
/// `R_g = new_biomass_c × growth_respiration_fraction`
///
/// The fraction varies slightly by tissue type but 0.25 is a robust default.
///
/// - `new_biomass_carbon_kg` — carbon allocated to new growth (kg C)
#[must_use]
#[inline]
pub fn growth_respiration(new_biomass_carbon_kg: f32) -> f32 {
    if new_biomass_carbon_kg <= 0.0 {
        return 0.0;
    }
    let fraction = 0.25; // 25% of new C is respired (Penning de Vries 1975)
    let r_g = new_biomass_carbon_kg * fraction;
    tracing::trace!(new_biomass_carbon_kg, r_g, "growth_respiration");
    r_g
}

/// Growth respiration fraction — the proportion of allocated carbon lost
/// to construction costs (dimensionless, 0.0–1.0).
///
/// Default: 0.25 (Penning de Vries 1975).
/// Lipid-rich tissue (seeds): ~0.35. Cellulose: ~0.20.
///
/// - `is_reproductive` — true for seeds/fruits (higher lipid content)
#[must_use]
#[inline]
pub fn growth_respiration_fraction(is_reproductive: bool) -> f32 {
    if is_reproductive {
        0.35 // lipid-rich seeds cost more
    } else {
        0.25 // structural tissue (Penning de Vries 1975)
    }
}

/// Total autotrophic respiration (kg C/day).
///
/// `Ra = R_maintenance + R_growth`
///
/// - `maintenance_kg_c` — daily maintenance respiration (kg C/day)
/// - `growth_kg_c` — daily growth respiration (kg C/day)
#[must_use]
#[inline]
pub fn total_autotrophic_respiration(maintenance_kg_c: f32, growth_kg_c: f32) -> f32 {
    let ra = maintenance_kg_c.max(0.0) + growth_kg_c.max(0.0);
    tracing::trace!(
        maintenance_kg_c,
        growth_kg_c,
        ra,
        "total_autotrophic_respiration"
    );
    ra
}

/// Net primary productivity from gross photosynthesis (kg C/day).
///
/// `NPP = GPP - Ra`
///
/// This is the fundamental carbon budget equation. NPP is the carbon
/// available for growth, reproduction, and storage after metabolic costs.
///
/// If Ra > GPP (carbon starvation), NPP is negative — the plant is
/// consuming its reserves.
///
/// - `gross_photosynthesis_kg_c` — daily GPP (kg C/day)
/// - `autotrophic_respiration_kg_c` — daily Ra (kg C/day)
#[must_use]
#[inline]
pub fn net_primary_productivity_carbon(
    gross_photosynthesis_kg_c: f32,
    autotrophic_respiration_kg_c: f32,
) -> f32 {
    let npp = gross_photosynthesis_kg_c - autotrophic_respiration_kg_c;
    tracing::trace!(
        gross_photosynthesis_kg_c,
        autotrophic_respiration_kg_c,
        npp,
        "net_primary_productivity_carbon"
    );
    npp
}

/// Organ-specific maintenance respiration coefficients.
///
/// Different tissues have different metabolic costs. Leaves and fine roots
/// are fully alive; wood is mostly dead cells (only sapwood parenchyma
/// respires).
///
/// Returns respiration coefficient (kg C / kg N / day at 20°C):
/// - non-woody: 0.218 (Ryan 1991)
/// - woody: 0.010, an effective rate per unit N of *whole* wood (≈ 5% live)
///
/// - `is_woody` — true for stem/coarse root tissue
#[must_use]
#[inline]
pub fn organ_respiration_coefficient(is_woody: bool) -> f32 {
    if is_woody {
        WHOLE_WOOD_MR_PER_N
    } else {
        LIVE_TISSUE_MR_PER_N
    }
}

/// Partitioned maintenance respiration for a plant with known organ biomass (kg C/day).
///
/// Computes maintenance respiration separately for each organ pool,
/// using organ-specific coefficients ([`organ_respiration_coefficient`])
/// and a shared temperature factor.
///
/// Leaves use the live-tissue rate with `leaf_n`; stem and root use the
/// whole-wood rate with `wood_n` (the root pool is treated as coarse-root
/// dominated — pass fine-root mass with `leaf_kg` if it should respire at
/// the live-tissue rate).
///
/// - `leaf_kg` — leaf biomass (kg)
/// - `stem_kg` — stem biomass (kg)
/// - `root_kg` — root biomass (kg)
/// - `leaf_n` — leaf N concentration (kg N / kg biomass)
/// - `wood_n` — stem/root N concentration (kg N / kg biomass)
/// - `temp_celsius` — temperature (°C)
#[must_use]
pub fn partitioned_maintenance_respiration(
    leaf_kg: f32,
    stem_kg: f32,
    root_kg: f32,
    leaf_n: f32,
    wood_n: f32,
    temp_celsius: f32,
) -> f32 {
    let temp_factor = maintenance_temperature_factor(temp_celsius);
    let leaf_coeff = organ_respiration_coefficient(false);
    let wood_coeff = organ_respiration_coefficient(true);

    let r_leaf = leaf_kg.max(0.0) * leaf_n.max(0.0) * leaf_coeff * temp_factor;
    let r_stem = stem_kg.max(0.0) * wood_n.max(0.0) * wood_coeff * temp_factor;
    let r_root = root_kg.max(0.0) * wood_n.max(0.0) * wood_coeff * temp_factor;
    let total = r_leaf + r_stem + r_root;

    tracing::trace!(
        leaf_kg,
        stem_kg,
        root_kg,
        temp_celsius,
        r_leaf,
        r_stem,
        r_root,
        total,
        "partitioned_maintenance_respiration"
    );
    total
}

#[cfg(test)]
mod tests {
    use super::*;

    // --- maintenance respiration ---

    #[test]
    fn maintenance_at_reference_temp() {
        // 100 kg biomass, 1.2% N, 20°C → 100 × 0.012 × 0.218 × 1.0 = 0.2616 kg C/day
        let r = maintenance_respiration(100.0, 0.012, 20.0);
        assert!((r - 0.2616).abs() < 1e-4, "got {r}");
    }

    #[test]
    fn maintenance_matches_ryan_1991_rate() {
        // Ryan (1991): 0.0106 mol C / mol N / h at 20 °C. 1 kg N of live
        // tissue → 0.0106 × (12/14) × 24 = 0.218 kg C/day.
        let ryan = 0.0106 * (12.0 / 14.0) * 24.0;
        let r = maintenance_respiration(1.0, 1.0, 20.0);
        assert!((r - ryan).abs() < 1e-3, "got {r}, Ryan {ryan}");
    }

    #[test]
    fn maintenance_leaf_share_of_gpp_is_plausible() {
        // Leaf maintenance for a temperate canopy: 0.4 kg leaf/m², 2% N, 15 °C
        // → ≈ 1.2 g C/m²/day, ~10% of a 12 g C/m²/day summer GPP (Ryan 1991
        // range). With the old 0.025 coefficient it was ~1%.
        let r = maintenance_respiration(0.4, 0.02, 15.0);
        assert!((0.0010..0.0014).contains(&r), "got {r} kg C/m²/day");
    }

    #[test]
    fn maintenance_doubles_at_30c() {
        let r20 = maintenance_respiration(100.0, 0.012, 20.0);
        let r30 = maintenance_respiration(100.0, 0.012, 30.0);
        assert!((r30 / r20 - 2.0).abs() < 0.01, "Q10=2 should double");
    }

    #[test]
    fn maintenance_frozen_reduced() {
        let warm = maintenance_respiration(100.0, 0.012, 20.0);
        let frozen = maintenance_respiration(100.0, 0.012, -5.0);
        assert!(frozen < warm * 0.15, "frozen should be ~10% of reference");
    }

    #[test]
    fn maintenance_zero_biomass() {
        assert_eq!(maintenance_respiration(0.0, 0.012, 20.0), 0.0);
    }

    #[test]
    fn maintenance_zero_nitrogen() {
        assert_eq!(maintenance_respiration(100.0, 0.0, 20.0), 0.0);
    }

    #[test]
    fn maintenance_proportional_to_biomass() {
        let small = maintenance_respiration(50.0, 0.012, 20.0);
        let large = maintenance_respiration(100.0, 0.012, 20.0);
        assert!((large / small - 2.0).abs() < 0.01);
    }

    #[test]
    fn maintenance_proportional_to_nitrogen() {
        let low_n = maintenance_respiration(100.0, 0.006, 20.0);
        let high_n = maintenance_respiration(100.0, 0.012, 20.0);
        assert!((high_n / low_n - 2.0).abs() < 0.01);
    }

    // --- growth respiration ---

    #[test]
    fn growth_respiration_basic() {
        let r = growth_respiration(1.0);
        assert!((r - 0.25).abs() < 0.01, "25% of new C, got {r}");
    }

    #[test]
    fn growth_respiration_zero() {
        assert_eq!(growth_respiration(0.0), 0.0);
    }

    #[test]
    fn growth_respiration_negative() {
        assert_eq!(growth_respiration(-1.0), 0.0);
    }

    #[test]
    fn growth_fraction_reproductive_higher() {
        assert!(growth_respiration_fraction(true) > growth_respiration_fraction(false));
    }

    // --- total autotrophic ---

    #[test]
    fn total_respiration_sums() {
        let ra = total_autotrophic_respiration(0.03, 0.01);
        assert!((ra - 0.04).abs() < 0.001);
    }

    // --- NPP ---

    #[test]
    fn npp_positive_when_gpp_exceeds_ra() {
        let npp = net_primary_productivity_carbon(0.10, 0.04);
        assert!((npp - 0.06).abs() < 0.001);
    }

    #[test]
    fn npp_negative_carbon_starvation() {
        let npp = net_primary_productivity_carbon(0.02, 0.04);
        assert!(npp < 0.0, "Ra > GPP should cause negative NPP");
    }

    #[test]
    fn npp_zero_when_balanced() {
        let npp = net_primary_productivity_carbon(0.04, 0.04);
        assert!((npp).abs() < 0.001);
    }

    // --- organ-specific ---

    #[test]
    fn wood_cheaper_than_leaves() {
        assert!(organ_respiration_coefficient(true) < organ_respiration_coefficient(false));
    }

    // --- partitioned ---

    #[test]
    fn partitioned_leaf_dominant() {
        // Equal biomass but leaves are metabolically expensive
        let r = partitioned_maintenance_respiration(50.0, 50.0, 50.0, 0.020, 0.005, 20.0);
        // Leaf: 50 × 0.020 × 0.218 = 0.218
        // Stem: 50 × 0.005 × 0.010 = 0.0025
        // Root: 50 × 0.005 × 0.010 = 0.0025
        // Total: 0.223
        assert!((r - 0.223).abs() < 1e-4, "got {r}");
    }

    #[test]
    fn partitioned_matches_single_pool_for_leaves() {
        let part = partitioned_maintenance_respiration(10.0, 0.0, 0.0, 0.02, 0.004, 12.0);
        let single = maintenance_respiration(10.0, 0.02, 12.0);
        assert!((part - single).abs() < 1e-6, "{part} vs {single}");
    }

    #[test]
    fn partitioned_frozen_is_ten_percent() {
        let r20 = partitioned_maintenance_respiration(5.0, 50.0, 20.0, 0.02, 0.004, 20.0);
        let frozen = partitioned_maintenance_respiration(5.0, 50.0, 20.0, 0.02, 0.004, -3.0);
        assert!((frozen / r20 - 0.1).abs() < 1e-5);
    }

    #[test]
    fn partitioned_zero_biomass() {
        let r = partitioned_maintenance_respiration(0.0, 0.0, 0.0, 0.020, 0.005, 20.0);
        assert_eq!(r, 0.0);
    }

    #[test]
    fn partitioned_temperature_response() {
        let cool = partitioned_maintenance_respiration(50.0, 100.0, 50.0, 0.015, 0.005, 10.0);
        let warm = partitioned_maintenance_respiration(50.0, 100.0, 50.0, 0.015, 0.005, 25.0);
        assert!(warm > cool);
    }
}
