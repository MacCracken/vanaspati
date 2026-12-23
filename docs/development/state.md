# State

What changes from release to release. How to work here is in [CLAUDE.md](../../CLAUDE.md).

- **Version**: 2.1.0. The first in Cyrius was 2.0.0, and the last of the Rust crate 1.0.1.
- **Toolchain**: Cyrius 6.7.24.
- **Source**: 32 modules in `src/` and 3 bridges, the bundles in `dist/`. `rust-old/` is 1.0.1, frozen, to read.
- **Checks**: `scripts/gates.sh` passes. 43 suites with 54,682 assertions on each of x86_64, aarch64 (qemu) and Windows
  (wine), with equal output. 67,230 golden answers and 112,030 in the sweep: none misses the limit. All 334 public
  functions and `VanaspatiNum`'s four operators are executed; the coverage tool does not count the private ones.
- **Not checked**: aarch64 and Windows on hardware of their own.
- **Open**: no choice in [the conflict register](conflicts.md). The sources still to be read, and the better models, are
  on [the roadmap](roadmap.md).
