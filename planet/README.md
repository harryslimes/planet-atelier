# Planet Atelier

[Open agent workspace](OPEN_WORKSPACE.md) is the default benchmark track. Models author their own generators and materials; legacy recipes remain a separate option.

[Live build dashboard and launch controls](LIVE_DASHBOARD.md) · open `/build.html` on the planet server.

For the larger planet with shared ridges, drainage and local landforms, see [Detailed geography v3](DETAIL_V3.md).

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


A local Qwen agent team, real browser vision tools, and an interactive cubic voxel planet.
See the [measured results](../results/planet/REPORT.md) and [implementation plan](PLAN.md) for architecture and experiment boundaries.

Open **http://localhost:8095**. Drag to orbit, scroll/pinch to zoom, switch Terrain/Regions,
or select a landmark. Keyboard arrows rotate the focused canvas. The viewer polls new
planet exports and build progress.

## Build another planet

The model server must support OpenAI chat completions, function calls and image input.
Defaults use the installed Swift 1.5 Qwen 27B alias on port 8080.

```sh
.venv-convert/bin/python planet/run.py \
  --output results/planet/my-run --publish planet/web/planet.json \
  --workers 8 --subdivisions 3 --radius 64 \
  --tokens 750 --turns 4 --budget 200000 --seconds 1200
```

Use a new output directory. Subdivisions 1/2/3 produce 6/24/54 regions independently of
worker count. Radius controls voxel resolution independently of inference work. The
harness supports up to 64 workers, but this NInfer version has **eight inference lanes**.
More HTTP clients would queue. Per-request context and aggregate KV capacity are separate
server settings: eight 64k agents require up to 512k shared KV.

`--lifetime fresh` starts fresh task contexts. `--lifetime summary` carries only the last
accepted worker note. `--no-review` and `--no-visual` are explicit ablations. Visual review
is enabled by default and requires the viewer plus NInfer vision. Each agent calls
`inspect_planet`, receives a 448×448 Chromium/WebGL screenshot, then submits its review.
A persistent SwiftShader browser keeps screenshot rendering off the inference GPU.

The active context contains the brief, compact region/neighbors, latest feedback and
latest image. Full history stays in request/event archives. This bounds harness overhead
without limiting the server's available working context. The output budget reserves the
whole request cap before launch; unused tokens are not refunded. Actual input/output
usage is reported. Deadlines stop new admissions; in-flight calls may finish afterwards.
Incomplete construction or review is published as `partial`.

## GPU capacity

The primary capacity launcher uses **plain decoding**, with no DFlash/MTP/proposal-head
residency. Vision remains enabled. It verifies the startup ledger and sends eight long
requests with real images and exact early/middle/late retrieval checks. Server scheduler
and decode-batch measurements establish real concurrency.

```sh
.venv-convert/bin/python planet/context_capacity.py \
  --output results/planet/my-capacity-test \
  --contexts 32768 65536 57344 49152 --dtypes nvfp4 int8 \
  --leave-best --showcase
```

It tests 32k first, then 64k, using 56k/48k fallback sizes on allocation failure. Shared KV
is eight times the context limit. The plain profile uses 1,024-token prefill chunks and a
300-second queue allowance for long prompts. Without `--leave-best` it restores the saved
service. With that flag it leaves the largest profile that passes all eight retrieval
checks and demonstrates eight active requests. `--showcase` publishes a 54-region planet.

By default the capacity probe disables prefix/checkpoint retention to prevent optional
long-prompt anchors from consuming active state slots. This increases repeated prefill
cost for long conversations. To test conversation endpoint reuse separately:

```sh
.venv-convert/bin/python planet/context_capacity.py \
  --output results/planet/my-endpoint-test --contexts 57344 --dtypes nvfp4 \
  --endpoint-cache --device-checkpoints 8 --leave-best
```

Endpoint mode keeps eight private conversation endpoints, zero shared prefixes, zero long
anchors and a configurable checkpoint pool. `--device-checkpoints 8` supplies eight
extra GPU state slots; `--host-checkpoints 8` tests host state storage instead. The
zero-extra-state endpoint experiment only reached four active requests and is not a
valid eight-agent profile. It adds an eight-request follow-up wave and
only deploys if every follow-up passes and reuses more than 80% of the context limit.
The old service command/environment/resource properties remain in `original-service.json`.
Do not overlap service-switching experiments with other inference runs or engine builds.

```sh
.venv-convert/bin/python planet/summarize_capacity.py results/planet/plain-active8
```

Reports retain actual prompt counts, output counts, errors, sampled VRAM, exact requests,
responses, images, startup memory ledgers and server logs. Capacity/retrieval smoke tests
are separate from creative planet quality. Single trials do not establish broad model
quality or small performance differences. The older `experiment.py` / `visual-sweep`
results are a historical DFlash2 small-task throughput ablation.

## Viewer and dependencies

The current session uses transient user service `planet-atelier-web.service`. It lasts
until stopped or WSL shuts down. Inspect with `systemctl --user status planet-atelier-web`.
To start a local viewer manually:

```sh
python3 -m http.server 8095 --bind 127.0.0.1 --directory planet/web
```

Python needs NumPy only for geometry compilation; the existing `.venv-convert` has it.
The browser tool uses this machine's cached Playwright and Chromium. Set
`PLANET_PLAYWRIGHT` to a Playwright module path and `PLANET_CHROMIUM` to a Chromium
executable on another machine. The interactive viewer has no external JS dependencies.

