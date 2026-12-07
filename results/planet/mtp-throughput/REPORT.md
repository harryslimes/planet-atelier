# MTP throughput on RTX 5090

Native MTP3 and MTP1 using the existing Swift 1.5 Qwen 27B artifact, optimized proposal head, CUDA graphs, NVFP4 KV, vision, no prefix reuse, prefill chunk 1,024, eight request slots. DFlash is absent.

## Capacity

Eight fully allocated 65,536-token contexts with MTP3 failed startup: required runtime reservation 13,151,382,785 bytes versus 11,885,608,960 available. Eight 57,344-token contexts (458,752 shared KV) fit. The plain baseline retains eight 65,536-token contexts. Short prompts are byte-identical between the paired runs; the long MTP prompt removes background records to fit the smaller context while retaining all audit targets.

| Case | Output tokens | End-to-end output tok/s | Steady full-batch decode tok/s | Full-batch sample (s) | Median TTFT (s) | Acceptance | Completed / retrieval passed / reached cap |
|---|---:|---:|---:|---:|---:|---:|---|
| mtp3-short-c1 | 1,024 | 160.8 | 153.3 | 6.0 | 0.1 | 50.5% | 1 / 1 / 1 |
| mtp3-short-c8 | 8,192 | 879.0 | 998.2 | 6.0 | 0.5 | 56.7% | 8 / 8 / 8 |
| mtp3-sustained-c8 | 55,156 | 1018.6 | 1194.4 | 22.0 | 0.5 | 80.2% | 8 / 8 / 4 |
| mtp3-long-c8 | 8,192 | 96.4 | — | 0.0 | 41.4 | 58.4% | 8 / 8 / 8 |
| mtp1-short-c8 | 8,192 | 735.1 | 807.4 | 8.0 | 0.5 | 79.8% | 8 / 8 / 8 |

## Matched short-prompt comparison

Eight requests, 4,696 input tokens total and 8,192 output tokens total: plain decoding 516.0 end-to-end tok/s; MTP3 879.0 tok/s, a 70.3% increase. Full-batch steady decode: 545.7 versus 998.2 tok/s. All eight retrieval checks passed in both runs.

## Interpretation

- End-to-end rates include input processing and queuing. Steady rates count committed output tokens in >=0.8-second server intervals with zero prefill and actual average decode batch equal to the request count. Full-batch sample duration is included above.
- Sustained generation requested up to 8,192 tokens per request. Natural stops are counted as completed; reaching the output cap is reported separately. All request text, finish reasons, token usage and checks are saved.
- The published [NInfer benchmark](https://github.com/Neroued/ninfer#concurrent-mtp3-decode) reports 766.6 tok/s and 46.0% acceptance for Qwen3.8-27B NVFP4 weights with INT8 KV. Our Swift artifact, NVFP4 KV, image inputs and prompts differ. Higher acceptance on our structured handbook workload prevents treating its higher throughput as an exact reproduction or general speed guarantee.
- These are bounded measurements on one GPU, not a global optimum. Short cases have one measured wave; workload and output length affect results. Full long-context output speeds should not be compared directly with short-prompt steady decode.
- The earlier prefill-chunk sweep was interrupted at the user’s request to prioritize MTP; its partial 4,096-chunk wave is excluded.

## Active service

```json
{
  "argv": [
    "/home/jc230/Projects_WSL2/5090-inference-engine/engines/binaries/upstream-20260924/ninfer-serve",
    "/home/jc230/Projects_WSL2/5090-inference-engine/models/swift-1.5/swift-1.5-qwen3.8-27b-fp8-head.ninfer",
    "--host",
    "0.0.0.0",
    "--port",
    "8080",
    "--model-id",
    "qwen3.8-27b-swift",
    "--max-context",
    "57344",
    "--kv-capacity",
    "458752",
    "--kv-dtype",
    "nvfp4",
    "--max-concurrency",
    "8",
    "--default-max-tokens",
    "1024",
    "--vision",
    "--prefill-chunk",
    "1024",
    "--request-log-jsonl",
    "/home/jc230/Projects_WSL2/5090-inference-engine/results/planet/mtp-throughput/mtp3-57344-requests.jsonl",
    "--no-prefix-reuse",
    "--log-stats-interval-ms",
    "1000",
    "--pending-timeout-ms",
    "300000",
    "--spec",
    "mtp",
    "--draft-tokens",
    "3",
    "--lm-head-draft"
  ],
  "mtp_enabled": true,
  "matches_original": false
}
```


## Real agent workflow validation

The active MTP3 profile completed a 24-region planet with eight workers in 35.62
seconds: **466.0 output tokens/s across the entire workflow**, 16,598 output tokens,
174,818 input tokens and 24 real WebGL browser inspections. All regions were built
and reviewed, with zero request errors, invalid edits or budget stops. Each worker
made six commits. This is a smaller planet than the earlier 54-region showcase,
so its workflow rate is not a matched speedup comparison. The spatial proxy found
21 supported neighbor links out of 27; throughput does not establish perfect
terrain coherence. The existing published planet was preserved.

Raw workflow metrics: [metrics](../mtp-agent-check/metrics.json).
