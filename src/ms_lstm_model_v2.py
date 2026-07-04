# -*- coding: utf-8 -*-
"""
ms_lstm_model_v2.py  —  Methodologically corrected version.

Changes vs v1:
  1. Target = log_return (stationary) instead of Close price.
     Price is reconstructed after prediction via P_{t+1} = P_t * exp(pred_ret).
  2. Rolling fine-tuning: every RETRAIN_INTERVAL test days the LSTM weights are
     updated with FINETUNE_EPOCHS epochs on the most recent FINETUNE_WINDOW days.
     This gives LSTM the same adaptive advantage ARIMA gets from rolling one-step.
  3. ARIMA evaluation unchanged (still rolling one-step, as before).
  Now the comparison is methodologically symmetric.
"""
import os, pickle, warnings
import numpy as np, pandas as pd
import torch, torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from sklearn.preprocessing import MinMaxScaler
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from statsmodels.tsa.arima.model import ARIMA
warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FIG_DIR  = os.path.join(BASE_DIR, "outputs", "figures")
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(FIG_DIR, exist_ok=True)

# ── Hyper-parameters ───────────────────────────────────────────────────────────
SEQ_LEN          = 30
HIDDEN           = 64
N_LAYERS         = 2
DROPOUT          = 0.2
BATCH_SIZE       = 64
EPOCHS           = 80
LR               = 1e-3
PATIENCE         = 15
N_STATES         = 3
RETRAIN_INTERVAL = 30    # fine-tune LSTM every this many test steps
FINETUNE_EPOCHS  = 8     # epochs per fine-tune update
FINETUNE_WINDOW  = 90    # how many recent days to use for fine-tuning

# Features fed to the LSTM (log_return is now the TARGET too)
LSTM_FEATURES = ["log_return", "vol_20", "vol_60", "ma_5", "ma_20", "ma_60",
                 "ma_ratio_5_20", "rsi_14"]
TARGET_COL    = "log_return"   # ← stationary target


# ── Dataset ───────────────────────────────────────────────────────────────────
class OilDataset(Dataset):
    def __init__(self, X, y):
        self.X = torch.tensor(X, dtype=torch.float32)
        self.y = torch.tensor(y, dtype=torch.float32)
    def __len__(self):  return len(self.y)
    def __getitem__(self, i): return self.X[i], self.y[i]


def build_sequences(features: np.ndarray, targets: np.ndarray, seq_len=SEQ_LEN):
    X, y = [], []
    for i in range(seq_len, len(features)):
        X.append(features[i - seq_len: i])
        y.append(targets[i])
    return np.array(X, dtype=np.float32), np.array(y, dtype=np.float32)


def build_ms_sequences(features, targets, regimes, n_states=N_STATES, seq_len=SEQ_LEN):
    X_raw, y = build_sequences(features, targets, seq_len)
    reg = regimes[seq_len:].astype(int)
    one_hot     = np.eye(n_states, dtype=np.float32)[reg]
    one_hot_seq = np.tile(one_hot[:, None, :], (1, seq_len, 1))
    return np.concatenate([X_raw, one_hot_seq], axis=-1), y


# ── Model ─────────────────────────────────────────────────────────────────────
class LSTMModel(nn.Module):
    def __init__(self, input_size, hidden=HIDDEN, n_layers=N_LAYERS, dropout=DROPOUT):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden, n_layers,
                            batch_first=True,
                            dropout=dropout if n_layers > 1 else 0.0)
        self.fc = nn.Sequential(nn.Linear(hidden, 32), nn.ReLU(), nn.Linear(32, 1))
    def forward(self, x):
        out, _ = self.lstm(x)
        return self.fc(out[:, -1, :]).squeeze(-1)


