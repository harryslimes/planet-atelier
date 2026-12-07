# PlanetBench build observatory

**Current default:** [Open agent workspace](OPEN_WORKSPACE.md). The fixed 192-task geography described below applies only to the legacy recipe track. Open runs choose their own assignments and expose optional constraints and explicit resource budgets.

Open `/build.html` on the same server as the planet viewer. The viewer's **Build & watch** link opens it.

## Launching

Choose an approximate exposed surface voxel count (200,000–750,000), 1–8 workers, an optional seed, and optional planet instructions. The target maps to radius 128–256 using measured surface-area scaling; actual counts depend on terrain. The benchmark currently retains 192 regional tasks, 1,560 authored features, three main continents and 60–70% ocean. Increasing the voxel target alone does not increase authored feature count. Instructions supplement the planner brief; existing geographic acceptance rules still apply.

One build can run at a time. The server launches `planetbench.py` directly with an argument array, retains its log and config, and runs independently of the web page. A successful planet is added to the gallery; existing planets remain available. Failures are shown and their performance reports are linked when available. Closing/reloading the page does not stop the process. Server/machine shutdown interrupts the build; restart labels unfinished runs as interrupted rather than silently restarting them.

## What the dashboard measures

- Confirmed output tokens per worker, plus a separate planning/global-review row.
- Rolling 10-second total and per-worker throughput, based on completed requests.
- Active requests, elapsed time, average output rate, commits and rejected proposals.
- Current worker assignments and build/review progress on a rotatable region globe.
- Durable run history and a downloadable final performance report, including per-worker timing/token breakdowns.

The globe is a regional progress diagram, not a continuously compiled terrain preview. Final geometry remains visible in the existing WebGL viewer after acceptance. Work in the three continental backbone tasks is visible in worker rows; the globe tracks the 192 regional assignments.

## Performance isolation

The model request protocol, tools, prompts and task partitioning are unchanged by monitoring. Two small request lifecycle records are appended to the existing event log, plus assignment/browser status events. These contain IDs and token counts, not prompt bodies or images.

A separate server thread reads only new event-log bytes once per second and samples existing world recipes at most once every three seconds while running. Browsers poll cached status every two seconds (ten seconds in a hidden tab). All globe rendering is on the viewing device. No extra inference, voxel compilation, or GPU rendering is added to the build for dashboard updates. Existing agent browser inspections and GPU sampling continue as before.

Observation still has a small CPU/file-I/O cost; zero overhead is not claimed. Controlled repeated monitoring-on/off runs would be needed to establish its effect on total build throughput. The completion-based rate can be lumpy and may briefly fall to zero during long requests or browser work. It is not saturated decode throughput or TTFT.

## Server

Run from the repository root with the environment that contains NumPy:

```sh
.venv-convert/bin/python planet/server.py --host 0.0.0.0 --port 8095
```

The deployed user service is `planetbench-web.service`, replacing the old static `planet-atelier-web.service`. The API and static files share port 8095, so existing Tailscale viewer links still work. It uses the existing local inference endpoint on 8080. The API is intended for the trusted tailnet, not public unauthenticated deployment; launches require same-origin JSON requests. Settings are validated and shell execution is not used.

Run metadata lives in `results/planet/dashboard/index.json`; individual directories contain raw events, request archives, world recipes and performance reports. Accepted artifacts and reports are served under `planet/web/worlds/<run-id>/`.
