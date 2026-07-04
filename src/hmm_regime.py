"""
hmm_regime.py
Custom Gaussian HMM (Baum-Welch + Viterbi) for oil price regime detection.
3 states: 0=Normal, 1=Mild Crisis, 2=Severe Crisis  (sorted by volatility after training).
"""
import os
import json
import pickle
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import multivariate_normal
from scipy.special import logsumexp
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
FIG_DIR   = os.path.join(BASE_DIR, "outputs", "figures")
DATA_DIR  = os.path.join(BASE_DIR, "data")
HMM_PKL   = os.path.join(DATA_DIR, "hmm_model.pkl")

N_STATES     = 3
STATE_NAMES  = ["Normal", "Mild Crisis", "Severe Crisis"]
STATE_COLORS = ["#2ca02c", "#ff7f0e", "#d62728"]

CRISIS_PERIODS = {
    "Financial Crisis 2008": ("2008-09-01", "2009-03-31"),
    "COVID-19 2020":         ("2020-01-20", "2020-12-31"),
    "Ukraine War 2022":      ("2022-02-24", "2022-12-31"),
    "Israel-Hamas 2023":     ("2023-10-07", "2024-06-30"),
}


class GaussianHMM:
    """Multivariate Gaussian HMM trained by Baum-Welch EM (vectorised, log-space)."""

    def __init__(self, n_states=3, n_iter=150, tol=1e-5, random_state=42):
        self.n_states = n_states
        self.n_iter   = n_iter
        self.tol      = tol
        self.rs       = random_state
        self.log_likelihood_history = []

    # ── initialisation ────────────────────────────────────────────────────────
    def _init(self, X):
        T, d = X.shape
        self.n_features = d

        self.startprob_ = np.ones(self.n_states) / self.n_states

        # Sticky transition matrix (high self-loop probability)
        A = np.full((self.n_states, self.n_states), 0.05 / (self.n_states - 1))
        np.fill_diagonal(A, 0.90)
        self.transmat_ = A / A.sum(axis=1, keepdims=True)

        km = KMeans(n_clusters=self.n_states, random_state=self.rs, n_init=20, max_iter=500)
        labels = km.fit_predict(X)
        self.means_ = km.cluster_centers_.copy()
        self.covars_ = []
        for k in range(self.n_states):
            mask = labels == k
            if mask.sum() > 1:
                cov = np.cov(X[mask].T) + 1e-6 * np.eye(d)
            else:
                cov = np.eye(d) * 0.1
            if d == 1:
                cov = np.atleast_2d(cov)
            self.covars_.append(cov)
        self.covars_ = np.array(self.covars_)

    # ── emission log-probabilities ────────────────────────────────────────────
    def _log_emit(self, X):
        """Return log B matrix of shape (T, K)."""
        T = X.shape[0]
        log_B = np.zeros((T, self.n_states))
        for k in range(self.n_states):
            try:
                rv = multivariate_normal(
                    mean=self.means_[k], cov=self.covars_[k], allow_singular=True
                )
                log_B[:, k] = rv.logpdf(X)
            except Exception:
                log_B[:, k] = -1e15
        return log_B

    # ── forward / backward (vectorised) ───────────────────────────────────────
    def _forward(self, log_B):
        T, K = log_B.shape
        log_A = np.log(self.transmat_ + 1e-300)
        log_a = np.zeros((T, K))
        log_a[0] = np.log(self.startprob_ + 1e-300) + log_B[0]
        for t in range(1, T):
            log_a[t] = logsumexp(log_a[t-1, :, None] + log_A, axis=0) + log_B[t]
        return log_a

    def _backward(self, log_B):
        T, K = log_B.shape
        log_A = np.log(self.transmat_ + 1e-300)
        log_b = np.zeros((T, K))
        for t in range(T - 2, -1, -1):
            log_b[t] = logsumexp(log_A + log_B[t+1] + log_b[t+1], axis=1)
        return log_b

    # ── E-step ────────────────────────────────────────────────────────────────
    def _estep(self, X):
        log_B = self._log_emit(X)
        log_a = self._forward(log_B)
        log_b = self._backward(log_B)
        ll    = logsumexp(log_a[-1])

        log_g = log_a + log_b
        log_g -= logsumexp(log_g, axis=1, keepdims=True)
        gamma  = np.exp(log_g)   # (T, K)

        log_A  = np.log(self.transmat_ + 1e-300)
        # xi[t, i, j] = P(s_t=i, s_{t+1}=j | X) — vectorised over t
        lxi   = (log_a[:-1, :, None]
                 + log_A[None, :, :]
                 + (log_B[1:] + log_b[1:])[:, None, :]
                 - ll)
        xi    = np.exp(lxi)      # (T-1, K, K)
        return gamma, xi, ll

    # ── M-step ────────────────────────────────────────────────────────────────
    def _mstep(self, X, gamma, xi):
        K, d = self.n_states, self.n_features
        self.startprob_ = gamma[0] / (gamma[0].sum() + 1e-300)

        xi_sum = xi.sum(axis=0)  # (K, K)
        self.transmat_ = xi_sum / (xi_sum.sum(axis=1, keepdims=True) + 1e-300)

        gsum = gamma.sum(axis=0) + 1e-300  # (K,)
        for k in range(K):
            w = gamma[:, k]               # (T,)
            self.means_[k] = (w @ X) / w.sum()
            diff = X - self.means_[k]     # (T, d)
            self.covars_[k] = (w[:, None, None] * diff[:, :, None] * diff[:, None, :]).sum(0) / w.sum()
            self.covars_[k] += 1e-6 * np.eye(d)

    # ── public API ────────────────────────────────────────────────────────────
    def fit(self, X):
        self._init(X)
        prev_ll = -np.inf
        for it in range(self.n_iter):
            gamma, xi, ll = self._estep(X)
            self.log_likelihood_history.append(ll)
            if abs(ll - prev_ll) < self.tol:
                print(f"  HMM converged at iteration {it+1:3d}  LL={ll:.4f}")
                break
            prev_ll = ll
            self._mstep(X, gamma, xi)
        else:
            print(f"  HMM reached max iterations ({self.n_iter})  LL={ll:.4f}")
        self.log_likelihood_ = ll
        self._sort_states_by_volatility()
        return self

    def _sort_states_by_volatility(self):
        """Re-order states: 0=lowest vol (Normal), 2=highest vol (Severe Crisis)."""
        vols = np.array([np.trace(self.covars_[k]) for k in range(self.n_states)])
        order = np.argsort(vols)
        self.means_   = self.means_[order]
        self.covars_  = self.covars_[order]
        perm_matrix   = np.eye(self.n_states)[order]
        self.transmat_ = perm_matrix @ self.transmat_ @ perm_matrix.T
        self.startprob_ = self.startprob_[order]
        print(f"  State order by volatility: {order}")

    def decode(self, X):
        """Viterbi algorithm – returns integer state array (T,)."""
        log_B  = self._log_emit(X)
        T, K   = log_B.shape
        log_A  = np.log(self.transmat_ + 1e-300)
        log_d  = np.zeros((T, K))
        psi    = np.zeros((T, K), dtype=int)
        log_d[0] = np.log(self.startprob_ + 1e-300) + log_B[0]
        for t in range(1, T):
            scores    = log_d[t-1, :, None] + log_A   # (K, K)
            psi[t]    = scores.argmax(axis=0)
            log_d[t]  = scores.max(axis=0) + log_B[t]
        states = np.zeros(T, dtype=int)
        states[-1] = log_d[-1].argmax()
        for t in range(T - 2, -1, -1):
            states[t] = psi[t+1, states[t+1]]
        return states

    def predict_proba(self, X):
        """Smoothed posterior state probabilities (T, K)."""
        log_B  = self._log_emit(X)
        log_a  = self._forward(log_B)
        log_b  = self._backward(log_B)
        log_g  = log_a + log_b
        log_g -= logsumexp(log_g, axis=1, keepdims=True)
        return np.exp(log_g)

    def score(self, X):
        log_B = self._log_emit(X)
        log_a = self._forward(log_B)
        return float(logsumexp(log_a[-1]))


