# -*- coding: utf-8 -*-
"""
main_v2.py — Corrected pipeline (per professor's review):
  1. Log-return as stationary target
  2. Rolling fine-tune for LSTM (symmetric with ARIMA rolling)
  3. HMM phase-lag analysis figure
"""
import os, sys, json, time
import numpy as np

BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
RESULTS_V2    = os.path.join(BASE_DIR, "outputs", "results_v2.json")
os.makedirs(os.path.join(BASE_DIR, "outputs"), exist_ok=True)
sys.path.insert(0, BASE_DIR)

import data_prep
import hmm_regime
import ms_lstm_model_v2 as model_v2
import evaluate_v2 as ev2


class NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.integer,)): return int(obj)
        if isinstance(obj, (np.floating,)): return float(obj)
        if isinstance(obj, np.ndarray): return obj.tolist()
        return super().default(obj)


def main():
    t0 = time.time()
    print("="*70)
    print("OIL PRICE PREDICTION – PIPELINE v2 (methodologically corrected)")
    print("="*70)

    # 1. Data (reuse existing processed CSV if available)
    train, test, df_all, data_stats = data_prep.prepare_all()

    # 2. HMM (same as v1 — regime detection unchanged)
    train_r, test_r, df_r, hmm_stats = hmm_regime.run_hmm(train, test, df_all)

    # 3. Models v2
    model_results = model_v2.train_all_models(train, test, train_r, test_r)

    # 4. Evaluation v2
    #    Attach regime info to test for phase-lag plot
    eval_results = ev2.evaluate_all(model_results, test_r)

    # 5. HMM transition matrix stickiness report
    import pickle
    hmm_pkl = os.path.join(BASE_DIR, "data", "hmm_model.pkl")
    stickiness = {}
    if os.path.exists(hmm_pkl):
        with open(hmm_pkl, "rb") as f:
            hmm_obj = pickle.load(f)["model"]
        A = hmm_obj.transmat_
        stickiness = {f"P_{i}{i}": float(A[i, i]) for i in range(3)}
        print("\nHMM Transition Matrix Diagonal (stickiness):")
        for k, v in stickiness.items():
            print(f"  {k} = {v:.4f}  {'⚠ HIGH (>0.97)' if v > 0.97 else 'OK'}")

    # 6. Summary
    print("\n" + "═"*70)
    print("FINAL RESULTS v2  (log-return target + rolling fine-tune)")
    print("═"*70)
    hdr = f"{'Model':<22} {'RMSE($)':>8} {'MAE($)':>8} {'MAPE%':>7} {'DA%':>7} {'RMSE_ret':>10}"
    print(hdr); print("─"*70)
    for mk, lbl in ev2.MODEL_LABELS.items():
        if mk not in eval_results: continue
        m = eval_results[mk]["overall"]
        print(f"{lbl:<22} {m['rmse']:8.3f} {m['mae']:8.3f} {m['mape']:7.2f} "
              f"{m['da']:7.2f} {m['rmse_ret']:10.6f}")
    print("─"*70)

    print("\nCrisis vs Calm RMSE:")
    for mk, lbl in ev2.MODEL_LABELS.items():
        if mk not in eval_results: continue
        for period, cm in eval_results[mk].get("crisis", {}).items():
            print(f"  [{lbl}] {period}: RMSE={cm['rmse']:.3f}")

    # 7. Save
    output = {
        "version": "v2",
        "methodology_fixes": [
            "Target changed from Close price to log_return (stationary)",
            "LSTM uses rolling fine-tune every 30 test days (symmetric with ARIMA)",
            "HMM phase lag analysed and visualised in fig11_hmm_phase_lag.png",
        ],
        "data":       data_stats,
        "hmm":        hmm_stats,
        "hmm_stickiness": stickiness,
        "evaluation": eval_results,
        "runtime_s":  round(time.time()-t0, 1),
    }
    with open(RESULTS_V2, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, cls=NumpyEncoder, ensure_ascii=False)
    print(f"\nResults → {RESULTS_V2}")
    print(f"Runtime : {round(time.time()-t0,0):.0f}s")
    return output


if __name__ == "__main__":
    main()
