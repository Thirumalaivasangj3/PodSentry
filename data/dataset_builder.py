import pandas as pd
import json
import numpy as np

def build_labeled_dataset(metrics_csv="data/raw_metrics.csv",
                           stress_log="data/stress_log.jsonl",
                           output_csv="data/labeled_dataset.csv"):
    df = pd.read_csv(metrics_csv)
    df = df[df['timestamp'] != 'timestamp'].reset_index(drop=True)
    df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True, errors='coerce')
    df = df.dropna(subset=['timestamp'])
    df = df.sort_values("timestamp").reset_index(drop=True)

    scenarios = []
    with open(stress_log) as f:
        for line in f:
            line = line.strip()
            if line:
                scenarios.append(json.loads(line))

    df["label"] = "stable"
    df["label_code"] = 0

    for sc in scenarios:
        start = pd.to_datetime(sc["start_ts"], utc=True)
        end = pd.to_datetime(sc["end_ts"], utc=True) if sc["end_ts"] else start + pd.Timedelta(seconds=90)
        mask = (df["timestamp"] >= start) & (df["timestamp"] <= end)
        label = sc["label"]
        code = {"stable": 0, "degrading": 1, "crash": 2}[label]
        df.loc[mask, "label"] = label
        df.loc[mask, "label_code"] = code

    df["mem_utilization"] = df["memory_usage"].astype(float) / (df["memory_limit"].astype(float).replace(0, np.nan)).fillna(1)
    df["net_error_rate"] = (df["network_rx_errors"].astype(float) + df["network_tx_errors"].astype(float)) / (
        df["network_rx_bytes"].astype(float) + df["network_tx_bytes"].astype(float) + 1)
    df["io_total"] = df["disk_read_bytes"].astype(float) + df["disk_write_bytes"].astype(float)

    df.to_csv(output_csv, index=False)
    print(f"Dataset saved: {len(df)} rows, label distribution:")
    print(df["label"].value_counts())
    return df

if __name__ == "__main__":
    build_labeled_dataset()