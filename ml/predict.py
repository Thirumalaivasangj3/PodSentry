import torch
import pickle
import numpy as np
import time
import requests
from collections import deque
from ml.model import PodFailureRNN
from ml.train import FEATURE_COLS, SEQ_LEN
from data.collector import query_metric, METRICS

LABELS = {0: "STABLE", 1: "DEGRADING", 2: "CRASH IMMINENT"}
COLORS = {0: "\033[32m", 1: "\033[33m", 2: "\033[31m"}
RESET  = "\033[0m"

def load_model():
    with open("ml/checkpoints/scaler.pkl", "rb") as f:
        scaler = pickle.load(f)
    model = PodFailureRNN(input_size=len(FEATURE_COLS))
    model.load_state_dict(torch.load("ml/checkpoints/best_model.pt"))
    model.eval()
    return model, scaler

def collect_one():
    row = []
    for name in FEATURE_COLS:
        promql = METRICS.get(name, "")
        row.append(query_metric(name, promql) if promql else 0.0)
    return row

def run_live():
    model, scaler = load_model()
    buffer = deque(maxlen=SEQ_LEN)
    print("Live prediction started. Collecting window...")

    while True:
        raw = collect_one()
        scaled = scaler.transform([raw])[0]
        buffer.append(scaled)

        if len(buffer) == SEQ_LEN:
            X = torch.tensor([list(buffer)], dtype=torch.float32)
            with torch.no_grad():
                logits = model(X)
                probs  = torch.softmax(logits, dim=1)[0]
                pred   = logits.argmax(dim=1).item()

            label = LABELS[pred]
            color = COLORS[pred]
            print(f"{color}[{pred}] {label}{RESET} | "
                  f"stable={probs[0]:.2f} degrad={probs[1]:.2f} crash={probs[2]:.2f}")

            if pred == 2:
                print(f"{COLORS[2]}⚠️  ALERT: Pod crash predicted in ~30-60s{RESET}")

        time.sleep(5)

if __name__ == "__main__":
    run_live()