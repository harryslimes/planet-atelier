# Asterion — detailed geography development run

Published: http://127.0.0.1:8095/?world=planet-asterion (also the default).

## Result

- 484,714 exposed cubic voxels, versus 44,579 in the v2 baseline (10.87×).
- 1,560 model-authored feature recipes, versus 156 (10×): 24 shared continental features and eight features in each of 192 regional patches.
- Twelve terrain kinds; 65.65% ocean; three major continents; no nonpolar snow.
- 91 derived river branches from 36 authored river systems, all reaching ocean and graded downhill. 79 share channel cells; 86 derived estuary fans.
- Geography checks pass; the final local-model visual inspector approved publication.

## Local model work

Eight concurrent Qwen3.8-27B requests, MTP3, NVFP4 KV, with 57,344-token context capacity per request. Largest actual prompt: 4,562 tokens.
415 requests, 228,709 output tokens, 701,852 input tokens; 323.24 seconds of active build/continuation time gives 707.56 aggregate output tokens/s. This includes build and review overhead, not just saturated decode; external development time is excluded.
54 local browser inspections across the initial build and continuation. 109 invalid proposals were rejected and retried; no inference request errors.

## Attribution and reproducibility

Models authored the continent map, shared features, regional terrain recipes and review decisions. The harness supplied assignment geometry, validators, terrain kernels, drainage routing, voxel compilation and rendering. River branches and estuary fans are procedural products of agent-selected sources, not separately authored model features.

This is a development run, not a frozen-harness benchmark score. After inspecting the initial candidate, the external coding assistant adjusted relief blending to preserve small craters/dunes, improved lighting and navigation, and resumed local-model inspection. The initial run is retained in ../detail-v3; the continuation and final artifacts are here. Full request archives and world recipes are retained. Future model comparisons should freeze these tools and budgets and separately account for external interventions and any model-created tool lineage.

Geometry SHA-256: `44f5a40b99790da885a64a4ccb4e7a3d2ca0ff0973c8d39853d2777f8eab4fe0`.

## Verification and limits

All 16 Python tests pass. Playwright checked overview, river/crater/island navigation, full-detail selection, reset and mobile layout; no JavaScript or WebGL errors. The coding assistant inspected the final crater and mobile screenshots.

Overview draws 45,758 voxels; tested close-ups draw 57,801–74,371 of 484,714 using region culling. Software Chromium/SwiftShader measured median frame times of 300 ms overview and 350 ms detail. These are software-renderer results, not a hardware browser performance claim. Browser measurements and screenshots are alongside this report.

The active-feature audit measures sampled footprint coverage, not guaranteed independent visual prominence for every overlapping feature. Drainage uses a priority-flood atlas rather than physical erosion; island counts depend on geographic sampling resolution. Surface voxels are exposed cubes, not total solid interior volume. Numeric gates and model visual approval do not establish aesthetic quality on their own.
