# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| 2.2.x   | Yes       |
| 2.1.x   | Yes       |
| 2.0.x   | Yes       |
| 1.0.x   | Yes       |
| < 1.0   | No        |

## Scope

Vanaspati is a computation library with no network access and no file I/O. A build with `VANASPATI_LOGGING` reads the environment variable `VANASPATI_LOG` and writes its events to standard error. Cyrius does not check memory accesses, so the suites also run with bounds checks and the fuzzer with poisoned memory. The primary security concerns are:

- **Denial of service** via malicious inputs causing excessive computation or memory use
- **Supply chain** — the standard library, and for the bridges badal, hisab, ushma and pravash at a tag each, vendored in `lib/` and locked by digest in `cyrius.lock`, the four by commit too
- **Numerical safety** — NaN/infinity propagation from edge-case inputs
- **Reads or writes out of bounds** reachable from public functions or from JSON (for example an ecosystem map with huge dimensions), and silently wrong results

## Reporting a Vulnerability

Please report security issues privately via GitHub Security Advisories:

1. Go to the [Security tab](https://github.com/MacCracken/vanaspati/security/advisories)
2. Click "Report a vulnerability"
3. Provide a description, reproduction steps, and impact assessment

You will receive a response within 7 days. Please do not open public issues for security vulnerabilities.
