import os
import time

import psutil
from fastapi import FastAPI


NODE_ID = os.getenv("NODE_ID", "A")
SIMULATED = os.getenv("SIMULATED", "0").strip().lower() in {"1", "true", "yes", "on"}
SIMULATION_CYCLE = (
    12.0,
    18.0,
    25.0,
    42.0,
    55.0,
    88.0,
    94.0,
    67.0,
    31.0,
)

app = FastAPI(title=f"Monitoring Node {NODE_ID}")
process = psutil.Process()


def get_real_metrics() -> tuple[float, float]:
    cpu_percent = process.cpu_percent(interval=0.1)
    memory_mb = process.memory_info().rss / (1024 * 1024)
    return round(cpu_percent, 2), round(memory_mb, 2)


def get_simulated_metrics() -> tuple[float, float]:
    second = int(time.time())
    cpu_percent = SIMULATION_CYCLE[second % len(SIMULATION_CYCLE)]
    memory_mb = 96.0 + (second % 7) * 8.0
    return cpu_percent, memory_mb


@app.get("/metrics")
def metrics() -> dict:
    if SIMULATED:
        cpu_percent, memory_mb = get_simulated_metrics()
    else:
        cpu_percent, memory_mb = get_real_metrics()

    return {
        "node_id": NODE_ID,
        "timestamp": time.time(),
        "cpu_percent": cpu_percent,
        "memory_mb": memory_mb,
        "mode": "simulated" if SIMULATED else "real",
        "simulated": SIMULATED,
    }