# ── HMM pipeline ──────────────────────────────────────────────────────────────

def run_hmm(train: pd.DataFrame, test: pd.DataFrame, df_all: pd.DataFrame):
    print("\n" + "=" * 60)
    print("HMM REGIME DETECTION")
    print("=" * 60)

    # Feature preparation – standardise on train statistics
    feat_cols = ["log_return", "vol_20"]
    scaler_hmm = StandardScaler()
    X_train = scaler_hmm.fit_transform(train[feat_cols].values)
    X_test  = scaler_hmm.transform(test[feat_cols].values)

    # Filter df_all to the same date range as train+test to avoid length mismatch
    df_study = df_all.loc[train.index[0]:].copy()
    X_all    = scaler_hmm.transform(df_study[feat_cols].values)

    print(f"Training HMM on {X_train.shape[0]} observations, {X_train.shape[1]} features …")
    hmm = GaussianHMM(n_states=N_STATES, n_iter=200, tol=1e-5)
    hmm.fit(X_train)

    # Decode on full study window (train+test as one continuous sequence)
    all_states   = hmm.decode(X_all)
    all_proba    = hmm.predict_proba(X_all)
    train_states = all_states[:len(train)]
    test_states  = all_states[len(train): len(train) + len(test)]

    # Attach regime labels to dataframes
    train_r = train.copy()
    test_r  = test.copy()
    df_r    = df_study.copy()
    train_r["regime"] = train_states
    test_r["regime"]  = test_states
    df_r["regime"]    = all_states
    for k in range(N_STATES):
        df_r[f"prob_s{k}"] = all_proba[:, k]

    _print_regime_stats(df_r, all_states)
    overlap = _compute_crisis_overlap(df_r)
    figs = _plot_regimes(df_r, train)
    _plot_hmm_convergence(hmm)
    _plot_transition_matrix(hmm)

    # Save model
    with open(HMM_PKL, "wb") as f:
        pickle.dump({"model": hmm, "scaler": scaler_hmm, "feat_cols": feat_cols}, f)

    results = {
        "n_states": N_STATES,
        "log_likelihood": hmm.log_likelihood_,
        "train_state_counts": {STATE_NAMES[k]: int((train_states == k).sum()) for k in range(N_STATES)},
        "test_state_counts":  {STATE_NAMES[k]: int((test_states  == k).sum()) for k in range(N_STATES)},
        "crisis_overlap": overlap,
        "state_means": hmm.means_.tolist(),
        "figures": figs,
    }
    return train_r, test_r, df_r, results


