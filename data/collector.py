import requests
import pandas as pd
import time
from datetime import datetime
import os

PROMETHEUS_URL = "http://localhost:9090"

METRICS = {
    "cpu_usage": 'rate(container_cpu_usage_seconds_total{namespace="pod-failure-lab"}[1m])',
    "memory_usage": 'container_memory_usage_bytes{namespace="pod-failure-lab"}',
    "memory_limit": 'container_spec_memory_limit_bytes{namespace="pod-failure-lab"}',
    "disk_read_bytes": 'rate(container_fs_reads_bytes_total{namespace="pod-failure-lab"}[1m])',
    "disk_write_bytes": 'rate(container_fs_writes_bytes_total{namespace="pod-failure-lab"}[1m])',
    "network_rx_bytes": 'rate(container_network_receive_bytes_total{namespace="pod-failure-lab"}[1m])',
    "network_tx_bytes": 'rate(container_network_transmit_bytes_total{namespace="pod-failure-lab"}[1m])',
    "network_rx_errors": 'rate(container_network_receive_errors_total{namespace="pod-failure-lab"}[1m])',
    "network_tx_errors": 'rate(container_network_transmit_errors_total{namespace="pod-failure-lab"}[1m])',
    "restarts": 'kube_pod_container_status_restarts_total{namespace="pod-failure-lab"}',
    "throttled_cpu": 'rate(container_cpu_cfs_throttled_seconds_total{namespace="pod-failure-lab"}[1m])',
    "oom_events": 'kube_pod_container_status_last_terminated_reason{namespace="pod-failure-lab",reason="OOMKilled"}',
    "pod_ready": 'kube_pod_status_ready{namespace="pod-failure-lab"}',
    "container_running": 'kube_pod_container_status_running{namespace="pod-failure-lab"}',
}

def query_metric(metric_name, promql):
    try:
        resp = requests.get(f"{PROMETHEUS_URL}/api/v1/query", params={"query": promql}, timeout=5)
        data = resp.json()
        if data["status"] == "success" and data["data"]["result"]:
            val = float(data["data"]["result"][0]["value"][1])
            return val
    except Exception:
        pass
    return 0.0

def collect_snapshot():
    row = {"timestamp": datetime.utcnow().isoformat()}
    for name, promql in METRICS.items():
        row[name] = query_metric(name, promql)
    return row

def collect_loop(duration_seconds=3600, interval_seconds=5, output_file="data/raw_metrics.csv"):
    os.makedirs("data", exist_ok=True)
    rows = []
    end_time = time.time() + duration_seconds
    print(f"Collecting metrics for {duration_seconds}s into {output_file}")

    try:
        while time.time() < end_time:
            snapshot = collect_snapshot()
            rows.append(snapshot)
            print(f"  [{snapshot['timestamp']}] cpu={snapshot['cpu_usage']:.4f} mem={snapshot['memory_usage']/1e6:.1f}MB")

            # Save every 50 rows so data is never lost
            if len(rows) % 50 == 0:
                pd.DataFrame(rows).to_csv(output_file, index=False)

            time.sleep(interval_seconds)
    except KeyboardInterrupt:
        print("\nStopped by user.")

    df = pd.DataFrame(rows)
    df.to_csv(output_file, index=False)
    print(f"Saved {len(rows)} rows to {output_file}")
    return df

if __name__ == "__main__":
    collect_loop(duration_seconds=3600, interval_seconds=5)