# ── Training helpers ──────────────────────────────────────────────────────────
def train_lstm(model, loader, val_loader, epochs=EPOCHS, lr=LR,
               patience=PATIENCE, label="model"):
    device = torch.device("cpu")
    model  = model.to(device)
    opt    = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=1e-5)
    sched  = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, "min", factor=0.5, patience=5)
    crit   = nn.MSELoss()
    best_val, best_w, no_imp = np.inf, None, 0
    history = []
    for ep in range(1, epochs + 1):
        model.train()
        tl = []
        for xb, yb in loader:
            opt.zero_grad()
            loss = crit(model(xb.to(device)), yb.to(device))
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            tl.append(loss.item())
        model.eval()
        vl_vals = []
        with torch.no_grad():
            for xb, yb in val_loader:
                vl_vals.append(crit(model(xb.to(device)), yb.to(device)).item())
        tl, vl = np.mean(tl), np.mean(vl_vals)
        sched.step(vl)
        history.append({"epoch": ep, "train_loss": tl, "val_loss": vl})
        if vl < best_val:
            best_val = vl; best_w = {k: v.clone() for k, v in model.state_dict().items()}; no_imp = 0
        else:
            no_imp += 1
            if no_imp >= patience:
                print(f"    [{label}] Early stop ep={ep}"); break
        if ep % 20 == 0:
            print(f"    [{label}] Epoch {ep:3d}  train={tl:.6f}  val={vl:.6f}")
    if best_w: model.load_state_dict(best_w)
    return history


def fine_tune(model, X_buf, y_buf, epochs=FINETUNE_EPOCHS, lr=LR*0.3):
    """Quick fine-tune on recent buffer data (no val split needed)."""
    if len(y_buf) < SEQ_LEN + 5:
        return
    device = torch.device("cpu")
    model.train()
    ds  = OilDataset(X_buf, y_buf)
    dl  = DataLoader(ds, batch_size=min(32, len(ds)), shuffle=True)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    crit = nn.MSELoss()
    for _ in range(epochs):
        for xb, yb in dl:
            opt.zero_grad()
            loss = crit(model(xb.to(device)), yb.to(device))
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()


def predict_single(model, x_seq: np.ndarray) -> float:
    model.eval()
    with torch.no_grad():
        inp = torch.tensor(x_seq[None], dtype=torch.float32)
        return float(model(inp).item())


# ── ARIMA rolling ─────────────────────────────────────────────────────────────
def run_arima(train_ret: np.ndarray, test_ret: np.ndarray, order=(2,1,2)):
    print(f"  ARIMA{order} rolling … ", end="")
    history = list(train_ret)
    preds   = []
    for t, actual in enumerate(test_ret):
        try:
            fc = float(ARIMA(history, order=order).fit().forecast(1)[0])
        except Exception:
            fc = history[-1]
        preds.append(fc)
        history.append(actual)
        if (t+1) % 200 == 0: print(t+1, end=" ", flush=True)
    print(f"\n  ARIMA done ({len(preds)} forecasts)")
    return np.array(preds, dtype=np.float32)


