# Results

Measured experiment output for the local monitoring prototype (2026-12-21).

- `normal.csv` — Experiment A: three real nodes polled for 60 seconds (30 samples per node).
- `overload.csv` — Experiment B: Node B in `SIMULATED` mode, 30-second window with artificial CPU > 80 %.
- `recovery.csv` — Experiment C: last 60 samples per node from the three stop/restart runs of Node B. Missing values are empty cells.
- `report.md` — setup, measurements, comparison with expected behavior, and limitations.
- `dashboard_normal.png` — dashboard with all three nodes ONLINE (real mode).
- `dashboard_overload.png` — Node B WARNING at 88 % CPU in simulated mode with the artificial-data label.
- `dashboard_offline.png` — Node B OFFLINE after two failed polls; Nodes A and C stay ONLINE.
- `dashboard_recovered.png` — Node B ONLINE again after restart.

CSV columns: `timestamp`, `node_id`, `status`, `cpu_percent`, `memory_mb`, `response_ms`, `mode`, `simulated`, `error`.
