use serde::{Deserialize, Serialize};

/// Carbon pool partitioned across plant organs.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BiomassPool {
    pub leaf_kg: f32,         // kilograms
    pub stem_kg: f32,         // kilograms
    pub root_kg: f32,         // kilograms
    pub reproductive_kg: f32, // kilograms
}

impl BiomassPool {
    /// Total biomass across all pools (kg).
    #[must_use]
    pub fn total_kg(&self) -> f32 {
        self.leaf_kg + self.stem_kg + self.root_kg + self.reproductive_kg
    }

    /// Oak: large tree, stem-heavy.
    #[must_use]
    pub fn oak() -> Self {
        Self {
            leaf_kg: 50.0,
            stem_kg: 2000.0,
            root_kg: 500.0,
            reproductive_kg: 20.0,
        }
    }

    /// Bamboo: fast-growing, stem-dominant.
    #[must_use]
    pub fn bamboo() -> Self {
        Self {
            leaf_kg: 15.0,
            stem_kg: 100.0,
            root_kg: 30.0,
            reproductive_kg: 5.0,
        }
    }

    /// Grass: leaf-dominant, shallow roots.
    #[must_use]
    pub fn grass() -> Self {
        Self {
            leaf_kg: 0.02,
            stem_kg: 0.01,
            root_kg: 0.015,
            reproductive_kg: 0.005,
        }
    }
}

/// Carbon allocation strategy.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[non_exhaustive]
pub enum AllocationStrategy {
    /// Balanced vegetative growth (leaf 0.30, stem 0.35, root 0.30, repro 0.05).
    Balanced,
    /// Drought/nutrient stress — heavy root investment (root 0.65).
    StressedRoot,
    /// Flowering/fruiting phase — heavy reproductive investment (repro 0.60).
    Reproductive,
}

/// Partition carbon gain across plant organs.
///
/// Fractions per strategy:
/// - Balanced: leaf 0.30, stem 0.35, root 0.30, repro 0.05
/// - StressedRoot: leaf 0.15, stem 0.15, root 0.65, repro 0.05
/// - Reproductive: leaf 0.15, stem 0.15, root 0.10, repro 0.60
///
/// - `total_carbon_g` — total carbon gain to allocate (grams)
/// - `strategy` — allocation strategy
///
/// Returns pool in kg (input grams / 1000).
#[must_use]
pub fn allocate(total_carbon_g: f32, strategy: AllocationStrategy) -> BiomassPool {
    if total_carbon_g <= 0.0 {
        return BiomassPool {
            leaf_kg: 0.0,
            stem_kg: 0.0,
            root_kg: 0.0,
            reproductive_kg: 0.0,
        };
    }
    let kg = total_carbon_g / 1000.0;
    let (leaf, stem, root, repro) = match strategy {
        AllocationStrategy::Balanced => (0.30, 0.35, 0.30, 0.05),
        AllocationStrategy::StressedRoot => (0.15, 0.15, 0.65, 0.05),
        AllocationStrategy::Reproductive => (0.15, 0.15, 0.10, 0.60),
    };
    let pool = BiomassPool {
        leaf_kg: kg * leaf,
        stem_kg: kg * stem,
        root_kg: kg * root,
        reproductive_kg: kg * repro,
    };
    tracing::trace!(
        total_carbon_g,
        ?strategy,
        total_kg = pool.total_kg(),
        "allocate"
    );
    pool
}

/// Exponent of stem diameter on height under elastic similarity:
/// `H ∝ D^(2/3)` ⇒ `D ∝ H^(3/2)` (McMahon 1973; West, Brown & Enquist 1999).
const DIAMETER_HEIGHT_EXPONENT: f32 = 1.5;

/// Exponent of leaf area on height: pipe model (leaf area ∝ stem
/// cross-section ∝ D², Shinozaki et al. 1964) with `D ∝ H^(3/2)` gives
/// `leaf_area ∝ H³`.
const LEAF_AREA_HEIGHT_EXPONENT: f32 = 3.0;

/// Stem diameter from height using allometric scaling (meters).
///
/// `diameter = coefficient × height^1.5`
///
/// Elastic similarity (McMahon 1973), the tree-scale prediction of
/// metabolic scaling theory (West, Brown, Enquist 1999): `H ∝ D^(2/3)`, so
/// diameter grows faster than height and tall trees are disproportionately
/// thick. Until 1.0.1 the exponent was 0.67 — the inverse relation.
///
/// Applies to self-supporting woody stems. Typical coefficients (m^-0.5):
/// oak 0.0048 (25 m → 0.60 m, 10 m → 0.15 m, 2 m → 1.4 cm), conifer 0.004.
/// Culms (bamboo) and herbaceous stems do not follow elastic similarity;
/// fit the coefficient at the height of interest.
///
/// - `height_m` — plant height (meters)
/// - `species_coefficient` — scaling coefficient (m^-0.5)
#[must_use]
pub fn height_to_diameter(height_m: f32, species_coefficient: f32) -> f32 {
    if height_m <= 0.0 || species_coefficient <= 0.0 {
        return 0.0;
    }
    let diameter = species_coefficient * height_m.powf(DIAMETER_HEIGHT_EXPONENT);
    tracing::trace!(
        height_m,
        species_coefficient,
        diameter,
        "height_to_diameter"
    );
    diameter
}

