import os
import time
from collections import deque
from datetime import datetime, timezone

import pandas as pd
import requests
import streamlit as st


DEFAULT_NODES = {
    "A": "http://127.0.0.1:8001",
    "B": "http://127.0.0.1:8002",
    "C": "http://127.0.0.1:8003",
}

CSV_COLUMNS = [
    "timestamp",
    "node_id",
    "status",
    "cpu_percent",
    "memory_mb",
    "response_ms",
    "mode",
    "simulated",
    "error",
]


def node_urls() -> dict[str, str]:
    value = os.getenv("NODES")
    if not value:
        return DEFAULT_NODES

    result = {}
    for item in value.split(","):
        if "=" not in item:
            continue
        node_id, url = item.split("=", 1)
        result[node_id.strip().upper()] = url.strip().rstrip("/")
    return result or DEFAULT_NODES


st.set_page_config(
    page_title="Distributed System Monitor",
    page_icon="",
    layout="wide",
)

if "history" not in st.session_state:
    st.session_state.history = {
        node_id: deque(maxlen=60) for node_id in node_urls()
    }
if "failures" not in st.session_state:
    st.session_state.failures = {
        node_id: 0 for node_id in node_urls()
    }
if "poll_count" not in st.session_state:
    st.session_state.poll_count = {
        node_id: 0 for node_id in node_urls()
    }
if "last_refresh" not in st.session_state:
    st.session_state.last_refresh = None


def poll_node(node_id: str, base_url: str) -> dict:
    started = time.perf_counter()
    try:
        response = requests.get(f"{base_url}/metrics", timeout=0.75)
        response.raise_for_status()
        data = response.json()
        response_ms = (time.perf_counter() - started) * 1000

        cpu = data.get("cpu_percent")
        memory = data.get("memory_mb")
        mode = data.get("mode", "unknown")
        simulated = bool(data.get("simulated", mode == "simulated"))
        timestamp = pd.to_datetime(
            data.get("timestamp", time.time()),
            unit="s",
            utc=True,
        )

        st.session_state.failures[node_id] = 0
        status = "WARNING" if cpu is not None and float(cpu) > 80 else "ONLINE"

        st.session_state.poll_count[node_id] += 1
        return {
            "node_id": node_id,
            "timestamp": timestamp,
            "cpu_percent": cpu,
            "memory_mb": memory,
            "response_ms": round(response_ms, 2),
            "status": status,
            "mode": mode,
            "simulated": simulated,
            "error": None,
        }
    except (requests.RequestException, ValueError) as exc:
        st.session_state.failures[node_id] += 1
        response_ms = (time.perf_counter() - started) * 1000
        status = "OFFLINE" if st.session_state.failures[node_id] >= 2 else "WARNING"
        st.session_state.poll_count[node_id] += 1
        return {
            "node_id": node_id,
            "timestamp": pd.Timestamp.now(tz="UTC"),
            "cpu_percent": None,
            "memory_mb": None,
            "response_ms": round(response_ms, 2),
            "status": status,
            "mode": "unknown",
            "simulated": None,
            "error": str(exc),
        }


def history_dataframe(node_id: str) -> pd.DataFrame:
    rows = list(st.session_state.history[node_id])
    if not rows:
        return pd.DataFrame(
            columns=[
                "timestamp",
                "node_id",
                "status",
                "cpu_percent",
                "memory_mb",
                "response_ms",
                "mode",
                "simulated",
                "error",
            ]
        )
    return pd.DataFrame(rows)


def combined_history_dataframe() -> pd.DataFrame:
    frames = [
        history_dataframe(node_id)
        for node_id in node_urls()
        if st.session_state.history[node_id]
    ]
    if not frames:
        return pd.DataFrame()
    combined = pd.concat(frames, ignore_index=True)
    return combined.sort_values("timestamp").reset_index(drop=True)