def _print_regime_stats(df_r, all_states):
    print("\nRegime statistics (full period):")
    for k in range(N_STATES):
        mask = all_states == k
        sub  = df_r.loc[mask]
        print(f"  {STATE_NAMES[k]:20s}: {mask.sum():5d} days  "
              f"mean price={sub['Close'].mean():.1f}  "
              f"mean vol20={sub['vol_20'].mean():.4f}")


def _compute_crisis_overlap(df_r: pd.DataFrame) -> dict:
    overlap = {}
    for name, (s, e) in CRISIS_PERIODS.items():
        try:
            sub = df_r.loc[s:e]
            if len(sub) == 0:
                continue
            crisis_days = (sub["regime"] >= 1).sum()   # states 1 or 2 = any crisis
            total_days  = len(sub)
            pct = 100 * crisis_days / total_days
            overlap[name] = {
                "total_days":  int(total_days),
                "crisis_days": int(crisis_days),
                "overlap_pct": float(round(pct, 1)),
                "state_counts": {STATE_NAMES[k]: int((sub["regime"] == k).sum()) for k in range(N_STATES)},
            }
            print(f"  {name}: {pct:.1f}% days in crisis state  ({crisis_days}/{total_days})")
        except Exception as ex:
            print(f"  {name}: overlap calc failed – {ex}")
    return overlap


