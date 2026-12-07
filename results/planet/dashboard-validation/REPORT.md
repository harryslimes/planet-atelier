# PlanetBench dashboard validation

Live URL: http://127.0.0.1:8095/build.html

- 22 Python tests pass, covering live event replay/partial lines, token totals, launch settings, same-origin validation and duplicate launch rejection, plus existing terrain and harness tests.
- Playwright launched the real local model through the form with 320,000 target voxels, eight workers, seed 933 and custom geography instructions.
- All eight workers produced independent token counts and nonzero throughput bars. Worker totals plus planning/global review matched the total.
- A second launch during the build returned HTTP 409. Page reload reconnected without restarting the build. Mobile has no horizontal overflow.
- Build completed with 318,775 exposed voxels, 1,560 authored features and all geography checks passing. Agent browser review approved publication.
- Final output: 221,863 tokens in 277.52 seconds (799.46 output tokens/s end to end). All per-worker report totals reconcile with live telemetry.
- Service restart after completion retained the run, counts, history and links. The final report and planet were checked through Tailscale.

## Observer overhead sample

During 30.10 seconds of actual building, the dashboard server process consumed 0.15 CPU-seconds (about 0.5% of one core), including periodic status retrieval. Mean status response size was 140,886 bytes. Raw sample is beside this report.

This is a process-cost measurement, not a controlled monitoring-on/off comparison. It does not establish zero impact on total generation throughput. Browser rendering is done on the viewing device; these checks used a local headless browser temporarily. The diagram tracks region progress without recompiling voxel terrain. Token rates use completed-request counts over a rolling 10-second window.

Planet: http://127.0.0.1:8095/?world=planet-20260925-090759-2776ef
