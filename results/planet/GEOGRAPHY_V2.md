# Shared-geography planet v2

Published at http://localhost:8095/. The original snowy planet remains selectable as the baseline.

- Ocean area: 66.4%; major continents: 3.
- Nonpolar snow area: 0.0%; rock/snow as a fraction of land: 2.9%.
- 54/54 regions built and reviewed; 44,579 surface cubes; 156 regional recipes.
- 231 requests and 46,325 output tokens across the original attempt and explicit continuations; 393.5s summed active-run time, excluding editing pauses and final compilation. 117.7 output tok/s on that basis.
- Eight local MTP3 workers, 56k context ceiling, NVFP4 KV and vision. No DFlash. Actual prompts remained small (maximum 4,980 tokens in this run).
- Final inspector approved after three whole-planet WebGL views; all five numerical checks passed. Twelve Python tests and desktop/mobile WebGL smoke passed; zero browser JS/WebGL errors.

## What changed

The local model authors three explicit continent centers, angular widths, stretch and rotations. Regions receive local land/ocean samples and continent character. Heightfields preserve the shared coastline, normalize by actual feature shape weight and limit relief. Local biome patches use bounded cores, preserving continental climate. Coverage is measured using a cosine-weighted spherical grid, not voxel counts.

## Repair history and limitations

The first candidate was withheld despite passing the initial ocean/landmass checks: local biome patches erased the desert character, and plateau blending still exaggerated elevation. Subsequent candidates and all reviews are retained in `geography-v2`, `geography-v2-repair`, `geography-v2-final`, and `geography-v2-approved`. The corrected renderer uses actual shape weights and bounded biome cores. A new character-coverage check requires each continent to retain at least 15% of its named biome.

The visual critic then repeatedly requested elimination of small valid mountain patches, influenced by contradictory regional notes. The final review uses the global brief, measured geography and region locations; it explicitly permits the localized mountains requested by the brief. Its approval is saved in `geography-v2-release/global-0/review.json`. No numerical gate was relaxed. The accepted artifact is `geography-v2-release/planet.json`.

The representation still limits continents to irregular elliptical forms, and oceans hide authored seabed relief. This is an improved constrained collaboration benchmark, not unrestricted terrain modeling or a proof of artistic quality.

## Five additional worlds

The supervised `planet-build-queue.service` processes five distinct briefs sequentially, using eight local workers per planet. The viewer reads live status from [the gallery manifest](../../../planet/web/worlds/index.json). Only accepted worlds become selectable. Each has its own logs and artifacts; two attempts are permitted. Machine and WSL session must remain running.

- Amber Reaches — desert, forest and grassland.
- Jade Expanse — green forest, grassland and wetlands.
- Ember Shores — volcanic ground, forest and desert.
- Boreal Drift — northern tundra and temperate continents.
- Solstice Blue — contrasting tilted landmasses.

## Screenshots

[Whole viewer](viewer-terrain.png) · [Mobile](viewer-mobile.png) · [Final global views](geography-v2-release/global-0/)

### Queue startup verification

The initial systemd preflight revealed an absent Node executable in the service
PATH and out-of-range but physically equivalent planner longitudes. Preflight
artifacts are preserved under `queue-preflight/`. The browser now supports an
explicit `PLANET_NODE`, supplied by the supervised queue; longitude values are
canonicalized modulo 360 before validation. After restart, Amber Reaches built
all 54 regions and entered real browser review with no request errors. The
mobile gallery, archived v2 planet and original baseline were tested over the
Tailscale URL with zero JavaScript/WebGL errors. Live completion counts remain
in the manifest rather than this static report.
