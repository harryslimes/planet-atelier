# Detailed geography benchmark

The goal is added geographic structure at multiple scales, not a denser copy of the
v2 sphere. The default build targets about 450,000 exposed cubic voxels and 1,560
model-authored feature recipes (24 shared continental features plus 192 patches × 8).

## Three scales of work

1. The local planner chooses the global continent map and climate characters.
2. Three continental assignments define named ridges, valleys, headwaters, lakes,
   craters and escarpments. These become immutable shared reference geometry.
3. Eight concurrent workers process 192 smaller land/coast patches. Each gets a
   local coordinate frame, nine land/ocean samples, climate, allowed/required
   terrain kinds, and exact join coordinates for nearby shared features.

Edits are validated for scope, shape, variety and physical connection to referenced
features. Invalid proposals get compact tool feedback. Regional work is saved
immediately; full requests and responses are archived. Representative watershed,
inland and coastal patches receive actual close-up WebGL inspection and repair.
A final inspector sees all three continents and representative detailed views.

## Reusable tools

`detail_world.py` implements polyline ridges, valleys, escarpments, flat-topped mesas,
rimmed craters, dune ripples, bays, peninsulas, islands, beaches, inland lakes and
river headwaters. Terrain parameters use angular widths and planet-relative heights,
so the same recipe can be rendered at different resolutions. Local contributions
are bounded; the number of workers does not directly multiply world elevation.

Rivers use agent-selected headwaters. A priority-flood drainage tree connects them
to actual oceans. Shared channel cells use a common downstream grade; branches
merge. Estuary deposition creates small fans with distributary channels. Invalid
headwaters are recorded rather than silently relocated. This is constrained
procedural drainage, not a sediment/erosion or climate simulation.

## Compiler and viewer

The renderer samples a spherical terrain atlas into actual cubic surface voxels.
The compiler holds three XY occupancy slices, avoiding a full cubic volume in RAM.
A 64-radius overview is compiled from the same authored terrain; full resolution
is used when close. Full-detail cubes are grouped into spatial chunks and culled
against the view frustum and far side of the planet. The viewer offers terrain-kind
and landmark-name filters. Existing v1/v2 worlds remain compatible.

```bash
OPENBLAS_NUM_THREADS=1 .venv-convert/bin/python planet/run_detail.py \
  --output results/planet/my-detailed-world \
  --publish planet/web/worlds/planet-my-detail/planet.json \
  --workers 8 --subdivisions 8 --radius 205 --jobs 192 --atlas-rows 512 \
  --tokens 2200 --turns 4 --budget 1500000 --seconds 3600 --seed 617
```

Resolution (`radius`), geographic sampling (`atlas-rows`), authored work (`jobs`) and
inference budget are independent. More voxels alone do not request more features.
The current detail acceptance floor is 1,400 authored recipes, ten active terrain
kinds, three major landmasses, broad oceans, limited nonpolar snow and at least 12
successfully draining river branches. Full geometry and visual approval are required
before publication; failures remain reviewable artifacts.

## Benchmark attribution

The participating local models author the global map, shared continental features,
regional recipes and visual-review decisions. The harness supplies terrain kernels,
job allocation, validation, drainage routing, voxel compilation and the viewer.
Procedurally derived river branches and deltas are not independently authored edits.

Asterion is a development run: the external coding assistant changed terrain blending
and presentation after inspecting the first candidate, then resumed local-model review.
Do not treat it as an unaided, frozen-harness model score. For comparisons, freeze the
harness, tools, prompts, acceptance rules and budgets before runs; record external
interventions separately. Model-created tools should be a separate experimental track,
with their source, authoring cost and reuse lineage retained for subsequent planets.

## Automatic run performance reports

Each `run_detail.py` invocation writes `performance.json`, `PERFORMANCE.md`, and
`gpu-samples.jsonl`, including failed runs. Completed planets embed the report and
publish downloadable metrics beside the artifact. The viewer has a Run performance
section. Legacy metrics remain available for older planets.

Reports include end-to-end output throughput, throughput over the union of active
HTTP intervals, input/output counts, latency p50/p95, actual concurrent requests,
time at each concurrency, phase request spans, finish reasons, validation/review
counts, quality checks, and sampled GPU memory, utilization, power and temperature.
GPU sampling is once per second, best effort; unavailable telemetry is explicit.
Source hashes and CLI settings accompany each report. Request JSON files retain
individual timing and usage. Source hashes cover Python harness/tool files.

HTTP latency includes queueing, prefill, decode and transport. Active-request
throughput is not saturated decode speed. Non-streaming calls do not measure TTFT,
inter-token latency or speculative acceptance; those fields are null. Phase spans
cover their first-to-last requests, not exclusive CPU/browser timings. GPU memory
includes preallocated KV and all device processes; it is not incremental run memory.
Resumed invocations report their own timing separately from cumulative legacy totals.

## PlanetBench entry point

Run `python planet/planetbench.py` with the same arguments as `run_detail.py`.
Global planning defaults to a 4,096-token output budget, configurable with
`--plan-tokens`. The server context remains 57,344 tokens. The agent's brief is
preserved and passed to regional workers without a character-length rejection.
The title retains its existing UI limit; geometric validation is unchanged.
