# Planet Atelier

**A team of local LLM agents that cooperate to build a 3D voxel planet from a text brief.**

You give one sentence, such as *"Quad-continent world: lava, desert, jungle, arctic tundra"*. A planner agent and up to eight worker agents then design the world, write the Python that generates it and look at real WebGL screenshots of their work. They review each other's results and repair them until the planet is finished. Everything runs on one local GPU (RTX 5090) against an OpenAI-compatible endpoint serving Qwen 27B.

![Planet viewer](docs/screenshots/viewer.png)

## Gallery

Every planet below was designed, coded and reviewed by the agents. No geometry was drawn or fixed by hand.

| | | |
|:---:|:---:|:---:|
| ![](docs/screenshots/quad-continent.png) | ![](docs/screenshots/ice-volcanoes.png) | ![](docs/screenshots/desert-one-ocean.png) |
| *Quad-Continent: lava, desert, jungle, arctic tundra* | *An ice world with volcanoes* | *Desert world with one ocean* |
| ![](docs/screenshots/asterion.png) | ![](docs/screenshots/foundation-eight-workers.png) | ![](docs/screenshots/meridian.png) |
| *Asterion / The Thousand Landscapes* | *Quad-Continent Terra (8-worker foundation run)* | *Aethelgard: The Tri-Climate Sphere* |
| ![](docs/screenshots/ember-shores.png) | ![](docs/screenshots/jade-expanse.png) | ![](docs/screenshots/boreal-drift.png) |
| *Ember Shores* | *Jade Expanse* | *Boreal Drift* |

## How the agents cooperate

The harness (`planet/workshop.py`, the "open workspace" track) supplies only a coordinate system, a sandboxed Python/NumPy executor, a voxel compiler and a WebGL renderer. It contains no built-in continent, mountain, river, lava or climate generator. The agents write all of that themselves through tool calls.

```
 brief ──► PLANNER ──► map.py + palette + shared helpers + assignments + requirements
              │
              ▼
        BASE CHECKPOINT   render 4 fixed views ─► planner approves or repairs the base
              │
              ▼
   ┌──── WORKER 1 ─┐ ┌── WORKER 2 ─┐ ... ┌── WORKER 8 ─┐   (parallel, shared task queue)
   │ write_generator, measure_module, read_peer_module,   │
   │ define_material, inspect_workspace (real screenshot) │
   └──────────────┬───────────────────────────────────────┘
                  ▼
        REVIEW ROUNDS     reviewer sees overview + close-up renders and requirement checks
                  │       ─► names modules to repair, repairs shared code, or reverts a round
                  ▼
        FINAL COMPILE + self-assessment ─► planet.json + toolkit.json
```

### 1. The planner paints a map and splits up the work
Before writing any 3D code, the planner writes `map.py`, which defines `terrain(direction) -> (elevation, material)`. It also chooses a custom material palette (RGB plus emission, for things like glowing lava) and writes `shared.py` with helpers every worker can use. It then divides the planet into **assignments**, for example "volcanic continent", "jungle river basins" or "polar ice cap", each with written instructions. Last, it translates the brief into **measurable requirements**, such as "4 major landmasses" or "ocean 55–70%". The harness checks these automatically for the rest of the build. The map is rendered as an image and measured, and the planner revises it (`revise_map`) until it is willing to `accept_map`.

### 2. A base checkpoint gates the team
The map is extruded into a base world and rendered from four fixed directions. The planner looks at those renders and the measurements, then either releases the base to the workers or repairs it. Workers never start on a broken foundation.

### 3. Workers build in parallel on one shared world
Up to eight workers pull assignments from a queue. Each writes a Python module, `apply(p, density, material, ctx)`, that edits the shared density and material field: raising mountains, carving valleys and craters, painting biomes. Modules run in a fixed order, so the planet is the composition of every agent's code. Workers coordinate through tools:

