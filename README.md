# Distributed System Monitoring

## Objective

This project is a local prototype for centralized monitoring of three independent Python processes. Each node exposes process-level CPU and RAM metrics through HTTP. A Streamlit dashboard polls all nodes, records short in-memory history, identifies warnings and outages, and exports measurements as CSV.

Artificial overload is available through a simulation mode. Simulated nodes set `mode: "simulated"` and `simulated: true` in the API; the dashboard shows a SIMULATED warning on the node card, and the CSV keeps `mode` and `simulated` columns. HTTP response time and availability stay real in both modes.

## Preview

![Distributed System Monitoring dashboard](results/project_2_distributed_monitoring.png)

## Project roadmap

![Distributed System Monitoring architecture roadmap](results/roadmap_2_distributed_monitoring_en.png)

## Architecture

```text
Node A (:8001) ─┐
Node B (:8002) ─┼─ HTTP /metrics (2-second pull, 0.75-second timeout) ─> Streamlit Dashboard
Node C (:8003) ─┘
```

- `node.py`: FastAPI node API and metric collection.
- `dashboard.py`: polling, status detection, history, charts, and CSV export.
- `results/`: measured CSV files, screenshots, and the experiment report.

The dashboard is the central polling point and is itself a central point of failure. This MVP has no database, authentication, service discovery, alert delivery, or automatic recovery.

## Installation

Use Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Running the nodes

Open three terminals. Activate the virtual environment in each terminal.

### Real process metrics

```bash
# Terminal 1
NODE_ID=A uvicorn node:app --host 127.0.0.1 --port 8001

# Terminal 2
NODE_ID=B uvicorn node:app --host 127.0.0.1 --port 8002

# Terminal 3
NODE_ID=C uvicorn node:app --host 127.0.0.1 --port 8003
```

PowerShell:

```powershell
$env:NODE_ID="A"; uvicorn node:app --host 127.0.0.1 --port 8001
```

Repeat with `B`/`8002` and `C`/`8003`.

### Simulated mode

Set `SIMULATED=1` on one or more nodes to use a predefined CPU/RAM series containing values above 80 percent. The HTTP endpoint and availability remain real; the metrics are artificial.

```bash
SIMULATED=1 NODE_ID=A uvicorn node:app --host 127.0.0.1 --port 8001
```

PowerShell:

```powershell
$env:SIMULATED="1"; $env:NODE_ID="A"; uvicorn node:app --host 127.0.0.1 --port 8001
```

Reset the environment variables before starting a real node:

```powershell
Remove-Item Env:NODE_ID, Env:SIMULATED -ErrorAction SilentlyContinue
```

Verify a node directly:

```text
http://127.0.0.1:8001/metrics
```

## Running the dashboard

```bash
streamlit run dashboard.py
```

The dashboard polls every 2 seconds while active and keeps the latest 60 samples per node in `st.session_state`. Closing the dashboard stops collection.

## Metrics

`GET /metrics` returns:

```json
{
  "node_id": "A",
  "timestamp": 1730000000.123,
  "cpu_percent": 42.10,
  "memory_mb": 128.45,
  "mode": "real",
  "simulated": false
}
```

- CPU and RAM are collected for the `psutil.Process()` created by that node process, not host-wide machine usage.
- CPU collection uses a 0.1-second interval.
- Multi-threaded or multi-process behavior can make process CPU exceed 100 percent.
- HTTP response time is measured by the dashboard.

## Status rules

- `ONLINE`: successful response at or below 80 percent CPU.
- `WARNING`: successful response above 80 percent CPU, or a first consecutive failed poll.
- `OFFLINE`: two consecutive failed polls.
- A successful response resets the failure counter and restores `ONLINE` or `WARNING` based on the returned CPU.

Missed CPU, RAM, and simulated status values in CSV exports are left empty; they are not converted to zero. Failed polls record `mode` as `unknown` and put the connection error in `error`.

## Charts

Charts use the dashboard poll time as the x-axis so all nodes in one cycle share one time point. Missing samples stay empty, which leaves gaps in the line instead of drawing zeros.

## Failure test

1. Start all three nodes and the dashboard.
2. Stop one node with `Ctrl+C`.
3. Record the timestamp and the dashboard's OFFLINE detection.
4. Wait 15 seconds, restart the node, and record recovery.
5. Repeat three times in `results/report.md`.

The 0.75-second timeout plus the 2-second polling loop can extend the measured detection interval.

## Experiments

Use `results/report.md` to record measurements.

- **A. Normal operation:** run all nodes for 60 seconds and export the history.
- **B. Overload:** start one node with `SIMULATED=1`, confirm artificial status in the API and dashboard, and verify WARNING.
- **C. Failure/recovery:** stop and restart a node three times.

Do not present artificial CPU values as measured real load.

## Results

`results/` contains measured data from 2026-12-21:

- `report.md`: setup, experiments A/B/C, observed delays, comparison with expected behavior.
- `normal.csv`, `overload.csv`, `recovery.csv`: history exports (missing values are empty cells).
- `dashboard_normal.png`, `dashboard_overload.png`, `dashboard_offline.png`, `dashboard_recovered.png`: dashboard screenshots.

## Limitations

- Dashboard history is memory-only and limited to 60 samples per node.
- Closing or refreshing the dashboard can discard history.
- Polling stops when the dashboard session closes.
- The dashboard is a central point of failure.
- Sequential polling and HTTP timeout can affect timing.
