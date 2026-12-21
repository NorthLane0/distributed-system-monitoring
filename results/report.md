# Experiment Report

## Objective

Evaluate a local pull-based monitoring prototype with three independent node processes (A, B, C). Each node exposes `GET /metrics` with process-level CPU, RAM, timestamp, and mode. The dashboard polls all nodes every 2 seconds, shows ONLINE / WARNING / OFFLINE, keeps the latest 60 samples per node, draws CPU, RAM, and HTTP response-time charts, and exports CSV history.

## Test setup

- Date: 2026-12-21, UTC times shown below (local machine time UTC+3).
- Machine: one Windows PC; all three nodes, the dashboard, and the measurement client run locally.
- Python 3.13.14, FastAPI 0.141.1, Uvicorn 0.53.0, psutil 7.2.2, requests 2.34.2, Streamlit 1.68.0, pandas 3.0.5.
- Nodes: A on `127.0.0.1:8001`, B on `127.0.0.1:8002`, C on `127.0.0.1:8003`.
- Real mode: CPU measured with `psutil.Process().cpu_percent(interval=0.1)`, RAM is process RSS in MB.
- Polling: sequential pull every 2 seconds, HTTP timeout 0.75 seconds, history of 60 samples per node.
- Status rules: `ONLINE` when CPU <= 80 %, `WARNING` when CPU > 80 % or after the first failed poll, `OFFLINE` after two consecutive failed polls. A successful poll resets the failure counter.
- Experiments were run by a helper client with the same polling, timeout, history and status rules as `dashboard.py`. Screenshots were taken from the real Streamlit dashboard in a headless Edge browser.

## A. Normal operation

All three nodes ran in real mode for 60 seconds. Saved history: `normal.csv`.

| Node | Polls | Successful | Failed | Success rate | Avg HTTP (ms) | P50 (ms) | P95 (ms) | Max CPU (%) |
|---|---|---|---|---|---|---|---|---|
| A | 30 | 30 | 0 | 100 % | 105.83 | 104.59 | 112.21 | 0.0 |
| B | 30 | 30 | 0 | 100 % | 105.17 | 104.53 | 110.12 | 15.5 |
| C | 30 | 30 | 0 | 100 % | 106.12 | 104.82 | 115.23 | 0.0 |

- Measurement window: 14:52:02.157 UTC to 14:53:02.167 UTC (60.01 s).
- All requests: 90 of 90 successful (100 %). Overall average HTTP response time: 105.70 ms; range about 103.5–127.7 ms.
- Update interval: mean 2.000 s, maximum 2.001 s. Sequential polling did not extend the 2-second cycle while all nodes responded.
- RAM stayed in a narrow range: mean about 51.2 MB per node (max 52.3 MB).
- CPU was mostly 0.0 % for the idle processes; Node B showed one 15.5 % sample. Response time is about 105 ms because real mode waits 0.1 s for the CPU interval.

Screenshot: `dashboard_normal.png`.

## B. Artificial overload

Node B was restarted with `SIMULATED=1`; nodes A and C stayed in real mode. The simulated series contains fixed CPU values (12, 18, 25, 42, 55, 88, 94, 67, 31 %) and RAM values derived from the clock. The overload is artificial and is not a measured workload.

- API sample from Node B: `{"node_id": "B", "cpu_percent": 31.0, "memory_mb": 120.0, "mode": "simulated", "simulated": true, ...}`. All 15 Node B rows in `overload.csv` have `mode=simulated`, `simulated=True`.
- Dashboard: Node B card showed the WARNING status, the CPU threshold note, and the warning "SIMULATED data: CPU and RAM are artificial. HTTP time and availability are real."
- Measurement window: 14:53:07.191 UTC to 14:53:37.195 UTC (30 s).
- Node B polls: 15. WARNING polls: 3 (88.0 %, 94.0 %, 88.0 %). Max simulated CPU: 94.0 %.
- Start of window to first WARNING: 4.11 s (first WARNING at 14:53:11.300 UTC). The value 67.0 % did not trigger WARNING because the rule is strictly above 80 %.
- Node B HTTP response time stayed real: 3.5–26.0 ms. It is lower than real mode because simulated reads skip the 0.1-second psutil interval.
- Nodes A and C: 30 of 30 polls successful, all ONLINE. The simulated node did not affect them.

