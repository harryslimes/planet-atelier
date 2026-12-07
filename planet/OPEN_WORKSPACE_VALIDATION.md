# Open workspace validation — 2026-09-25

Implementation and protocol: [OPEN_WORKSPACE.md](OPEN_WORKSPACE.md).

## Verification

- 29 Python tests passed, including real Bubblewrap compilation, filesystem/network isolation, execution-envelope rejection, arbitrary material validation, optional constraints, native tool-result IDs, large toolkit pagination and shared repair rollback/commit.
- Chromium reached the dashboard over Tailscale, reconciled total output tokens with nine agent rows (eight workers plus coordinator), loaded a version-4 generated planet with WebGL error 0, and downloaded quality/toolkit/performance JSON successfully. No browser JavaScript errors.
- The successful development run exercised concurrent local-model code generation, peer-code reads, dynamic material creation, real WebGL inspections, worker revisions, full compilation and final visual assessment. No generated geometry was edited by the developer assistant.
- Shared coordinator repair was separately exercised against a copy of that workspace, using the original prompt, generated sources and final screenshots. The local model returned a repair; combined-source sandbox validation and four browser captures succeeded. The original benchmark artifact was preserved. This diagnostic is not a fresh benchmark score.

## Development runs retained

These runs used a changing harness and are not comparable model benchmark trials. All used the original brief `Quad-continent, lava, desert, jungle, artic tundra.`.

| Run ID suffix (2026-09-25) | Outcome |
|---|---|
| 104922-a35e56 | Planner camera metadata rejected a zero vector; whole-world camera assignments now accepted |
| 105133-95cd48 | Invalid generated density / coordinates |
| 105326-b0f1e8 | Invalid generated density despite clarified coordinate units |
| 105615-e8d452 | Reasoning exhausted the then-12,000-token planner response cap |
| 110306-40dcf8 | Reasoning/code exceeded then-32,768-token response cap; redundant retry stopped and archived |
| 110921-d83185 | Worker peer-read loop exposed missing native tool results; protocol fixed |
| 111200-b2ec90 | Complete, technically valid; poor visual prompt fidelity retained and reported |
| 112125-f0b74b | Generated NumPy broadcasting error persisted through four planning attempts; failed run retained |

The last three tests explicitly disabled reasoning. The interface defaults to reasoning enabled and exposes separate planner/worker response caps (45,056/32,768), total output budget and time budget. Reasoning and non-reasoning trials must be labeled separately.

## Complete development run

`results/planet/dashboard/planet-20260925-111200-b2ec90`

- 439,549 exposed voxels; eight generated modules.
- 34 successful inference requests, 43,125 completion tokens, peak eight concurrent requests.
- 275.34 seconds total; 156.62 output tokens/second over total wall time.
- 419.12 output tokens/second over the union of active HTTP request intervals. This includes queueing/prefill/transport and is **not pure decode throughput**.
- Final self-assessment scored prompt fidelity 1/5. Inspection confirmed mostly ocean/clouds with requested land features largely absent. Execution validity does not establish creative success.

Reports, generated source toolkit and WebGL world are served under `/worlds/planet-20260925-111200-b2ec90/` and `/?world=planet-20260925-111200-b2ec90`.

Shared-repair diagnostic: `results/planet/open-shared-repair-validation/`, with separate inference costs, source revisions, provenance and screenshots.

## Remaining limits

The code workspace is more demanding than the historical fixed recipes. Current model runs can produce invalid code or visually weak output; those are retained outcomes rather than repaired manually. Quality is a model self-assessment, not an independent score. GPU/device and request timing limitations are published in each performance report. Renderer and execution resource limits are documented in the protocol.
