# Architecture decision records

What was decided about vanaspati, and why. One decision a file, `NNN-title.md`; a number is never used again. A decision
that replaces another gets a file of its own, and the old one's status names it. Start from [template.md](template.md).

| | |
|---|---|
| [001](001-cyrius-port.md) | The port to Cyrius: Rust says which features, not which numbers |
| [002](002-one-error-limit.md) | One error limit, below 1 ulp, by 128-bit integer arithmetic |
| [003](003-accuracy-wins.md) | Where 1.0.1 and the accurate value differ, and what is kept as it was |
| [004](004-bridges.md) | The bridges: a bundle for each partner, and a core that needs none |