def chart_dataframe(node_id: str, column: str) -> pd.DataFrame:
    frame = history_dataframe(node_id)
    if frame.empty:
        return pd.DataFrame(columns=[column])
    # Use the dashboard poll time so all nodes in one cycle share an x value.
    # Without this, per-node response timestamps create sparse, ragged lines.
    x_column = "poll_time" if "poll_time" in frame.columns else "timestamp"
    chart = frame.set_index(x_column)[[column]].copy()
    chart = chart.rename(columns={column: node_id})
    chart.index = pd.to_datetime(chart.index, utc=True)
    chart = chart[~chart.index.duplicated(keep="last")].sort_index()
    return chart


@st.fragment(run_every="2s")
def monitoring_fragment() -> None:
    urls = node_urls()
    results = []
    poll_time = pd.Timestamp.now(tz="UTC").floor("s")

    for node_id, base_url in urls.items():
        result = poll_node(node_id, base_url)
        result["poll_time"] = poll_time
        results.append(result)
        st.session_state.history[node_id].append(result)

    st.session_state.last_refresh = datetime.now(timezone.utc)

    st.caption(
        f"Last refresh: {st.session_state.last_refresh.strftime('%Y-%m-%d %H:%M:%S UTC')}"
    )
    cards = st.columns(len(results))

    for card, result in zip(cards, results):
        with card:
            status = result["status"]
            st.metric(
                f"Node {result['node_id']}",
                status,
                help=result["error"] or f"Mode: {result['mode']}",
            )
            if status == "OFFLINE":
                st.caption("Connection failed in at least two consecutive polls")
            elif status == "WARNING" and result["cpu_percent"] is not None:
                st.caption(
                    f"CPU {float(result['cpu_percent']):.1f}% "
                    f"(threshold: >80%)"
                )
            elif status == "WARNING":
                st.caption("Waiting for a successful recovery poll")
            else:
                st.caption(f"Mode: {result['mode']}")

            st.write(
                f"CPU: **{result['cpu_percent']:.1f}%**"
                if result["cpu_percent"] is not None
                else "CPU: **N/A**"
            )
            st.write(
                f"RAM: **{result['memory_mb']:.1f} MB**"
                if result["memory_mb"] is not None
                else "RAM: **N/A**"
            )
            st.write(f"HTTP: **{result['response_ms']:.1f} ms**")

            if result["simulated"]:
                st.warning(
                    "SIMULATED data: CPU and RAM are artificial. "
                    "HTTP time and availability are real.",
                    icon="\u26a0\ufe0f",
                )

    st.subheader("CPU history")
    cpu_frames = [
        chart_dataframe(node_id, "cpu_percent")
        for node_id in urls
    ]
    cpu_frames = [frame for frame in cpu_frames if not frame.empty]
    if cpu_frames:
        st.line_chart(pd.concat(cpu_frames, axis=1).sort_index())
    else:
        st.info("Waiting for CPU measurements.")

    st.subheader("RAM history")
    ram_frames = [
        chart_dataframe(node_id, "memory_mb")
        for node_id in urls
    ]
    ram_frames = [frame for frame in ram_frames if not frame.empty]
    if ram_frames:
        st.line_chart(pd.concat(ram_frames, axis=1).sort_index())
    else:
        st.info("Waiting for RAM measurements.")

    st.subheader("HTTP response time history")
    http_frames = [
        chart_dataframe(node_id, "response_ms")
        for node_id in urls
    ]
    http_frames = [frame for frame in http_frames if not frame.empty]
    if http_frames:
        st.line_chart(pd.concat(http_frames, axis=1).sort_index())
    else:
        st.info("Waiting for response-time measurements.")

    combined = combined_history_dataframe()
    if not combined.empty:
        csv = combined[CSV_COLUMNS].to_csv(index=False, na_rep="")
        st.download_button(
            "Download history CSV",
            data=csv,
            file_name="monitoring_history.csv",
            mime="text/csv",
        )


st.title("Distributed System Monitoring")
st.caption(
    "Pull-based local prototype. Simulated values are labeled by the node API "
    "and are marked here whenever available."
)

if st.button("Refresh now"):
    st.rerun()

monitoring_fragment()
