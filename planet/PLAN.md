# Voxel planet benchmark — implementation plan

## Current throughput profile (supersedes the earlier plain-decoding handoff)

Native **MTP3 is now enabled**, with NVFP4 KV, vision and eight **57,344-token**
contexts (458,752 shared KV). DFlash remains unloaded. Eight 65,536-token MTP3
contexts exceeded the runtime allocation by 1.18 GiB.

On matched short requests, eight-agent output throughput improved from **516 to
879 tokens/s end to end** (+70%). Full-batch steady decode measured **998 tokens/s**;
a longer structured generation measured **1,194 tokens/s** over 22 full-batch
seconds. MTP1 reached 735 end-to-end tokens/s on the matched short requests.
The long MTP3 test used about 51k input tokens per request, all eight active, and
passed all retrieval checks. It measured 96.4 output tokens/s including cold
prefill; its shorter input prevents a direct comparison with the plain 64k test.

See [MTP throughput results](../results/planet/mtp-throughput/REPORT.md) for
methodology, acceptance, VRAM and limitations. The prior measurements below
remain historical evidence. A real 24-region browser-and-edit validation completed
in 35.62 seconds at **466 output tokens/s**, with all 24 regions reviewed and zero
request errors or invalid edits.


## Objective

A local Qwen 27B agent team collaboratively builds a voxel planet that can be rotated
and zoomed in a WebGL browser. Every agent can inspect an actual browser screenshot
of its work. Keep harness overhead small while providing substantial working context
for the team. Optimize eight concurrent agents on the RTX 5090, with plain decoding
and NVFP4 KV as the primary capacity profile.

## World and task decomposition

Use a cube-sphere task grid: 6 faces × N × N regions, independent of worker count.
A worker queue distributes comparable region tasks dynamically. Region area is only
approximately equal; report task and token balance rather than assuming equal work.
A region remains a stable artifact even when a fresh agent takes the next assignment.

The compiler supplies a solid sphere, common sea level and low-amplitude base relief.
Agents author bounded terrain recipes: mountains, basins, plateaus, craters and six
ground biomes. Features are owned by regions but evaluated in global coordinates with
smooth support across borders. This prevents geometric cracks without hiding agent
failures. The renderer draws actual cubic surface voxels; underlying volume is implicit.
Trees, structures, caves, arbitrary generated code and ground-level LOD are later work.

Pipeline: shared geographic brief → parallel regional construction → immutable world
snapshot → browser inspection and neighbor review → voxel compilation and publication.
The review receives compact neighbor recipes and geometric connection hints. A cited
connection must overlap a neighbor in the build snapshot when a feasible hint exists.
Measure spatial overlap again after all reviews: simultaneous changes can still break
connections. This deliberately distinguishes infrastructure guarantees from agent quality.
A future strict-contract arm can freeze shared anchors until both owners approve changes.

## Agent harness and browser

Use a small dedicated runner with native model tool calls and validation feedback.
During construction, expose `commit_region`. During visual review, first expose
`inspect_planet`, then `commit_region` after the image has actually been delivered.
Each turn reconstructs the brief, compact region/neighbors, latest feedback and latest
image; full transcripts stay on disk. This avoids replaying completed tasks and tool logs.
The browser uses persistent Chromium, WebGL2 with SwiftShader, and a 448×448 screenshot
focused on the assigned region. Software rendering avoids competing for inference VRAM.
Browser time remains part of end-to-end task timing. NInfer vision stays enabled.

Fresh context per task is the baseline. A bounded worker-note mode carries a short
agent-authored note between tasks. It is external memory, not full conversation
compaction. Long-lived agents with real compaction belong in a later controlled arm,
using identical task boundaries and explicit summary costs.

Harness overhead and available context are separate controls. Small routine tasks should
not be padded, and the server should still have enough KV for eight substantial contexts.

## Independent scale controls

| Axis | Control |
| --- | --- |
| Geometry | Radius in voxels, initially 24/40/64 |
| Total work | Face subdivisions: 1/2/3 → 6/24/54 regions |
| Parallelism | Worker count, independent of region count |
| Effort | Output tokens per turn and bounded turns per phase |
| Run limits | Reserved output-token budget and admission deadline |
| Memory policy | Fresh task context or bounded worker notes |
| Inference | Per-request context limit, aggregate KV, KV dtype, retained states |

Use the same seed, brief-generation prompt, tasks, tool schema and token caps for matched
comparisons. Save actual prompt/completion counts and retries. A wall deadline stops new
admissions; in-flight requests may finish later, and this overshoot must be visible.

## GPU capacity and performance experiments

The installed NInfer engine supports at most eight active lanes. Higher client concurrency
would add queueing. Test **32k context per agent first**, then **64k**, with 56k/48k fallback
sizes if the larger allocation fails. Shared KV must be sized for all eight: a 64k request
limit with a 64k shared pool is not eight agents with 64k each.

