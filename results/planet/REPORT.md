# Planet Atelier — first implementation

## Latest detailed planet

[Asterion v3 results](detail-v3-final/REPORT.md): 484,714 exposed voxels and 1,560 agent-authored terrain recipes. Published as the default; all five earlier additional planets are ready in the gallery.

## Earlier planet and overnight queue

The shared-geography replacement is published with 66.4% ocean and three continents. See [v2 results and repair history](GEOGRAPHY_V2.md). Five additional worlds are queued in the viewer’s Explore worlds selector.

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

See [MTP throughput results](mtp-throughput/REPORT.md) for
methodology, acceptance, VRAM and limitations. The prior measurements below
remain historical evidence. A real 24-region browser-and-edit validation completed
in 35.62 seconds at **466 output tokens/s**, with all 24 regions reviewed and zero
request errors or invalid edits.


The viewer is running at http://localhost:8095. The implementation is in `planet/`,
with architecture and reproduction instructions in `planet/PLAN.md` and `planet/README.md`.

## Completed planet

The published artifact is `showcase-final/planet.json`: **Terra Voxel: A Rocky World**.
It has 54 built and visually reviewed regions, 194 terrain recipes, 67,864 visible cubic
voxels and five agent-selected biomes. Eight local Swift 1.5 Qwen 27B workers built it.
They used actual Chromium WebGL screenshots through a native model tool.

The run used 37,723 completion tokens and 400,460 prompt tokens across 166 requests.
Mean prompt length was 2,412 tokens, maximum 3,204; this is harness/task context usage,
not the server's available context limit. Summed active workflow time was 254.5 seconds,
excluding the pause between the original run and its continuation and final voxel export.

The initial 120,000 reserved-output-token cap stopped the last three review commits.
`showcase-final` is an explicit continuation of `plain-active8/showcase`, with 4,500
additional reserved output tokens. All 54 reviews then completed. Original stop events
remain preserved; there were no invalid edits or transport/inference errors. Default
budgets for future 54-region runs were raised to 200,000.

Fifty-eight of 59 cited neighbor links pass the final angular-overlap proxy. Shared global
fields prevent geometry cracks; the link proxy does not establish semantic/artistic quality.
The output is heavily mountainous: 75.2% of surface voxels are snow, 10.2% rock and only
1.7% ocean. It does not realize the brief's intended broad oceans. This is a visible quality
limitation of the agents/terrain recipe combination, retained rather than silently repainted.

## Capacity results

See [the matched plain-decoding capacity report](plain-active8/REPORT.md).

- NVFP4: eight active 64k contexts, with 63,708–63,886 actual input tokens per agent,
  512k aggregate GPU KV, eight-way measured decode and all eight retrieval checks passed.
  Peak sampled GPU memory: 32,048 MiB.
- INT8: eight active 32k contexts passed. 48k, 56k and 64k allocations did not start.
- No DFlash/MTP model or proposal head is loaded in these plain profiles. Vision is enabled.
- A single retrieval cohort is a smoke test, not a general quantization-quality evaluation.

The earlier [DFlash2 small-task sweep](visual-sweep/REPORT.md) is a separate historical
throughput ablation. It is not the selected baseline for large-context capacity.

## Conversation reuse

The root-only 64k profile proves eight-way capacity, but repeats prefill across turns.
The [56k GPU-checkpoint experiment](endpoint-eight/REPORT.md) demonstrated eight-way decode
and all eight follow-ups reused about 56k tokens, finishing in 2.43 seconds. Two initial
receipts had one incorrect hexadecimal character each; follow-up receipts were all correct.

The [64k host-checkpoint experiment](endpoint-host/REPORT.md) passed all initial and follow-up
retrieval checks, with follow-ups finishing in 3.77 seconds. Its sampled peak running count
was seven, so it was not accepted as the final eight-active-agent reuse configuration.
The [final targeted reuse probe](endpoint-final/REPORT.md) added one spare GPU state
slot and a 512-token warm continuation. All eight cold and warm retrieval checks passed;
all follow-ups reused over 64k tokens. However, measured active count and sustained
average decode batch still peaked at seven. That profile was not deployed.

## Final handoff

The live inference service is the verified **plain NVFP4, eight-lane, 65,536 context
per request / 524,288 shared GPU KV** profile from `plain-active8/deployed.json`.
Vision is enabled, speculative decoding is disabled, and prefix reuse is disabled.
Repeated long histories therefore incur prefill again. This is a material limitation,
not a claim that eight cached long-lived agents have been fully optimized.

The original pre-benchmark DFlash2/C2/192k configuration is saved in
`plain-active8/original-service.json`; the latest restored live-profile verification is
in `endpoint-final/restored.json`. Both inference and viewer services are transient
for this WSL session. Persistent launchers were not modified.

## Verification

Seven Python tests passed: cube-face topology, ownership/data validation, deterministic
voxel generation, budget reservations, tool correction and failed HTTP requests. Browser
smoke passed with zero JavaScript or WebGL errors, including orbit/zoom, region selection,
and desktop/mobile views. Screenshots are retained as `viewer-*.png` in this directory.