| Tool | Purpose |
|---|---|
| `read_peer_module` | Read a teammate's published code to match their coastlines or reuse a technique |
| `define_material` | Add a new material to the **shared** palette (indices stay stable for everyone) |
| `measure_module` | Dry-run a module and see exactly how many surface voxels it adds, removes or recolours |
| `inspect_workspace` | Compile the current shared planet and get back a **real WebGL screenshot** of their area |
| `write_generator` | Commit the module |

Every commit is checked against the planet as it stands **at commit time**. Commits are rejected if they have no visible effect or if they break a passing base requirement. They are also rejected if they clash with work a teammate committed in the meantime, for example by merging two continents. In each case the agent gets a specific diagnostic and tries again. Workers who finish early pick up **polish** jobs on modules whose required work is done.

### 4. Review and repair rounds
Once the team has built the planet, a reviewer agent receives overview renders, a close-up and the current requirement results. It can:
- name specific modules to **repair**, with instructions; only those workers rewrite their code, while the others may polish or `keep_module` with evidence,
- **repair the shared base or helpers** (`write_shared_generator`); the change is sandbox-validated against all existing modules before it is accepted,
- **revert** to an earlier round's snapshot if a round made things worse.

The loop stops when requirements pass and the reviewer has nothing left to fix, or when the token or time budget runs out.

### 5. Final compile and hand-off
The planet is compiled at full resolution (up to ~2M exposed voxels) and assessed one last time from overview and close-up views. It is then published to the viewer. Each run also exports a `toolkit.json` containing every model-authored source file, so a later run can start from an earlier team's tools (`--library`).

All generated code runs in a **bubblewrap sandbox** with no network, no GPU, no credentials and a read-only filesystem. Outputs are validated on the host. Every request, response, revision, screenshot and token count is archived.

There is also an older **recipe track** (`planet/run_detail.py`, still the CLI default). There, agents fill in structured terrain "recipes" (ridges, valleys, craters, rivers with a shared drainage solver) across 192 regional patches instead of writing free-form code. See [DETAIL_V3.md](planet/DETAIL_V3.md).

## Running it

Requirements: Python 3 with NumPy, `bwrap` (bubblewrap), Node and Playwright's Chromium for screenshots, and an OpenAI-compatible chat endpoint that supports **tool calls and image input** (defaults: `http://127.0.0.1:8080`, model `qwen3.8-27b-swift`; override with `--endpoint` and `--model`).

```sh
# Viewer, gallery and build dashboard (http://localhost:8095, /gallery.html, /build.html)
python planet/server.py --host 127.0.0.1 --port 8095

# Build a planet with the agent workspace
OPENBLAS_NUM_THREADS=1 python planet/planetbench.py --mode workspace \
  --output results/planet/my-run --publish planet/web/worlds/my-run/planet.json \
  --workers 8 --radius 167 --budget 300000 --seconds 1800 \
  --design 'Quad-continent world: lava, desert, jungle, arctic tundra.' \
  --constraints '{"continents":4}'

# Tests
python -m unittest discover -s planet/tests -v
```

Run commands from the repository root; scripts resolve paths relative to it. The browser helpers default to the author's local Playwright and Chromium paths; set `PLANET_PLAYWRIGHT`, `PLANET_CHROMIUM` and `PLANET_NODE` to your own.

## Documentation

- [Open agent workspace](planet/OPEN_WORKSPACE.md): what the harness supplies, limits and benchmark protocol
- [Replaceable foundation](planet/FOUNDATION.md): geometry interface and the base checkpoint
- [Live build dashboard](planet/LIVE_DASHBOARD.md)
- [Detailed geography v3 (recipe track)](planet/DETAIL_V3.md)
- [Engineering notes and throughput measurements](planet/README.md) · [Plan](planet/PLAN.md) · [Results](results/planet/REPORT.md)

The capacity and throughput scripts (`experiment.py`, `throughput.py`, `mtp_throughput.py`, `context_capacity.py`) drive the author's separate inference-engine benchmarks and expect that repo's `bench/` package. They are not needed to generate planets.

> Quality scores in run outputs are the building model's **self-assessment**, not an independent benchmark.