# ── Main pipeline ─────────────────────────────────────────────────────────────
def train_all_models(train: pd.DataFrame, test: pd.DataFrame,
                     train_r: pd.DataFrame, test_r:  pd.DataFrame):
    print("\n" + "="*60 + "\nMODEL TRAINING  (v2: log-return target + rolling fine-tune)\n" + "="*60)

    # Scale features (fit on train only)
    feat_scaler = MinMaxScaler()
    train_scaled = feat_scaler.fit_transform(train[LSTM_FEATURES].values)
    test_scaled  = feat_scaler.transform(test[LSTM_FEATURES].values)

    # Use raw (unscaled) log returns as target to avoid inverse-transform
    # compounding errors that send cumsum → -inf and exp(cumsum) → 0.
    train_tgt = train[TARGET_COL].values.astype(np.float32)   # raw log returns
    test_tgt  = test[TARGET_COL].values.astype(np.float32)

    # Prices for reconstruction
    train_close = train["Close"].values
    test_close  = test["Close"].values
    train_ret_raw = train_tgt
    test_ret_raw  = test_tgt

    train_regimes = train_r["regime"].values
    test_regimes  = test_r["regime"].values

    # Validation split (last 10% of train)
    n_val = max(SEQ_LEN+1, int(0.10*len(train_scaled)))
    tr_feat, val_feat = train_scaled[:-n_val], train_scaled[-n_val:]
    tr_tgt,  val_tgt  = train_tgt[:-n_val],   train_tgt[-n_val:]
    tr_reg,  val_reg  = train_regimes[:-n_val], train_regimes[-n_val:]

    results = {}

    # ── 1. Vanilla LSTM  (with rolling fine-tune) ─────────────────────────────
    print("\n[1/3] Vanilla LSTM  (rolling fine-tune every 30 test days)")
    n_feat  = len(LSTM_FEATURES)
    Xtr, ytr = build_sequences(tr_feat, tr_tgt)
    Xvl, yvl = build_sequences(val_feat, val_tgt)

    vanilla = LSTMModel(input_size=n_feat)
    hist_v  = train_lstm(vanilla,
                         DataLoader(OilDataset(Xtr, ytr), BATCH_SIZE, shuffle=True),
                         DataLoader(OilDataset(Xvl, yvl), BATCH_SIZE),
                         label="VanillaLSTM")

    # Rolling prediction with periodic fine-tune
    preds_v_ret = []
    # Accumulate sliding history of (scaled features, scaled target)
    all_feat_so_far = list(train_scaled)
    all_tgt_so_far  = list(train_tgt)
    for t in range(len(test_scaled)):
        # Sequence for this step
        seq = np.array(all_feat_so_far[-SEQ_LEN:], dtype=np.float32)
        pred_s = predict_single(vanilla, seq)
        preds_v_ret.append(pred_s)
        # Update history
        all_feat_so_far.append(test_scaled[t])
        all_tgt_so_far.append(test_tgt[t])
        # Fine-tune every RETRAIN_INTERVAL steps
        if (t+1) % RETRAIN_INTERVAL == 0:
            buf_feat = np.array(all_feat_so_far[-FINETUNE_WINDOW:], dtype=np.float32)
            buf_tgt  = np.array(all_tgt_so_far[-FINETUNE_WINDOW:],  dtype=np.float32)
            Xbuf, ybuf = build_sequences(buf_feat, buf_tgt)
            fine_tune(vanilla, Xbuf, ybuf)

    # Predictions are already in raw log_return space (no inverse transform needed)
    preds_v_ret = np.array(preds_v_ret, dtype=np.float32)
    # Reconstruct prices: P_{t+1} = P_t * exp(r_pred)
    preds_v_price = test_close[0] * np.exp(np.cumsum(preds_v_ret))
    actual_price  = test_close[1: len(preds_v_price)+1]   # shifted 1 step
    actual_ret    = test_ret_raw[:len(preds_v_ret)]

    results["vanilla_lstm"] = {
        "pred_returns":  preds_v_ret.tolist(),
        "pred_prices":   preds_v_price.tolist(),
        "actual_prices": actual_price.tolist(),
        "actual_returns": actual_ret.tolist(),
        "history": hist_v,
        "test_dates": [str(d.date()) for d in test.index[1:len(preds_v_price)+1]],
    }
    print(f"    Vanilla LSTM done. Predicted {len(preds_v_ret)} returns.")

    # ── 2. MS-LSTM  (regime-conditioned, with rolling fine-tune) ─────────────
    print("\n[2/3] MS-LSTM  (regime-conditioned + rolling fine-tune)")
    ms_in = n_feat + N_STATES
    Xtr_ms, ytr_ms = build_ms_sequences(tr_feat, tr_tgt, tr_reg)
    Xvl_ms, yvl_ms = build_ms_sequences(val_feat, val_tgt, val_reg)

    ms_model = LSTMModel(input_size=ms_in)
    hist_ms  = train_lstm(ms_model,
                          DataLoader(OilDataset(Xtr_ms, ytr_ms), BATCH_SIZE, shuffle=True),
                          DataLoader(OilDataset(Xvl_ms, yvl_ms), BATCH_SIZE),
                          label="MS-LSTM")

    all_feat_ms  = list(train_scaled)
    all_tgt_ms   = list(train_tgt)
    all_reg_ms   = list(train_regimes)
    preds_ms_ret = []
    for t in range(len(test_scaled)):
        feat_seq = np.array(all_feat_ms[-SEQ_LEN:],  dtype=np.float32)
        reg_seq  = np.array(all_reg_ms[-SEQ_LEN:],   dtype=int)
        oh       = np.eye(N_STATES, dtype=np.float32)[reg_seq]
        seq_ms   = np.concatenate([feat_seq, oh], axis=-1)
        pred_s   = predict_single(ms_model, seq_ms)
        preds_ms_ret.append(pred_s)
        all_feat_ms.append(test_scaled[t])
        all_tgt_ms.append(test_tgt[t])
        all_reg_ms.append(test_regimes[t])
        if (t+1) % RETRAIN_INTERVAL == 0:
            buf_feat = np.array(all_feat_ms[-FINETUNE_WINDOW:], dtype=np.float32)
            buf_tgt  = np.array(all_tgt_ms[-FINETUNE_WINDOW:],  dtype=np.float32)
            buf_reg  = np.array(all_reg_ms[-FINETUNE_WINDOW:],  dtype=int)
            Xbuf_ms, ybuf_ms = build_ms_sequences(buf_feat, buf_tgt, buf_reg)
            fine_tune(ms_model, Xbuf_ms, ybuf_ms)

    preds_ms_ret = np.array(preds_ms_ret, dtype=np.float32)
    preds_ms_price = test_close[0] * np.exp(np.cumsum(preds_ms_ret))

    results["ms_lstm"] = {
        "pred_returns":  preds_ms_ret.tolist(),
        "pred_prices":   preds_ms_price.tolist(),
        "actual_prices": actual_price.tolist(),
        "actual_returns": actual_ret.tolist(),
        "history": hist_ms,
        "test_dates": results["vanilla_lstm"]["test_dates"],
    }
    print(f"    MS-LSTM done.")

    # ── 3. ARIMA  (rolling one-step, unchanged — baseline) ────────────────────
    print("\n[3/3] ARIMA(2,1,2) rolling one-step on log returns")
    arima_ret = run_arima(train_ret_raw, test_ret_raw, order=(2, 1, 2))
    arima_ret = arima_ret[:len(actual_price)]
    arima_price = test_close[0] * np.exp(np.cumsum(arima_ret))

    results["arima"] = {
        "pred_returns":  arima_ret.tolist(),
        "pred_prices":   arima_price.tolist(),
        "actual_prices": actual_price.tolist(),
        "actual_returns": actual_ret[:len(arima_ret)].tolist(),
        "test_dates": results["vanilla_lstm"]["test_dates"][:len(arima_ret)],
    }

    # Save models and scalers
    torch.save(vanilla.state_dict(),  os.path.join(DATA_DIR, "vanilla_lstm_v2.pt"))
    torch.save(ms_model.state_dict(), os.path.join(DATA_DIR, "ms_lstm_v2.pt"))
    with open(os.path.join(DATA_DIR, "scalers_v2.pkl"), "wb") as f:
        pickle.dump({"feat": feat_scaler}, f)

    _plot_histories(hist_v, hist_ms)
    return results


def _plot_histories(hist_v, hist_ms):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    for ax, hist, title in zip(axes, [hist_v, hist_ms],
                                ["Vanilla LSTM (v2) – Log Return", "MS-LSTM (v2) – Log Return"]):
        ep = [h["epoch"] for h in hist]
        ax.plot(ep, [h["train_loss"] for h in hist], label="Train MSE")
        ax.plot(ep, [h["val_loss"]   for h in hist], label="Val MSE")
        ax.set_title(title); ax.set_xlabel("Epoch"); ax.legend(); ax.grid(alpha=0.3)
    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig07_training_history_v2.png")
    plt.savefig(out, dpi=150, bbox_inches="tight"); plt.close()
    print(f"Saved: {out}")