/// Leaf area from height using allometric scaling (m²).
///
/// `leaf_area = coefficient × height^3`
///
/// Pipe model theory (Shinozaki et al. 1964): leaf area is proportional to
/// the conducting stem cross-section, ∝ D². With elastic similarity
/// (`D ∝ H^1.5`, see [`height_to_diameter`]) that is ∝ H³. Until 1.0.1 the
/// exponent was 1.5, which gave a 1 m seedling 8 m² of leaves with the
/// documented oak coefficient.
///
/// Typical coefficient for broadleaf trees (m^-1): 0.04 (25 m → 625 m²,
/// 10 m → 40 m², 1 m → 0.04 m²). Conifers carry more leaf area per sapwood
/// area: 0.05–0.08.
///
/// - `height_m` — plant height (meters)
/// - `species_coefficient` — scaling coefficient (m^-1)
#[must_use]
pub fn height_to_leaf_area(height_m: f32, species_coefficient: f32) -> f32 {
    if height_m <= 0.0 || species_coefficient <= 0.0 {
        return 0.0;
    }
    let area = species_coefficient * height_m.powf(LEAF_AREA_HEIGHT_EXPONENT);
    tracing::trace!(height_m, species_coefficient, area, "height_to_leaf_area");
    area
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn allocate_balanced_sums_to_input() {
        let pool = allocate(1000.0, AllocationStrategy::Balanced);
        let total = pool.total_kg();
        assert!(
            (total - 1.0).abs() < 0.001,
            "1000g should yield 1.0kg total, got {total}"
        );
    }

    #[test]
    fn allocate_stressed_root_dominant() {
        let pool = allocate(1000.0, AllocationStrategy::StressedRoot);
        assert!(pool.root_kg > pool.leaf_kg);
        assert!(pool.root_kg > pool.stem_kg);
        assert!(pool.root_kg > pool.reproductive_kg);
    }

    #[test]
    fn allocate_reproductive_dominant() {
        let pool = allocate(1000.0, AllocationStrategy::Reproductive);
        assert!(pool.reproductive_kg > pool.leaf_kg);
        assert!(pool.reproductive_kg > pool.stem_kg);
        assert!(pool.reproductive_kg > pool.root_kg);
    }

    #[test]
    fn allocate_zero_carbon() {
        let pool = allocate(0.0, AllocationStrategy::Balanced);
        assert_eq!(pool.total_kg(), 0.0);
    }

    #[test]
    fn allocate_negative_carbon() {
        let pool = allocate(-100.0, AllocationStrategy::Balanced);
        assert_eq!(pool.total_kg(), 0.0);
    }

    #[test]
    fn height_to_diameter_increases() {
        let short = height_to_diameter(5.0, 0.0048);
        let tall = height_to_diameter(25.0, 0.0048);
        assert!(tall > short);
    }

    #[test]
    fn height_to_diameter_elastic_similarity() {
        // H ∝ D^(2/3): doubling D multiplies H by 2^(2/3), i.e. doubling H
        // multiplies D by 2^(3/2) ≈ 2.83 (1.0.0 gave 2^0.67 ≈ 1.59).
        let d10 = height_to_diameter(10.0, 0.0048);
        let d20 = height_to_diameter(20.0, 0.0048);
        assert!(
            (d20 / d10 - 2.0_f32.powf(1.5)).abs() < 1e-4,
            "{}",
            d20 / d10
        );
        // Documented oak reference: 25 m → 0.60 m
        assert!((height_to_diameter(25.0, 0.0048) - 0.60).abs() < 1e-3);
    }

    #[test]
    fn height_to_diameter_zero() {
        assert_eq!(height_to_diameter(0.0, 0.04), 0.0);
    }

    #[test]
    fn height_to_diameter_negative() {
        assert_eq!(height_to_diameter(-5.0, 0.04), 0.0);
    }

    #[test]
    fn height_to_leaf_area_increases() {
        let short = height_to_leaf_area(5.0, 0.04);
        let tall = height_to_leaf_area(25.0, 0.04);
        assert!(tall > short);
    }

    #[test]
    fn leaf_area_follows_pipe_model() {
        // Leaf area ∝ D²: the ratio leaf_area / diameter² is constant with height.
        let ratio = |h: f32| height_to_leaf_area(h, 0.04) / height_to_diameter(h, 0.0048).powi(2);
        let (r2, r25) = (ratio(2.0), ratio(25.0));
        assert!((r2 / r25 - 1.0).abs() < 1e-4, "{r2} vs {r25}");
        // Documented broadleaf reference: 25 m → 625 m², 1 m → 0.04 m²
        assert!((height_to_leaf_area(25.0, 0.04) - 625.0).abs() < 0.1);
        assert!((height_to_leaf_area(1.0, 0.04) - 0.04).abs() < 1e-6);
    }

    #[test]
    fn oak_larger_diameter_than_bamboo() {
        let oak = height_to_diameter(20.0, 0.0048);
        let bamboo = height_to_diameter(20.0, 0.0013);
        assert!(oak > bamboo);
    }

    #[test]
    fn total_kg_sums_correctly() {
        let pool = BiomassPool {
            leaf_kg: 1.0,
            stem_kg: 2.0,
            root_kg: 3.0,
            reproductive_kg: 4.0,
        };
        assert_eq!(pool.total_kg(), 10.0);
    }

    #[test]
    fn oak_preset_stem_heaviest() {
        let oak = BiomassPool::oak();
        assert!(oak.stem_kg > oak.leaf_kg);
        assert!(oak.stem_kg > oak.root_kg);
        assert!(oak.stem_kg > oak.reproductive_kg);
    }

    #[test]
    fn grass_lighter_than_oak() {
        assert!(BiomassPool::grass().total_kg() < BiomassPool::oak().total_kg());
    }
}
