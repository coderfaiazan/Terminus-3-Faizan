Held-out inputs live here — shipped only inside the verifier image (tests/Dockerfile
COPYs the whole tests/ tree), never in environment/. The test suite swaps them in at
grade time and asserts results that differ from the bundled goldens, which is what
defeats hardcoded outputs. Replace this README with the actual input file(s), e.g.
`input.ndjson`.