An explicitly labeled offline fixture is available with `run.py --demo --output NEW_DIR
--publish planet/web/planet.json`.

## What the agents build

Agents author terrain recipes and biome ground colors, inspect neighbors, receive
validation feedback and revise their own work. The compiler supplies a solid sphere,
small base relief, shared sea level and terrain material rules. It exports visible cubic
surface voxels; the underlying solid is implicit. There are no trees, buildings or caves
in V1, and agents do not execute arbitrary generated code.

Smooth world-space features prevent geometric cracks. Final spatial-link metrics check
whether cited same-biome features overlap across neighbors; they do not establish artistic
quality. Simultaneous reviews can move previously connected features, and the score reveals
that. Inspect the planet and retained notes alongside throughput.

## Verification

```sh
.venv-convert/bin/python -m unittest discover -s planet/tests -v
node --check planet/web/app.js
node planet/browser-smoke.cjs
```

HTTP tests need localhost sockets. Browser smoke checks WebGL initialization, geometry,
controls and desktop/mobile screenshots using this machine's cached browser paths.

If an explicit run budget ends before all reviews finish, preserve that run and use
`finish_review.py SOURCE_RUN --output NEW_RUN --budget 12000` for a separately logged,
bounded continuation. Its metrics disclose the initial stop and additional work.

Current handoff: eight 64k requests, 512k shared NVFP4 KV, vision enabled, no draft model,
and prefix reuse disabled. This is a transient service for the current WSL session;
persistent launchers were not changed. Cached conversation configurations are recorded
as experiments, not silently substituted for the verified eight-active-agent profile.

### Token throughput

Run the streaming throughput probe (temporarily restarts the inference service to
compare prefill chunks; restores the original unless a validated improvement wins):

```bash
.venv-convert/bin/python planet/throughput.py --output results/planet/my-throughput
.venv-convert/bin/python planet/summarize_throughput.py results/planet/my-throughput
```

This preserves eight 64k slots, vision, NVFP4 KV and plain decoding. It measures
1/4/8 concurrent short requests and repeats eight nearly full-context requests.
The report separates aggregate end-to-end output tokens/s, steady full-batch decode
speed, time to first token, and per-agent speed. Raw streaming results, server
counters, audit checks and GPU memory samples are retained. The probe uses the
saved `plain-active8/nvfp4-65536` requests as its reproducible fixture.

For the current MTP service, use:

```bash
.venv-convert/bin/python planet/mtp_throughput.py results/planet/my-mtp-throughput
.venv-convert/bin/python planet/summarize_mtp.py results/planet/my-mtp-throughput
```

This tests MTP3 capacity, matched short requests, sustained generation, long
requests, and MTP1. It retains MTP3 after successful eight-agent long-context
validation; otherwise it restores the saved service. The plain-decoding probe
above requires a plain server and rejects an active speculative backend.

## Shared-geography benchmark (v2)

```bash
.venv-convert/bin/python planet/run_geography.py \
  --output results/planet/my-geography-world \
  --workers 8 --subdivisions 3 --radius 64 --tokens 750 \
  --budget 240000 --seconds 1200 --seed 43 \
  --publish planet/web/planet.json
```

The planner returns three explicit continent centers, angular widths, stretch and
rotation. The harness measures this proposed geography before accepting it; it
never substitutes a canned map after a failed proposal. Regional workers receive
nine local land/ocean samples and a geographic role. Their continuous features
blend with bounded relief and cannot erase the shared coastline. This makes region
count independent of cumulative uplift.

After local browser review, a global agent examines three WebGL views alongside
area-weighted measurements. It may send targeted repairs to up to eight regions;
two repair passes are available, each followed by a fresh global inspection.
Publication requires every region built and reviewed, explicit global approval,
60–70% ocean area, exactly three major landmasses, <=5% nonpolar snow area and
<=35% rock/snow among land samples, and at least 15% of each continent showing
its planned character biome. Failing candidates remain in their run directory.

Area metrics use a 120×240 spherical grid weighted by cosine latitude. Major
landmasses are four-connected components exceeding 1.5% of the sphere, with wrapped
longitude. The separate voxel count is a rendering measure, not a surface-area
estimate. These gates check basic geography; they do not prove artistic quality.
The continent outline representation is deliberately limited to irregular ellipses;
seabed relief is hidden by the opaque ocean surface, and islands/rivers are not yet
independent authored primitives.

The original published planet is preserved in `planet/web/baseline.json` and
accessible via the viewer's **View original planet** link. Full requests, plan
proposals, regional commits, before/after snapshots, screenshots, global reviews,
repairs and token accounting remain in the run directory.


### Background world queue

`planet/batch.py --manifest planet/web/worlds/index.json` processes queued entries
one at a time with eight local workers each. It gives each world an explicit design
brief and seed-dependent map rotation, permits two attempts, and publishes only
fully accepted worlds. The viewer's **Explore worlds** selector lists ready worlds
and shows queued/building status. Failures remain visible as `needs-repair`, with
logs under `results/planet/`; they never masquerade as completed planets.

The queue is supervised by `planet-build-queue.service` in the user systemd session.
Inspect it with `systemctl --user status planet-build-queue.service` and
`journalctl --user -u planet-build-queue.service`. The machine and WSL session must
remain running. Existing planet artifacts persist on disk after the session ends.
