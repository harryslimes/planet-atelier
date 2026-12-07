# PlanetBench: open agent workspace

The default dashboard/CLI track is **recipes**, the established planet builder. The open code workspace is **experimental**, selected explicitly with `--mode workspace` or in the dashboard. It can fail or produce visually weak planets. Results from the two tracks are not directly equivalent.

See [the replaceable foundation interface](FOUNDATION.md) for provided, agent-built and inherited mathematical foundations and the pre-worker validation checkpoint.

## What the harness supplies

- Normalized 3D coordinates, a cubic voxel renderer, integer material indices and RGB/emission material properties.
- An isolated Python/NumPy execution environment and compilation into exposed cubic voxels.
- Native model tools to propose a workspace, write a generator, repair global base/helpers, define new materials, read published peer modules and request WebGL inspection. Native tool results are returned to the model; shared task state survives compact request contexts.
- Optional sphere/box/capsule and boolean density arithmetic, plus a shared plan/helper module, parallel assignments, actual WebGL screenshots, a review opportunity and archived revisions.
- Token/time accounting, source manifests, validity checks and a separate quality self-assessment.

The model supplies the planet: global density/material functions, shared geometry helpers, palette, assignments, local generators and repairs. There is no built-in lava, mountain, river, climate or continent generator in this track.

## Removed design restrictions

| Historical restriction | Open workspace |
|---|---|
| Exactly three continents | Model chooses from the prompt; optional count constraint |
| 60–70% ocean | Model chooses; optional percentage/tolerance |
| Fixed biome/material names and colors | Model-authored palette, including emission |
| Fixed list of terrain tools | Arbitrary Python/NumPy geometry functions |
| Eight features per region; 1,560 per planet | No required feature count |
| 192 regional tasks | Planner chooses assignments within the explicit task budget |
| Fixed polar snow and elevation styles | No such rules |
| Sphere heightfield only | Arbitrary solids, carving and separate structures inside the execution envelope |
| Numeric geography checks imply success | Execution validity, constraint results and quality reported separately |

## Resource and representation limits

The renderer still displays static, opaque cubic voxels; it is not an animation, transparency or physical-fluid engine. Material emission supplies unlit color, not dynamic light transport. There is a finite execution cube (default ±1.3 planet radii, configurable up to ±2), output limit of two million exposed voxels, 128 palette entries, 100,000 characters per source file, generator memory/CPU/time limits and model context capacity. These are published execution limits, not aesthetic prescriptions. The target voxel count is a resolution estimate; custom geometry changes the actual surface count.

Generator coordinates use nominal planet radius **1.0**. Voxel resolution is distinct. `base(p, ctx)` returns density/material arrays; each worker's `apply(p, density, material, ctx)` can modify them. Positive density is solid; zero/negative is empty. Helpers can be defined within the generator modules. Modules execute in stable ID order. Code must be vectorized and deterministic across coordinate chunks/resolutions.

Bubblewrap isolates filesystem, PID and network namespaces. Only runtime libraries and read-only workspace sources are mounted; a temporary output directory is writable. No model, credentials, GPU devices or other project files are mounted. Outputs are loaded without pickle and validated independently on the host.

## Benchmark protocol

For comparisons, freeze the harness/source manifest, original prompt, constraints, seed set, model/inference configuration and all resource budgets. Run repeated seeds and report failures as well as successes. Do not adjust prompts or code per model after seeing results without labeling a development intervention.

A useful comparison reports:

1. Execution validity and explicit constraint satisfaction.
2. Prompt fidelity, coherence, meaningful detail across zoom levels, visual variety and visible defects.
3. Token/time cost, request concurrency/latency, generator execution wall time and inference/device measurements.
4. Viewer cost and geometry size, as costs rather than quality rewards.

The bundled quality report is **the building model's self-assessment**, with screenshot evidence and limitations. It is not an independent or ground-truth benchmark score. Human/blinded external evaluation is needed for defensible model rankings. Valid but weak worlds are retained; the harness does not demand a high aesthetic score to publish them. No reward is assigned for code length, named feature count or voxel count alone.

Raw requests, events, plans, generator modules, revisions, preview/final screenshots, final artifacts and performance reports are retained. Source hashes include the Python harness, renderer and browser scripts. Output budgets reserve in-flight capacity and refund unused completion capacity when token usage is known.

## Tool reuse

Completed runs export `toolkit.json`, containing model-authored sources, hashes, origin, model and creation metrics. The dashboard lets a subsequent run start from a prior toolkit, or the CLI accepts `--library path/to/toolkit.json`. This provides source references to the planner; agents decide what to adapt. Libraries are indexed by name, hash and length; the planner can request source pages (up to 12,000 characters each, with 16 reads by default, configurable with `--library-reads`). There is no 40k-character toolkit import cutoff. Only the latest source page is retained in the next request to keep context bounded; the model chooses what to read/adapt. Reads consume the normal run token/time budgets. Fresh-start and tool-assisted runs are labeled separately; do not compare them as equal starting conditions. Creation cost and lineage remain in the inherited/exported manifests.

## Launch

```sh
OPENBLAS_NUM_THREADS=1 .venv-convert/bin/python planet/planetbench.py \
  --mode workspace --output results/planet/my-open-run \
  --workers 8 --radius 167 --budget 300000 --seconds 1800 \
  --design 'Your planet brief' --constraints '{}'
```

Optional constraints example: `--constraints '{"continents":4,"ocean_percent":50,"ocean_tolerance":5}'`.
Optional limits include `--max-tasks`, `--extent`, `--plan-tokens`, `--tokens`, `--turns`, `--review-rounds`, `--library-reads` and `--generator-timeout`.
The model and endpoint can be changed with `--model` and `--endpoint` using the existing compatible inference API.

The live task globe is a bookkeeping diagram. Generator assignments can span the whole planet; their displayed task tiles are not spatial write restrictions.

## Response budgets and measurement limits

Reasoning is an explicit per-run setting. Default open-workspace response caps are
45,056 planner tokens and 32,768 worker tokens, including reasoning; these are
separate from the total run output budget. The dashboard exposes both. The local
server currently supplies a 57,344-token context window. A model can exhaust a
response allowance before calling a tool; those failures remain in the record.
Reasoning and non-reasoning results are different benchmark configurations.

Geographic measurements use model-declared ocean material tags and a spherical
projection, so they are not an independent semantic judge. Palette size and module
camera-bookmark counts exist for viewer compatibility; neither is a complexity score.
Quality reports can be unavailable (for example, if evaluation runs out of budget)
while valid geometry is still retained and published. The final assessment uses the
actual compiled planet at overview and close-up camera distances.

When visual evaluation requests repairs, the coordinator can revise the shared base/helpers before workers revise their modules. Combined sources are sandbox-validated before commitment, and both previous and replacement shared sources are archived. Repairs count toward the same resource budgets; a failed repair does not overwrite working shared code.
