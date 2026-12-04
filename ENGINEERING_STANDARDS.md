# Engineering Standards

Status: proposed baseline, not an approved platform specification.

- Define observable acceptance criteria for each component before implementation.
- Keep requirements, implementation, tests, and documentation in the canonical component folder (01–80) or standalone project repository (81–83).
- Select tools based on the problem, evidence, maintenance burden, and operating cost.
- Validate correctness, failure recovery, and performance where relevant; record commands, environments, inputs, and actual results.
- Distinguish real, synthetic, and simulated data. Document data provenance and licensing.
- Preserve reproducibility with versioned dependencies, data assumptions, and experiment configuration.
- Record limitations and uncertainties; never invent completed work, benchmarks, or research evidence.
- Document interface changes and their effect on consumers.

Component-specific test requirements, CI, formatting, packaging, and release policies remain undecided.
