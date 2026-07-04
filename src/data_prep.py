"""
data_prep.py
Load WTI daily price data, compute features, and produce train/test splits.
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.preprocessing import MinMaxScaler
import pickle

# ── paths ──────────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
DATA_DIR   = os.path.join(BASE_DIR, "data")
OUT_DIR    = os.path.join(BASE_DIR, "outputs")
FIG_DIR    = os.path.join(OUT_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

RAW_CSV    = os.path.join(DATA_DIR, "wti_github_datasets.csv")
PROCESSED  = os.path.join(DATA_DIR, "wti_processed.csv")
SCALER_PKL = os.path.join(DATA_DIR, "feature_scaler.pkl")

# ── temporal boundaries ────────────────────────────────────────────────────────
DATA_START  = "2008-01-01"
TRAIN_END   = "2021-12-31"
TEST_START  = "2022-01-01"

# ── known crisis periods for evaluation overlap analysis ───────────────────────
CRISIS_PERIODS = {
    "Financial Crisis 2008": ("2008-09-01", "2009-03-31"),
    "COVID-19 2020":         ("2020-01-20", "2020-12-31"),
    "Ukraine War 2022":      ("2022-02-24", "2022-12-31"),
    "Israel-Hamas 2023":     ("2023-10-07", "2024-06-30"),
}


def load_raw(path: str = RAW_CSV) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["Date"])
    df = df.rename(columns={"Price": "Close"})
    df = df.dropna(subset=["Close"])
    # FRED encodes missing as "." — already filtered by dropna after coerce
    df["Close"] = pd.to_numeric(df["Close"], errors="coerce")
    df = df.dropna(subset=["Close"])
    df = df.set_index("Date").sort_index()
    df = df[~df.index.duplicated(keep="last")]
    return df


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["log_return"]    = np.log(df["Close"] / df["Close"].shift(1))
    df["vol_20"]        = df["log_return"].rolling(20).std()   # 20-day rolling vol
    df["vol_60"]        = df["log_return"].rolling(60).std()   # 60-day rolling vol
    df["ma_5"]          = df["Close"].rolling(5).mean()
    df["ma_20"]         = df["Close"].rolling(20).mean()
    df["ma_60"]         = df["Close"].rolling(60).mean()
    df["ma_ratio_5_20"] = df["ma_5"] / df["ma_20"]             # momentum proxy
    df["rsi_14"]        = _rsi(df["Close"], 14)
    df = df.dropna()
    return df


def _rsi(series: pd.Series, window: int = 14) -> pd.Series:
    delta = series.diff()
    gain  = delta.clip(lower=0).rolling(window).mean()
    loss  = (-delta.clip(upper=0)).rolling(window).mean()
    rs    = gain / (loss + 1e-9)
    return 100 - (100 / (1 + rs))


def split(df: pd.DataFrame):
    df = df.loc[DATA_START:]
    train = df.loc[:TRAIN_END]
    test  = df.loc[TEST_START:]
    print(f"Train: {train.index[0].date()} → {train.index[-1].date()}  ({len(train)} days)")
    print(f"Test : {test.index[0].date()}  → {test.index[-1].date()}   ({len(test)} days)")
    return train, test


def make_scalers(train: pd.DataFrame, feature_cols: list):
    scaler = MinMaxScaler()
    scaler.fit(train[feature_cols].values)
    return scaler


def plot_price(df: pd.DataFrame, train_end: str = TRAIN_END):
    fig, ax = plt.subplots(figsize=(14, 5))
    ax.plot(df.index, df["Close"], color="steelblue", lw=0.8, label="WTI Close ($/bbl)")
    ax.axvline(pd.Timestamp(train_end), color="gray", ls="--", lw=1.2, label="Train/Test Split")
    # shade crisis periods
    colors = ["#FF4444", "#FF8800", "#AA00FF", "#0088FF"]
    for (name, (s, e)), c in zip(CRISIS_PERIODS.items(), colors):
        ax.axvspan(s, e, alpha=0.12, color=c, label=name)
    ax.set_title("WTI Crude Oil Daily Price – 2008 to 2026\n(Source: datahub.io/core/oil-prices, accessed 2026-07-02)")
    ax.set_ylabel("Price (USD/bbl)")
    ax.legend(fontsize=7, ncol=3, loc="upper right")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig01_wti_price.png")
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved: {out}")
    return out


def plot_features(df: pd.DataFrame):
    fig, axes = plt.subplots(3, 1, figsize=(14, 9), sharex=True)
    axes[0].plot(df.index, df["log_return"], color="steelblue", lw=0.5)
    axes[0].set_ylabel("Log Return")
    axes[0].set_title("WTI Daily Log Return")
    axes[0].axhline(0, color="black", lw=0.5)

    axes[1].plot(df.index, df["vol_20"], color="darkorange", lw=0.8, label="20-day Vol")
    axes[1].plot(df.index, df["vol_60"], color="darkred",   lw=0.8, label="60-day Vol")
    axes[1].set_ylabel("Rolling Volatility")
    axes[1].set_title("Rolling Volatility")
    axes[1].legend(fontsize=8)

    axes[2].plot(df.index, df["Close"],  color="steelblue", lw=0.8, label="Close")
    axes[2].plot(df.index, df["ma_20"],  color="orange",    lw=0.8, label="MA20")
    axes[2].plot(df.index, df["ma_60"],  color="red",       lw=0.8, label="MA60")
    axes[2].set_ylabel("Price (USD/bbl)")
    axes[2].set_title("Price with Moving Averages")
    axes[2].legend(fontsize=8)

    for ax in axes:
        ax.grid(True, alpha=0.3)
    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig02_features.png")
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved: {out}")
    return out


def prepare_all():
    print("=" * 60)
    print("DATA PREPARATION")
    print("=" * 60)
    df_raw = load_raw()
    df     = add_features(df_raw)
    df.to_csv(PROCESSED)
    print(f"Processed data: {len(df)} rows  ({df.index[0].date()} – {df.index[-1].date()})")

    train, test = split(df)

    # HMM features (standardised separately)
    hmm_features = ["log_return", "vol_20"]
    # LSTM features (price-based)
    lstm_features = ["Close", "log_return", "vol_20", "vol_60", "ma_5", "ma_20", "ma_60"]

    scaler_hmm  = make_scalers(train, hmm_features)
    scaler_lstm = make_scalers(train, lstm_features)

    with open(SCALER_PKL, "wb") as f:
        pickle.dump({"hmm": scaler_hmm, "lstm": scaler_lstm,
                     "hmm_features": hmm_features,
                     "lstm_features": lstm_features}, f)

    fig1 = plot_price(df)
    fig2 = plot_features(df.loc[DATA_START:])

    stats = {
        "n_total": len(df),
        "n_train": len(train),
        "n_test":  len(test),
        "date_range": f"{df.index[0].date()} – {df.index[-1].date()}",
        "train_range": f"{train.index[0].date()} – {train.index[-1].date()}",
        "test_range":  f"{test.index[0].date()} – {test.index[-1].date()}",
        "price_mean":  float(df["Close"].mean()),
        "price_std":   float(df["Close"].std()),
        "price_min":   float(df["Close"].min()),
        "price_max":   float(df["Close"].max()),
        "source_url":  "https://raw.githubusercontent.com/datasets/oil-prices/main/data/wti-daily.csv",
        "access_date": "2026-07-02",
        "figures": {"price": fig1, "features": fig2},
    }
    return train, test, df, stats


if __name__ == "__main__":
    prepare_all()