Primary profile: plain decoding, no DFlash/MTP/proposal-head residency, vision enabled,
1,024-token prefill chunks, no prefix/checkpoint retention, sufficient pending-request
timeout. Verify `speculative_backend=none` and draft window zero in the startup ledger.
The no-retention choice prevents optional long-prompt checkpoints from consuming active
state slots. Its cost is repeated prefill for long-lived conversations; report that tradeoff.
Compare INT8 and NVFP4 with the same execution profile. Keep the saved original command
for rollback. Leave the largest validated plain profile active when requested.

After each successful startup, send eight distinct long documents plus a real planet image.
Leave room for image expansion, instructions and a 1,024-token output. Check exact markers
at early/middle/late positions and retain generated continuations. Require server-reported
running concurrency of eight; report actual decode batch statistics. Allocation success
or overlapping HTTP requests alone is insufficient. This is a synthetic capacity smoke
test, not proof that a larger context improves agent quality.

For actual planet tasks, report completion time, validated regions/second, token throughput,
prompt sizes, per-worker work, browser inspections, retries, region coverage, biome variety
and final spatial links. Capture GPU memory/utilization at ~0.5s and server statistics at
1s for capacity tests. Single trials are pilots; use repeated seeds before claiming small
performance or accuracy differences. Preserve failed/interrupted experiments separately.

NInfer's NVFP4-G16 stores a D256 vector in 128 code bytes plus 16 scale bytes: 4.5 stored
bits/value. It already applies normalized Hadamard transforms to K and V. That is not the
full TurboQuant codec. KV compression does not compress weights, recurrent state, vision
workspace or all runtime buffers, so total memory does not halve.

## Implementation and validation

1. `world.py`: coordinates/neighbors, validated recipes, global fields, voxel compiler,
   connection hints and final spatial checks.
2. `run.py`: bounded native tool loop, immutable phase snapshots, worker queue, token/deadline
   accounting, archived requests and atomic progress/planet publication.
3. `browser.py` / `browser-tool.cjs`: persistent real WebGL capture and image feedback.
4. `web/`: dependency-free WebGL2 instanced cubes, orbit/zoom, terrain/region layers,
   landmark selection, progress and measured statistics.
5. `context_capacity.py`: saved-service handling, plain inference profiles, concurrent
   long-context probes, memory/engine evidence, optional deployment and showcase.
6. Tests: topology across cube faces, edit validation, deterministic unique voxels,
   budget handling, HTTP failures and corrected tool retries. Browser smoke checks real
   rendering and desktop/mobile controls. Inspect the published result visually.

The initial DFlash2 small-context sweep remains an explicit historical ablation. It is
not the chosen baseline for large-context agent capacity.

## Later tool evolution

Save versioned biome recipes, terrain brushes, validators and planning helpers. Let agents
propose tools, test them on held-out seeds, then freeze/hash a library for the next planet.
Compare scratch, frozen reuse and new tool development with separate development costs.
Keep failures and regressions. Reusing a planet recipe alone does not establish learning.

SoL-Pi is relevant to this later coding/tool-development phase: action fusion, stored
observations with recall handles, evidence reduction and context compaction. Aider's
relevance-ranked repository map is another useful pattern for the generated-tool codebase.
Keep world/tool contracts independent so those runners can be compared on the same tasks.
V1 uses the dedicated harness and does not claim to benchmark either framework.

References checked 2026-09-24/25:
- https://github.com/Neroued/ninfer/blob/master/include/ninfer/ops/kv_cache_append.h
- https://research.google/blog/turboquant-redefining-ai-efficiency-with-extreme-compression/
- https://github.com/NVlabs/SoL-Pi
- https://aider.chat/docs/repomap.html

## Measured V1 outcome

Eight 64k contexts fit with NVFP4 and plain decoding, including image input; eight-way
GPU decode and all retrieval receipts were verified. INT8 passed at eight 32k contexts
but did not allocate at 48k/56k/64k. The completed planet has 54 reviewed regions.
Endpoint retention passed follow-up reuse checks at 56k with GPU checkpoints and at
64k with host checkpoints. The tested 64k cached profiles reached seven active agents,
so the live handoff keeps prefix reuse disabled to preserve the verified eight-way profile.
This leaves long-conversation replay cost as explicit follow-up work. Full evidence and
rendering/quality limitations are in `results/planet/REPORT.md`.

## Implemented geography correction

The initial 54-region planet failed its visual brief: additive local elevations
produced mostly snow/rock with very little visible ocean. Version 2 adds:

1. A local-model planner emits an explicit three-continent spherical map.
2. Numerical plan validation checks ocean area and connected landmasses before work.
3. Each worker receives a sampled coastal/continental/ocean assignment.
4. The renderer blends bounded relief and preserves the signed continental mask.
5. Regional browser review checks the actual surface, without compulsory uplifts
   to satisfy a neighbor-reference score.
6. A global critic receives three whole-planet images and measured geography.
7. Targeted local repairs run against immutable snapshots, then receive new review.
8. Only complete, numerically passing and globally approved candidates replace
   the published planet. The initial artifact remains accessible as a baseline.

The fixed representation and acceptance gates are part of the benchmark contract;
the model authors the map parameters and local features. This improves enforceable
coordination but does not yet evaluate free-form continent topology or hydrology.
