# State

What changes from release to release. How to work here is in [CLAUDE.md](../../CLAUDE.md).

- **Version**: `VERSION` says 1.0.1, the Rust crate's. The port is in the changelog under Unreleased; its version is
  the maintainer's to choose.
- **Toolchain**: Cyrius 6.7.24.
- **Source**: 31 modules in `src/`, the bundle `dist/vanaspati.cyr`. `rust-old/` is 1.0.1, frozen, to read.
- **Checks**: `scripts/gates.sh` passes. 33 suites with 5,959 assertions on each of x86_64, aarch64 (qemu) and Windows
  (wine), with equal output. 60,030 golden answers and 100,030 in the sweep: none misses the limit. All 330 functions are
  executed.
- **Not checked**: aarch64 and Windows on hardware of their own.
- **Open**: the choices in [the conflict register](conflicts.md), section 3, and the sources still to be read on
  [the roadmap](roadmap.md).
