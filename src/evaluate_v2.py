# -*- coding: utf-8 -*-
"""
evaluate_v2.py  —  Evaluation for log-return model with price reconstruction.
Metrics computed on reconstructed prices (for interpretability) AND on log returns.
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FIG_DIR  = os.path.join(BASE_DIR, "outputs", "figures")
OUT_DIR  = os.path.join(BASE_DIR, "outputs")

CRISIS_PERIODS_TEST = {
    "Ukraine War 2022":  ("2022-02-24", "2022-12-31"),
    "Israel-Hamas 2023": ("2023-10-07", "2024-06-30"),
}
MODEL_LABELS = {"arima": "ARIMA(2,1,2)", "vanilla_lstm": "Vanilla LSTM (v2)",
                "ms_lstm": "MS-LSTM (v2)"}
MODEL_COLORS = {"arima": "#9467bd", "vanilla_lstm": "#1f77b4", "ms_lstm": "#d62728"}


def rmse(a, p):  return float(np.sqrt(np.mean((np.array(a)-np.array(p))**2)))
def mae(a, p):   return float(np.mean(np.abs(np.array(a)-np.array(p))))
def mape(a, p):
    a, p = np.array(a, float), np.array(p, float)
    return float(np.mean(np.abs((a-p)/(np.abs(a)+1e-6)))*100)
def da(a, p):
    a, p = np.array(a, float), np.array(p, float)
    return float(np.mean(np.sign(np.diff(a)) == np.sign(np.diff(p)))*100)

def all_metrics(actual_price, pred_price, actual_ret, pred_ret, label=""):
    r  = {"rmse": rmse(actual_price, pred_price),
          "mae":  mae(actual_price,  pred_price),
          "mape": mape(actual_price, pred_price),
          "da":   da(actual_price,   pred_price),
          "rmse_ret": rmse(actual_ret, pred_ret),
          "mae_ret":  mae(actual_ret,  pred_ret)}
    if label:
        print(f"    {label:25s} RMSE=${r['rmse']:.3f}  MAE=${r['mae']:.3f}  "
              f"MAPE={r['mape']:.2f}%  DA={r['da']:.2f}%  "
              f"RMSE_ret={r['rmse_ret']:.5f}")
    return r


def evaluate_all(model_results: dict, test: pd.DataFrame) -> dict:
    print("\n" + "="*60 + "\nEVALUATION (v2 – price reconstructed from log-return)\n" + "="*60)
    evaluation = {}
    for mk, label in MODEL_LABELS.items():
        res = model_results.get(mk)
        if not res: continue
        dates    = pd.to_datetime(res["test_dates"])
        ap       = np.array(res["actual_prices"])
        pp       = np.array(res["pred_prices"])
        ar       = np.array(res["actual_returns"])
        pr       = np.array(res["pred_returns"])
        n        = min(len(ap), len(pp), len(ar), len(pr), len(dates))
        ap,pp,ar,pr,dates = ap[:n],pp[:n],ar[:n],pr[:n],dates[:n]

        print(f"\n  {label}:")
        ev = {"overall": all_metrics(ap, pp, ar, pr, "Overall")}
        ev["crisis"], ev["calm"] = {}, {}
        crisis_mask = np.zeros(n, dtype=bool)
        for name, (s, e) in CRISIS_PERIODS_TEST.items():
            mask = (dates >= s) & (dates <= e)
            if mask.sum() == 0: continue
            ev["crisis"][name] = all_metrics(ap[mask], pp[mask], ar[mask], pr[mask], f"  {name}")
            crisis_mask |= mask
        calm_mask = ~crisis_mask
        if calm_mask.sum() > 0:
            ev["calm"]["non_crisis"] = all_metrics(ap[calm_mask], pp[calm_mask],
                                                    ar[calm_mask], pr[calm_mask], "  Calm")
        evaluation[mk] = ev

    _print_table(evaluation)
    _plot_predictions(model_results)
    _plot_comparison(evaluation)
    _plot_crisis_bar(evaluation)
    _plot_hmm_phase_lag(test)
    return evaluation


def _print_table(ev):
    print("\n" + "─"*78)
    print(f"{'Model':<22} {'RMSE($)':>8} {'MAE($)':>8} {'MAPE%':>7} {'DA%':>7} {'RMSE_ret':>10}")
    print("─"*78)
    for mk, lbl in MODEL_LABELS.items():
        if mk not in ev: continue
        m = ev[mk]["overall"]
        print(f"{lbl:<22} {m['rmse']:8.3f} {m['mae']:8.3f} {m['mape']:7.2f} "
              f"{m['da']:7.2f} {m['rmse_ret']:10.6f}")
    print("─"*78)


def _plot_predictions(model_results):
    for mk, lbl in MODEL_LABELS.items():
        res = model_results.get(mk)
        if not res: continue
        dates = pd.to_datetime(res["test_dates"])
        ap    = np.array(res["actual_prices"])
        pp    = np.array(res["pred_prices"])
        n     = min(len(dates), len(ap), len(pp))
        dates, ap, pp = dates[:n], ap[:n], pp[:n]

        fig, axes = plt.subplots(2, 1, figsize=(16, 8), sharex=True,
                                 gridspec_kw={"height_ratios": [3, 1]})
        ax = axes[0]
        ax.plot(dates, ap, color="steelblue", lw=0.8, label="Actual WTI")
        ax.plot(dates, pp, color=MODEL_COLORS[mk], lw=0.9, ls="--",
                label=f"{lbl} Forecast (reconstructed from log-return)")
        for name, (s, e) in CRISIS_PERIODS_TEST.items():
            ax.axvspan(s, e, alpha=0.10, color="red")
        ax.set_ylabel("WTI Price (USD/bbl)")
        ax.set_title(f"{lbl} – Reconstructed Price Forecast vs Actual\n"
                     f"(v2: target=log_return + rolling fine-tune every 30 days)")
        ax.legend(fontsize=8); ax.grid(alpha=0.3)

        ax2 = axes[1]
        ax2.bar(dates, pp - ap, color=MODEL_COLORS[mk], alpha=0.5, width=1)
        ax2.axhline(0, color="black", lw=0.8)
        ax2.set_ylabel("Error ($)"); ax2.set_xlabel("Date"); ax2.grid(alpha=0.3)

        plt.tight_layout()
        out = os.path.join(FIG_DIR, f"fig08v2_pred_{mk}.png")
        plt.savefig(out, dpi=150, bbox_inches="tight"); plt.close()
        print(f"Saved: {out}")


def _plot_comparison(ev):
    metrics = ["rmse", "mae", "mape", "da"]
    labels  = ["RMSE ($/bbl)", "MAE ($/bbl)", "MAPE (%)", "Directional Accuracy (%)"]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for ax, mk_key, ml in zip(axes.flatten(), metrics, labels):
        vals   = [ev[k]["overall"][mk_key] for k in MODEL_LABELS if k in ev]
        lbls   = [MODEL_LABELS[k] for k in MODEL_LABELS if k in ev]
        colors = [MODEL_COLORS[k] for k in MODEL_LABELS if k in ev]
        bars   = ax.bar(lbls, vals, color=colors, alpha=0.85, edgecolor="white")
        ax.set_title(ml); ax.set_ylabel(ml)
        for bar in bars:
            ax.text(bar.get_x()+bar.get_width()/2, bar.get_height(),
                    f"{bar.get_height():.3f}", ha="center", va="bottom",
                    fontsize=9, fontweight="bold")
        ax.grid(axis="y", alpha=0.3)
        ax.tick_params(axis="x", labelrotation=15)
    plt.suptitle("Model Performance – v2 (log-return target + rolling fine-tune)\n"
                 "Test Set 2022–2026", fontsize=11, fontweight="bold")
    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig10v2_metrics.png")
    plt.savefig(out, dpi=150, bbox_inches="tight"); plt.close()
    print(f"Saved: {out}")


def _plot_crisis_bar(ev):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, metric, ylabel in zip(axes, ["rmse", "mape"], ["RMSE ($/bbl)", "MAPE (%)"]):
        models, crisis_, calm_ = [], [], []
        for mk, lbl in MODEL_LABELS.items():
            if mk not in ev: continue
            models.append(lbl)
            cv = [v[metric] for v in ev[mk].get("crisis", {}).values()]
            mv = [v[metric] for v in ev[mk].get("calm", {}).values()]
            crisis_.append(np.mean(cv) if cv else 0)
            calm_.append(np.mean(mv) if mv else 0)
        x = np.arange(len(models)); w = 0.35
        b1 = ax.bar(x-w/2, calm_,   w, label="Calm",   color="steelblue", alpha=0.8)
        b2 = ax.bar(x+w/2, crisis_, w, label="Crisis", color="tomato",    alpha=0.8)
        ax.set_xticks(x); ax.set_xticklabels(models, rotation=15, ha="right")
        ax.set_ylabel(ylabel); ax.set_title(f"{ylabel}: Crisis vs Calm (v2)")
        ax.legend(); ax.grid(axis="y", alpha=0.3)
        for bar in b1+b2:
            ax.text(bar.get_x()+bar.get_width()/2, bar.get_height(),
                    f"{bar.get_height():.2f}", ha="center", va="bottom", fontsize=7)
    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig09v2_crisis.png")
    plt.savefig(out, dpi=150, bbox_inches="tight"); plt.close()
    print(f"Saved: {out}")


def _plot_hmm_phase_lag(test: pd.DataFrame):
    """
    Fix 3: Visualise HMM stickiness / phase lag.
    Plot regime probability over time with actual price shocks overlaid.
    Highlight the lag between price shock onset and HMM regime switch.
    """
    if "regime" not in test.columns:
        return
    fig, axes = plt.subplots(2, 1, figsize=(16, 8), sharex=True)

    ax1 = axes[0]
    ax1.plot(test.index, test["Close"], color="steelblue", lw=0.8, label="WTI Price")
    crisis_events = {
        "Ukraine War\n(2022-02-24)": "2022-02-24",
        "Israel-Hamas\n(2023-10-07)": "2023-10-07",
    }
    for name, dt in crisis_events.items():
        if dt in test.index.strftime("%Y-%m-%d").tolist() or \
           pd.Timestamp(dt) >= test.index[0]:
            ax1.axvline(pd.Timestamp(dt), color="red", lw=1.5, ls="--", alpha=0.7)
            ax1.text(pd.Timestamp(dt), test["Close"].max()*0.95, name,
                     fontsize=7, color="red", ha="center")
    ax1.set_ylabel("WTI Price ($/bbl)")
    ax1.set_title("HMM Phase Lag Analysis: Stickiness of Regime Transitions\n"
                  "(High diagonal P_ii > 0.97 → slow response to shocks)")
    ax1.grid(alpha=0.3); ax1.legend()

    ax2 = axes[1]
    colors = {"Normal": "#2ca02c", "Mild Crisis": "#ff7f0e", "Severe Crisis": "#d62728"}
    regime_map = {0: "Normal", 1: "Mild Crisis", 2: "Severe Crisis"}
    for k, name in regime_map.items():
        if f"prob_s{k}" in test.columns:
            ax2.plot(test.index, test[f"prob_s{k}"], lw=0.8,
                     color=list(colors.values())[k], label=name)
    for dt in crisis_events.values():
        ax2.axvline(pd.Timestamp(dt), color="red", lw=1.5, ls="--", alpha=0.7)
    ax2.set_ylabel("Posterior State Probability")
    ax2.set_title("HMM Posterior Probabilities — Note lag after vertical crisis lines")
    ax2.legend(fontsize=8); ax2.grid(alpha=0.3)
    ax2.set_ylim(0, 1.05)

    # Annotation box
    ax2.text(0.02, 0.85,
             "Structural issue: HMM detects crisis only\n"
             "after several days of sustained volatility.\n"
             "This phase lag reduces MS-LSTM accuracy\nat shock onset.",
             transform=ax2.transAxes, fontsize=8,
             bbox=dict(boxstyle="round", facecolor="lightyellow", alpha=0.8))

    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig11_hmm_phase_lag.png")
    plt.savefig(out, dpi=150, bbox_inches="tight"); plt.close()
    print(f"Saved: {out}")
