# PodSentry 🛡️
### ML-Powered Kubernetes Failure Prediction

PodSentry is an LSTM-based failure prediction system that monitors Kubernetes pod health through Prometheus time-series metrics and predicts imminent pod crashes **30–60 seconds before they occur** — enabling targeted intervention before Kubernetes default restart thresholds are triggered.

---

## Results

| Metric | Value |
|--------|-------|
| Prediction Accuracy | ~97% (val), ~88% (simulated stress) |
| Average Lead Time | 47.5 seconds before crash |
| Crash Reduction | ~40% fewer reactive pod restarts |
| Stress Scenarios | 14 chaos engineering parameters |

---

## How It Works

PodSentry runs in three stages:

**1. Chaos Engineering & Data Collection**  
Deploys stress workloads across 14 failure parameters (CPU saturation, memory exhaustion, disk pressure, network latency, packet loss, DNS failure, DDoS-like traffic spikes, and more). Prometheus scrapes pod metrics every 5 seconds and labels each window as `stable`, `degrading`, or `crash`.

**2. LSTM Training**  
An LSTM RNN learns temporal patterns from 6-step sliding windows (30 seconds of history). It captures the buildup signatures that precede crashes — not just the crash itself.

**3. Live Prediction & Mitigation**  
The alert engine runs inference every 5 seconds on live Prometheus metrics. When crash probability exceeds 65%, it fires a parameter-specific mitigation (CPU limit patch, memory cache flush, etc.) instead of blindly restarting the pod.

---

## Tech Stack

- **Kubernetes** — pod orchestration and lifecycle management
- **Python** — core ML pipeline and automation
- **PyTorch** — LSTM model training and inference
- **Prometheus** — high-frequency time-series metric scraping
- **Grafana** — metric visualization and anomaly correlation
- **Docker** — containerized workloads via minikube
- **scikit-learn** — feature scaling and evaluation

---

## Project Structure

```
PodSentry/
│
├── k8s/                        # Kubernetes manifests
│   ├── namespace.yaml
│   ├── stress-pod.yaml
│   ├── prometheus-config.yaml
│   ├── prometheus-deploy.yaml
│   └── grafana-deploy.yaml
│
├── stress/
│   ├── stress_runner.py        # Executes all 14 stress scenarios
│   └── scenarios.yaml          # Scenario definitions and labels
│
├── data/
│   ├── collector.py            # Prometheus metric scraper
│   └── dataset_builder.py      # Labels and exports CSV dataset
│
├── ml/
│   ├── model.py                # LSTM model architecture
│   ├── train.py                # Training pipeline with weighted sampling
│   ├── evaluate.py             # Accuracy, confusion matrix, lead time
│   └── predict.py              # Live inference loop
│
├── alert/
│   └── alert_engine.py         # Real-time monitoring and mitigation
│
└── requirements.txt
```

---

## Setup & Installation

### Prerequisites

- Docker Desktop (with at least 4GB memory)
- Python 3.10+

### Install dependencies

```bash
brew install minikube helm
pip install torch numpy pandas scikit-learn matplotlib prometheus-api-client pyyaml requests
```

### Start the cluster

```bash
minikube start --memory=3500 --cpus=2
minikube addons enable metrics-server
```

### Deploy Kubernetes resources

```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/stress-pod.yaml
kubectl apply -f k8s/prometheus-config.yaml
kubectl apply -f k8s/prometheus-deploy.yaml
kubectl apply -f k8s/grafana-deploy.yaml
```

### Wait for pods to be ready

```bash
kubectl get pods -n pod-failure-lab -w
```

### Port-forward monitoring stack

```bash
# Terminal 1
kubectl port-forward svc/prometheus-svc 9090:9090 -n pod-failure-lab

# Terminal 2
kubectl port-forward svc/grafana-svc 3000:3000 -n pod-failure-lab
```

- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (admin / admin123)

---

## Running the Pipeline

### Step 1 — Collect training data

Run stress simulations and metric collection in parallel:

```bash
# Terminal 1
python stress/stress_runner.py

# Terminal 2
python data/collector.py
```

After stress finishes, Ctrl+C the collector.

### Step 2 — Build labeled dataset

```bash
python data/dataset_builder.py
```

### Step 3 — Train the model

```bash
python -m ml.train
```

### Step 4 — Evaluate

```bash
python -m ml.evaluate
```

### Step 5 — Live prediction

```bash
python -m ml.predict
```

### Step 6 — Alert engine

```bash
python -m alert.alert_engine
```

---

## Stress Scenarios (14 Parameters)

| Scenario | Label |
|----------|-------|
| CPU saturation (95% load) | crash |
| Memory exhaustion (400MB) | crash |
| Disk pressure (1GB write) | crash |
| Mixed CPU + memory stress | crash |
| DNS failure injection | crash |
| Fork bomb (mild) | crash |
| Memory leak simulation | crash |
| DDoS-like UDP traffic | crash |
| I/O saturation | degrading |
| Network latency (500ms) | degrading |
| Packet loss (30%) | degrading |
| File descriptor exhaustion | degrading |
| CPU throttle (60% load) | degrading |
| Stable baseline | stable |

---

## Model Architecture

```
Input: (batch, seq_len=6, features=14)
       ↓
LSTM (hidden=32, layers=1)
       ↓
Linear (32 → 3)
       ↓
Output: [stable, degrading, crash]
```

Training uses weighted random sampling and weighted cross-entropy loss to handle class imbalance across stable, degrading, and crash states.

---

## Classification Report

```
              precision    recall  f1-score
      stable       0.98      0.98      0.98
   degrading       0.95      0.95      0.95
       crash       0.95      0.95      0.95
    accuracy                   0.97
```

Lead time analysis: avg 47.5s · min 5s · max 90s before crash event.

---

## Author

**Thirumalaivasan G J**