def _plot_regimes(df_r: pd.DataFrame, train: pd.DataFrame) -> dict:
    figs = {}

    # ── figure 3: regime overlay on price ─────────────────────────────────────
    fig, axes = plt.subplots(2, 1, figsize=(16, 8), sharex=True)

    ax = axes[0]
    ax.plot(df_r.index, df_r["Close"], lw=0.7, color="steelblue", label="WTI Close")
    for k in range(N_STATES):
        mask = df_r["regime"] == k
        ax.fill_between(df_r.index, df_r["Close"].min(), df_r["Close"].max(),
                        where=mask, alpha=0.20, color=STATE_COLORS[k], label=STATE_NAMES[k])
    ax.axvline(train.index[-1], color="black", lw=1, ls="--", label="Train/Test boundary")
    ax.set_ylabel("WTI Price (USD/bbl)")
    ax.set_title("HMM Regime Detection on WTI Crude Oil Price (2008–2026)")
    ax.legend(fontsize=8, ncol=4, loc="upper right")
    ax.grid(alpha=0.3)

    ax2 = axes[1]
    for k in range(N_STATES):
        ax2.plot(df_r.index, df_r[f"prob_s{k}"], lw=0.7,
                 color=STATE_COLORS[k], label=f"P({STATE_NAMES[k]})")
    ax2.set_ylabel("State Probability")
    ax2.set_title("Smoothed Posterior State Probabilities")
    ax2.legend(fontsize=8, loc="upper right")
    ax2.grid(alpha=0.3)

    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig03_regimes.png")
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    figs["regimes"] = out
    print(f"Saved: {out}")

    # ── figure 4: discrete state bar ──────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(16, 2.5))
    colors_mapped = [STATE_COLORS[s] for s in df_r["regime"]]
    ax.bar(df_r.index, 1, width=1, color=colors_mapped, align="center")
    ax.set_yticks([])
    ax.set_title("HMM Regime State Sequence")
    # legend patches
    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=STATE_COLORS[k], label=STATE_NAMES[k]) for k in range(N_STATES)]
    ax.legend(handles=legend_elements, loc="upper right", fontsize=9)
    ax.grid(False)
    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig04_regime_bar.png")
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    figs["regime_bar"] = out
    print(f"Saved: {out}")

    return figs


def _plot_hmm_convergence(hmm: GaussianHMM):
    if not hmm.log_likelihood_history:
        return
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(hmm.log_likelihood_history, color="steelblue", lw=1.5)
    ax.set_xlabel("EM Iteration")
    ax.set_ylabel("Log-Likelihood")
    ax.set_title("HMM Baum-Welch Convergence")
    ax.grid(alpha=0.3)
    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig05_hmm_convergence.png")
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved: {out}")


def _plot_transition_matrix(hmm: GaussianHMM):
    fig, ax = plt.subplots(figsize=(5, 4))
    im = ax.imshow(hmm.transmat_, vmin=0, vmax=1, cmap="Blues")
    ax.set_xticks(range(N_STATES)); ax.set_yticks(range(N_STATES))
    ax.set_xticklabels(STATE_NAMES, rotation=30, ha="right")
    ax.set_yticklabels(STATE_NAMES)
    for i in range(N_STATES):
        for j in range(N_STATES):
            ax.text(j, i, f"{hmm.transmat_[i,j]:.3f}", ha="center", va="center", fontsize=9)
    plt.colorbar(im, ax=ax)
    ax.set_title("HMM Transition Matrix")
    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig06_transition_matrix.png")
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved: {out}")
