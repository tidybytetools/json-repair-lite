# Benchmarks for json-repair-lite

These numbers come from our benchmark run of 2026-12-21 17:01 UTC. Every number is taken from results/results.json. Charts and the full comparison: https://tidybytetools.com/benchmarks/

- json-repair-lite fixes 40/40 broken JSON cases exactly, with types kept. json_repair fixes 37/40. On a 2 MB file it runs at 10.6 MB/s, vs 3.33 MB/s for json_repair.

![json-accuracy](benchmarks/json-accuracy.png)

## Where we lose

- Broken JSON repair: Cold start, seconds: **0.048** (json-repair-lite (TBT)) vs 0.017 (demjson3 (non-strict))
- Broken JSON repair: Peak memory, MB: **45** (json-repair-lite (TBT)) vs 35.2 (demjson3 (non-strict))

## How it was tested

- Every test file is made by a script, so the right answer is known. Each tool runs with its default settings.
- Cold start is the median of 3 fresh runs. Peak memory is the most memory the process used.
- The plain-AI (LLM) baseline was not run (no LLM API key in the environment).
- Setup: Python 3.12, pinned packages, rerun every Monday by GitHub Actions.
