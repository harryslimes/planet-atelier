# Replaceable geometry foundation

The recipe track remains the default. The **experimental workspace** offers three foundation modes:

| Mode | Implementation | Accounting |
|---|---|---|
| `provided` (workspace default) | Tested `foundation.py` supplied with PlanetBench | Local validation time |
| `agent` | Model implements the public interface before planning the planet | All requests, retries, tokens and time charged to the run |
| `inherited` | Exact `foundation.py` from a selected toolkit | Parent provenance and creation costs retained; validation rerun locally |

Choose the mode in the dashboard's experimental workspace settings, or use `--mode workspace --foundation provided|agent|inherited`. Inherited mode also requires `--library path/to/toolkit.json`. Older toolkits without a foundation cannot be used for this mode; they remain usable as source references for the other modes.

## Stable interface: `planetbench-foundation-1`

`foundation_contract.py` is the authoritative public specification and conformance suite. The foundation is injected as both `foundation` and `geom`, and can be imported as `foundation` by shared/base/worker modules.

- Coordinates have nominal planet radius **1.0**, with **y north**.
- Angles are **radians**. Longitude zero points along +x, increasing toward +z.
- `direction(p)`, `latlon(p)` and `angular_distance(p, latitude, longitude)` handle vectorized coordinates.
- `sphere`, `box` and `capsule` return signed distances in radius units: **positive inside, negative outside**.
- `union`, `intersection`, `subtract` use compatible signed-field arithmetic. Combined fields need not be exact Euclidean distances everywhere.
- `noise(p, seed)` is continuous, bounded [-1,1], deterministic, seeded and independent of batch size/order. The implementation is replaceable.
- `material_id(ctx, name)` retrieves stable host-assigned indices. Material creation stays in the existing host tool; names/colors remain model choices.
- Worker modules run in sorted ID order, taking and returning the incoming density/material arrays. Planet-specific helpers belong in `shared.py`.

The provided implementation contains no continent, biome, mountain, river or lava rules. Extensions may add helpers while preserving the interface. Foundation selection is fixed for the worker phase; arbitrary user code is not a security-enforced immutable module system.

## Validation and release

1. Load or generate the foundation in the isolated executor.
2. Run the same mathematical probes against all three implementations: distance units/sign, angular units, primitives, CSG, noise determinism/continuity/seed, empty inputs/origin and material lookup.
3. Build the model-authored base world. A simple binary/constant-field probe catches the observed occupancy-versus-distance mistake.
4. Render a coarse preview from four fixed directions covering the sphere. The model inspects the renders, measurements and base code before releasing work to parallel agents. Rejected bases can be repaired within the normal attempt/token/time budgets.
5. Proceed to worker generation and review only after release.

The mathematical suite is a compatibility check, not a formal proof or an adversarial hidden test. The base release decision is a model judgment and can be wrong. All failures and rejected revisions remain in the run record. The preview is coarse; small details are not required at this stage.

## Diagnosing ineffective modules

Workers can call `measure_module` with proposed code before committing. It compiles before/after workspace snapshots at radius 24 and returns added, removed and recoloured exposed voxels, plus material counts. Every accepted write also records these measurements; subsequent review requests include the latest result. Measurements appear in `module_measured` events and the final `module-effects.json`.

These count exposed voxels rather than camera-visible pixels. Small details can be missed at the diagnostic resolution, and large changes are not inherently better. This is diagnostic feedback, not a quality reward.

## Reproducibility

Runs record foundation mode, API version, implementation hash, origin and creation costs in `foundation.json`, the final artifact's `benchmark.foundation`, and exported `toolkit.json`. Foundation source is included in the toolkit. Inherited runs preserve the parent manifest and lineage; provided, agent-built and inherited results are distinct starting conditions and must be compared as such.

Changing the foundation contract, default implementation, model prompts or budgets changes the benchmark configuration. Freeze the complete source manifest for model comparisons.

## Initial validation (2026-09-25)

- 34 tests passed, including the provided contract, rejection of degree/radian and binary-distance errors, sandbox execution, measurable carving, exact-source inheritance and existing regression tests.
- Tailscale Chromium check confirmed recipes remain the default, the experimental foundation selector offers all three modes, and the agent selection reaches the launch payload without JavaScript errors.
- `results/planet/foundation-provided-smoke`: two-worker, radius-48, reasoning-disabled development run completed with the original four-continent prompt. The run exercised base rejection/repair/release, worker generation, module measurements, screenshots and final assessment. It produced 33,568 exposed voxels; visual fidelity remains weak (model self-assessment 2/5). This is integration evidence, not evidence that world quality is solved. The smoke run used assignment camera views; the release implementation now uses four fixed directions to avoid missing hemispheres when assignments share camera centers.
- `results/planet/foundation-agent-smoke`: the local model failed four foundation attempts with integer-overflow errors in generated noise hashing. Rejected before planet work; requests and costs preserved. No generated implementation was hand-repaired.
- `results/planet/foundation-inherited-smoke`: the completed provided-run toolkit was loaded and the identical foundation hash passed the contract again. This validates inheritance plumbing; it is not a successful agent-built-foundation result.