Screenshot: `dashboard_overload.png`.

## C. Failure and recovery

Node B was stopped with process termination (equivalent to Ctrl+C for the HTTP endpoint), left down for 15 seconds, then restarted. Three runs were made. "OFFLINE detected" is the dashboard poll that marked the second consecutive failure. "Restart time" is the moment the restarted process first answered `GET /metrics`; it started answering 1.14 s after process launch. "Recovery delay" is measured from that ready time. Timestamps are UTC; values come from `recovery.csv` and the recorded poll log.

| Run | Stop time | First failed poll (WARNING) | OFFLINE detected | Detection delay | Restart time (ready) | ONLINE detected | Recovery delay |
|---|---|---|---|---|---|---|---|
| 1 | 14:53:48.281 | 14:53:49.140 | 14:53:51.148 | 2.87 s | 14:54:05.425 | 14:54:05.635 | 0.21 s |
| 2 | 14:54:24.438 | 14:54:25.294 | 14:54:27.298 | 2.86 s | 14:54:41.584 | 14:54:41.793 | 0.21 s |
| 3 | 14:55:00.597 | 14:55:01.464 | 14:55:03.459 | 2.86 s | 14:55:17.744 | 14:55:17.954 | 0.21 s |

- First failed poll appeared about 0.86 s after stop and showed WARNING; the second failed poll showed OFFLINE. During the whole down period, the CSV rows for Node B have empty `cpu_percent`, `memory_mb`, and `simulated` cells (not zeros), `mode` = `unknown`, and the connection error text. The failed HTTP attempts took about 752–768 ms each, close to the 0.75-second connect timeout.
- Detection delay was stable at 2.86–2.87 s: 0.86 s to the first failed poll (including its timeout), then the next 2-second poll cycle for the second failure. Because only one node was down, the cycle total (about 0.97 s) stayed below 2 s and the update interval remained 2.0 s. If several nodes timed out in one cycle, sequential polling and the 0.75-second timeout would extend the interval.
- A/C stayed ONLINE in every poll during all three outages, so one lost node did not block the others.
- After restart, Node B returned ONLINE on the first successful poll (about 0.21 s after it became ready; 1.35 s after launch). The failure counter reset and the status was restored.

Screenshots: `dashboard_offline.png` (Node B OFFLINE, A and C ONLINE) and `dashboard_recovered.png` (all nodes ONLINE again). Saved history: `recovery.csv` (last 60 samples per node, as held by the dashboard).

## Comparison with expected behavior

- Three separate processes appeared as three separate nodes. Expected and observed.
- Losing one node did not stop the other nodes from updating. Expected and observed.
- CPU > 80 % produced WARNING. Expected and observed (only with simulated values; the artificial nature was labeled in API, UI and report).
- Two consecutive failed polls produced OFFLINE. Expected and observed (second failure, about 2.9 s after stop).
- A successful response restored the node and reset the failure counter. Expected and observed.
- Expected timing: OFFLINE after roughly one to two poll periods plus timeout. Observed 2.86–2.87 s in all three runs. A 0.75-second timeout plus sequential polling can extend the cycle if nodes respond slowly; in normal operation the measured interval stayed at 2.00 s.
- Charts, simulation labels and CSV export worked in the dashboard session. History in the CSV keeps empty values for missing samples.

## Limitations

The dashboard is a single poller and a central point of failure; if it stops, collection stops, and it does not monitor itself. History lives only in Streamlit session memory and holds 60 samples per node, so closing or restarting the dashboard loses it. Polling stops when the dashboard session closes. There is no database, authentication, log system, alert delivery, service discovery, or automatic recovery. Nodes and dashboard run on one computer over localhost. psutil CPU is per process and a multi-threaded process can exceed 100 %; real-mode response time includes the 0.1-second CPU interval. The overload experiment uses artificial values from `SIMULATED` mode and must not be read as real workload. The test client ran on the same machine, so network delays are not represented.
