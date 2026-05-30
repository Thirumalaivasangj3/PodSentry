import subprocess
import time
import yaml
import json
import os
from datetime import datetime

NAMESPACE = "pod-failure-lab"
POD_NAME = "stress-target"
LOG_FILE = "data/stress_log.jsonl"

os.makedirs("data", exist_ok=True)

def run_scenario(scenario):
    name = scenario["name"]
    label = scenario["label"]
    cmd = scenario["command"]
    duration = scenario["duration"]

    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Running: {name} (label={label})")

    # Log scenario start
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps({
            "scenario": name,
            "label": label,
            "start_ts": datetime.utcnow().isoformat(),
            "end_ts": None
        }) + "\n")

    # Exec into pod and run stress command
    kubectl_cmd = [
        "kubectl", "exec", "-n", NAMESPACE, POD_NAME,
        "--", "sh", "-c", cmd
    ]
    try:
        proc = subprocess.Popen(kubectl_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(duration)
        proc.terminate()
    except Exception as e:
        print(f"  Error: {e}")

    # Wait for pod to recover if it crashed
    time.sleep(15)
    print(f"  Done: {name}")

def main():
    with open("stress/scenarios.yaml") as f:
        config = yaml.safe_load(f)

    scenarios = config["scenarios"]
    print(f"Running {len(scenarios)} scenarios...")

    for scenario in scenarios:
        run_scenario(scenario)

    print("\nAll scenarios complete. Data logged to data/stress_log.jsonl")

if __name__ == "__main__":
    main()