import pandas as pd
import numpy as np
import torch
import pickle
from sklearn.metrics import classification_report, confusion_matrix
from ml.model import PodFailureRNN
from ml.train import make_sequences, FEATURE_COLS, SEQ_LEN
from torch.utils.data import DataLoader
from ml.train import PodDataset

LABELS = ["stable", "degrading", "crash"]

def evaluate():
    df = pd.read_csv("data/labeled_dataset.csv").dropna(subset=FEATURE_COLS + ["label_code"])

    with open("ml/checkpoints/scaler.pkl", "rb") as f:
        scaler = pickle.load(f)

    df[FEATURE_COLS] = scaler.transform(df[FEATURE_COLS])
    X, y = make_sequences(df, SEQ_LEN)

    model = PodFailureRNN(input_size=len(FEATURE_COLS))
    model.load_state_dict(torch.load("ml/checkpoints/best_model.pt"))
    model.eval()

    ds = PodDataset(X, y)
    dl = DataLoader(ds, batch_size=64)

    all_preds, all_true = [], []
    with torch.no_grad():
        for xb, yb in dl:
            preds = model(xb).argmax(dim=1)
            all_preds.extend(preds.numpy())
            all_true.extend(yb.numpy())

    print("\n=== Classification Report ===")
    print(classification_report(all_true, all_preds, target_names=LABELS))
    print("\n=== Confusion Matrix ===")
    print(confusion_matrix(all_true, all_preds))

    # Lead time analysis: how early do we detect a crash before it happens?
    print("\n=== Lead Time Analysis ===")
    df_eval = df.iloc[SEQ_LEN:].reset_index(drop=True)
    df_eval["pred"] = all_preds
    df_eval["true"] = all_true

    crash_starts = df_eval[df_eval["true"] == 2].index.tolist()
    lead_times = []
    for crash_idx in crash_starts:
        # Look back to find first prediction of crash
        window = df_eval.iloc[max(0, crash_idx-20):crash_idx]
        early_pred = window[window["pred"] == 2]
        if not early_pred.empty:
            lead_steps = crash_idx - early_pred.index[0]
            lead_times.append(lead_steps * 5)  # 5s per step

    if lead_times:
        print(f"  Average lead time: {np.mean(lead_times):.1f}s")
        print(f"  Min lead time:     {np.min(lead_times):.1f}s")
        print(f"  Max lead time:     {np.max(lead_times):.1f}s")

if __name__ == "__main__":
    evaluate()