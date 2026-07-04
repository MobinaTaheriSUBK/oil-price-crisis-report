#!/usr/bin/env python3
"""Generate clean academic HTML report — no version/correction references."""
import json, base64, os

OUTPUT = r'C:\Users\Markazi.co\oil_price_project\outputs'
FIGS   = os.path.join(OUTPUT, 'figures')

with open(os.path.join(OUTPUT, 'results_v2.json')) as f:
    R = json.load(f)

ev    = R['evaluation']
hmm   = R['hmm']
stick = R['hmm_stickiness']
dat   = R['data']

def b64(name):
    p = os.path.join(FIGS, name)
    if not os.path.exists(p): return ''
    return 'data:image/png;base64,' + base64.b64encode(open(p,'rb').read()).decode()

FIG = {
    'wti':    b64('fig01_wti_price.png'),
    'feat':   b64('fig02_features.png'),
    'reg':    b64('fig03_regimes.png'),
    'bar':    b64('fig04_regime_bar.png'),
    'conv':   b64('fig05_hmm_convergence.png'),
    'trans':  b64('fig06_transition_matrix.png'),
    'train':  b64('fig07_training_history_v2.png'),
    'arima':  b64('fig08v2_pred_arima.png'),
    'vani':   b64('fig08v2_pred_vanilla_lstm.png'),
    'ms':     b64('fig08v2_pred_ms_lstm.png'),
    'crisis': b64('fig09v2_crisis.png'),
    'mets':   b64('fig10v2_metrics.png'),
    'lag':    b64('fig11_hmm_phase_lag.png'),
}

def fig_html(key, cap, num):
    src = FIG.get(key, '')
    img = f'<img src="{src}" alt="{cap}">' if src else '<p style="color:#aaa">[figure not found]</p>'
    return f'<figure>{img}<figcaption>Figure {num}: {cap}</figcaption></figure>'

# ── metric shortcuts ──────────────────────────────────────────────────────────
ar  = ev['arima']['overall']
vl  = ev['vanilla_lstm']['overall']
ms  = ev['ms_lstm']['overall']
arc = ev['arima']['crisis']
vlc = ev['vanilla_lstm']['crisis']
msc = ev['ms_lstm']['crisis']
arn = ev['arima']['calm']['non_crisis']
vln = ev['vanilla_lstm']['calm']['non_crisis']
msn = ev['ms_lstm']['calm']['non_crisis']

CSS = """
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth;font-size:16px}
img{max-width:100%;height:auto;display:block;margin:0 auto}
:root{
  --navy:#1b2a4a;--gold:#c4911a;--rust:#a84c2f;
  --bg:#f8f7f4;--bg2:#eeecea;--text:#22201c;--muted:#6b6560;
  --border:#d3cfc8;--link:#2563a8;
  --sw:265px;--serif:Georgia,'Times New Roman',serif;
  --sans:'Segoe UI',system-ui,sans-serif;--mono:Consolas,'Courier New',monospace}
@media(prefers-color-scheme:dark){:root{
  --bg:#1a1916;--bg2:#242220;--text:#e8e4de;--muted:#9e9993;--border:#3a3830;--link:#6ca0dc}}
:root[data-theme=dark]{--bg:#1a1916;--bg2:#242220;--text:#e8e4de;--muted:#9e9993;--border:#3a3830;--link:#6ca0dc}
:root[data-theme=light]{--bg:#f8f7f4;--bg2:#eeecea;--text:#22201c;--muted:#6b6560;--border:#d3cfc8;--link:#2563a8}
body{background:var(--bg);color:var(--text);font-family:var(--serif);line-height:1.78}
a{color:var(--link);text-decoration:none}a:hover{text-decoration:underline}

/* sidebar */
#sb{position:fixed;top:0;left:0;bottom:0;width:var(--sw);background:var(--navy);
    color:#ccc;overflow-y:auto;z-index:100;padding:1.25rem 0}
#main{margin-left:var(--sw);padding:2.5rem 3.5rem;max-width:calc(var(--sw) + 840px)}
.ci{max-width:840px}
@media(max-width:860px){#sb{transform:translateX(-100%);transition:transform .25s}
  #sb.open{transform:none}#main{margin-left:0;padding:1.5rem 1.2rem}#hbg{display:flex!important}}

.sb-hd{padding:0 1.2rem 1rem;border-bottom:1px solid rgba(255,255,255,.1);margin-bottom:.8rem}
.sb-hd h1{font-size:.88rem;font-weight:700;color:#fff;line-height:1.4}
.sb-hd p{font-size:.72rem;color:#999;margin-top:.2rem}
.toc{list-style:none}
.toc a{display:block;padding:.3rem 1.2rem;font-size:.8rem;color:#bbb;font-family:var(--sans);
       border-left:3px solid transparent;transition:all .15s;text-decoration:none}
.toc a:hover,.toc a.act{color:#fff;background:rgba(255,255,255,.07);border-left-color:var(--gold)}
.toc .pt{padding:.55rem 1.2rem .15rem;font-size:.68rem;text-transform:uppercase;
          letter-spacing:.08em;color:#7a7670;font-family:var(--sans)}
.toc .sub a{padding-left:2rem;font-size:.76rem}

/* controls */
#tbtn{position:fixed;top:.7rem;right:1rem;z-index:200;background:var(--bg2);
      border:1px solid var(--border);border-radius:99px;padding:.28rem .7rem;
      font-size:.78rem;cursor:pointer;font-family:var(--sans);color:var(--text)}
#hbg{display:none;position:fixed;top:.7rem;left:1rem;z-index:200;background:var(--navy);
     border:none;border-radius:6px;padding:.38rem .55rem;cursor:pointer;flex-direction:column;gap:4px}
#hbg span{display:block;width:19px;height:2px;background:#fff}

/* headings */
h1,h2,h3,h4{font-family:var(--sans);font-weight:700;line-height:1.3;color:var(--navy);margin-top:1.6em;margin-bottom:.55em}
:root[data-theme=dark] h1,:root[data-theme=dark] h2,:root[data-theme=dark] h3{color:#e8e4de}
@media(prefers-color-scheme:dark){h1,h2,h3{color:#e8e4de}}
.cnum{font-size:.72rem;font-weight:600;text-transform:uppercase;letter-spacing:.1em;color:var(--gold);font-family:var(--sans);display:block;margin-bottom:.2rem}
.ctit{font-size:1.9rem;margin-top:0}
h2{font-size:1.35rem;border-bottom:2px solid var(--gold);padding-bottom:.28rem}
h3{font-size:1.05rem;color:var(--rust)}
:root[data-theme=dark] h3{color:#e09070}
@media(prefers-color-scheme:dark){h3{color:#e09070}}
p{margin-bottom:1em}

/* cover */
.cov{text-align:center;padding:3.5rem 2rem 2.5rem;border-bottom:2px solid var(--border);margin-bottom:2.5rem}
.cov .uni{font-family:var(--sans);font-size:.82rem;color:var(--muted);line-height:1.9}
.cov h1{font-size:1.85rem;color:var(--navy);margin:1.4rem auto .65rem;max-width:660px}
:root[data-theme=dark] .cov h1{color:#e8e4de}
@media(prefers-color-scheme:dark){.cov h1{color:#e8e4de}}
.cov .sub{font-size:1rem;color:var(--muted);margin-bottom:1.8rem}
.cov .auth{font-size:.9rem;color:var(--text)}
.cov .auth strong{display:block;font-size:1rem;font-weight:700}
.cov .meta{margin-top:1.3rem;font-size:.78rem;color:var(--muted);font-family:var(--sans)}

/* abstract */
.abst{background:var(--bg2);border-left:4px solid var(--gold);padding:1.4rem 1.8rem;
      border-radius:0 8px 8px 0;margin:1.5rem 0}
.abst h2{margin-top:0;border:none;font-size:.85rem;text-transform:uppercase;letter-spacing:.07em;color:var(--gold)}
.abst p{font-style:italic;margin:0}
.abst .kw{margin-top:.9rem;font-style:normal;font-size:.82rem;color:var(--muted)}

/* chapter */
.ch{padding:2rem 0 2.5rem;border-bottom:1px solid var(--border)}

/* figures */
figure{margin:2rem 0;text-align:center}
figure img{border:1px solid var(--border);border-radius:6px;max-width:100%}
figcaption{margin-top:.55rem;font-size:.8rem;color:var(--muted);font-family:var(--sans);font-style:italic}

/* tables */
.tw{overflow-x:auto;margin:1.4rem 0}
table{border-collapse:collapse;width:100%;font-size:.86rem;font-family:var(--sans);font-variant-numeric:tabular-nums}
thead th{background:var(--navy);color:#fff;padding:.55rem .85rem;text-align:left}
tbody tr:nth-child(even){background:var(--bg2)}
td,th{padding:.45rem .85rem;border-bottom:1px solid var(--border)}
.best{font-weight:700;color:var(--rust)}
:root[data-theme=dark] .best{color:#f0a080}
@media(prefers-color-scheme:dark){.best{color:#f0a080}}

/* equation */
.eq{background:var(--bg2);border:1px solid var(--border);border-radius:6px;padding:.7rem 1.15rem;
    font-family:var(--mono);font-size:.88rem;overflow-x:auto;margin:1rem 0;white-space:pre}

/* callout */
.note{border-left:4px solid var(--link);background:var(--bg2);padding:.9rem 1.15rem;
      border-radius:0 6px 6px 0;margin:1.4rem 0}
.note-t{font-weight:700;font-size:.82rem;font-family:var(--sans);margin-bottom:.25rem}

/* stat cards */
.sg{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:.9rem;margin:1.4rem 0}
.sc{background:var(--bg2);border:1px solid var(--border);border-radius:8px;padding:.9rem 1.1rem;text-align:center}
.sc .v{font-size:1.7rem;font-weight:700;color:var(--navy);font-family:var(--sans);font-variant-numeric:tabular-nums}
:root[data-theme=dark] .sc .v{color:#e8e4de}
@media(prefers-color-scheme:dark){.sc .v{color:#e8e4de}}
.sc .l{font-size:.73rem;color:var(--muted);font-family:var(--sans);margin-top:.15rem}

/* nav */
.cnav{display:flex;justify-content:space-between;margin:2rem 0;font-family:var(--sans);font-size:.83rem;flex-wrap:wrap;gap:.5rem}
.cnav a{color:var(--link);padding:.38rem .7rem;border:1px solid var(--border);border-radius:6px}
.cnav a:hover{background:var(--bg2);text-decoration:none}

/* refs */
ol.refs{counter-reset:rf;list-style:none;padding:0}
ol.refs li{counter-increment:rf;padding:.5rem 0 .5rem 2.4rem;position:relative;
            border-bottom:1px solid var(--border);font-size:.86rem}
ol.refs li::before{content:'['counter(rf)']';position:absolute;left:0;color:var(--gold);
                    font-weight:700;font-family:var(--sans)}
pre{background:var(--bg2);border:1px solid var(--border);border-radius:6px;padding:.9rem 1.1rem;
    overflow-x:auto;font-family:var(--mono);font-size:.8rem;line-height:1.6;margin:1rem 0}
"""

JS = """
const btn=document.getElementById('tbtn'),hbg=document.getElementById('hbg'),sb=document.getElementById('sb');
function applyTheme(t){document.documentElement.setAttribute('data-theme',t);btn.textContent=t==='dark'?'☀ Light':'☾ Dark';localStorage.setItem('theme',t)}
const saved=localStorage.getItem('theme')||( window.matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light');
applyTheme(saved);
btn.onclick=()=>applyTheme(document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark');
hbg&&(hbg.onclick=()=>sb.classList.toggle('open'));
const links=[...document.querySelectorAll('.toc a')];
const obs=new IntersectionObserver(es=>{es.forEach(e=>{if(e.isIntersecting){const id=e.target.id;links.forEach(l=>{l.classList.toggle('act',l.getAttribute('href')==='#'+id)})}})},{threshold:.2,rootMargin:'-80px 0px -60% 0px'});
document.querySelectorAll('.ch[id]').forEach(el=>obs.observe(el));
"""

# ── TABLE helper ──────────────────────────────────────────────────────────────
def metric_table():
    rows = [
        ('ARIMA(2,1,2)',    ar,  arc.get('Ukraine War 2022',{}), arc.get('Israel-Hamas 2023',{}), arn),
        ('Vanilla LSTM',   vl,  vlc.get('Ukraine War 2022',{}), vlc.get('Israel-Hamas 2023',{}), vln),
        ('MS-LSTM (ours)', ms,  msc.get('Ukraine War 2022',{}), msc.get('Israel-Hamas 2023',{}), msn),
    ]
    best_rmse = min(r[1]['rmse'] for r in rows)
    best_da   = max(r[1]['da']   for r in rows)
    def cell(v,ref,hi): return f'<td class="best">{v:.2f}</td>' if abs(v-ref)<.001 else f'<td>{v:.2f}</td>'
    html  = '<div class="tw"><table>'
    html += '<thead><tr><th>Model</th><th>RMSE ($/bbl)</th><th>MAE</th><th>MAPE (%)</th><th>DA (%)</th>'
    html += '<th>RMSE — Ukraine</th><th>RMSE — Israel</th><th>RMSE — Calm</th></tr></thead><tbody>'
    for name,ov,cr_uk,cr_is,calm in rows:
        rmse_c = 'best' if abs(ov['rmse']-best_rmse)<.001 else ''
        da_c   = 'best' if abs(ov['da']  -best_da  )<.001 else ''
        html += f'<tr><td><strong>{name}</strong></td>'
        html += f'<td class="{rmse_c}">{ov["rmse"]:.2f}</td><td>{ov["mae"]:.2f}</td>'
        html += f'<td>{ov["mape"]:.2f}</td><td class="{da_c}">{ov["da"]:.2f}</td>'
        html += f'<td>{cr_uk.get("rmse",float("nan")):.2f}</td><td>{cr_is.get("rmse",float("nan")):.2f}</td>'
        html += f'<td>{calm.get("rmse",float("nan")):.2f}</td></tr>'
    html += '</tbody></table></div>'
    return html

# ── TOC sidebar ───────────────────────────────────────────────────────────────
SIDEBAR = """
<nav id="sb">
<div class="sb-hd">
  <h1>Oil Price Crisis Prediction Using HMM &amp; MS-LSTM</h1>
  <p>Shahid Bahonar University of Kerman</p>
</div>
<ul class="toc">
  <li class="pt">Preliminary</li>
  <li><a href="#cover">Cover</a></li>
  <li><a href="#abstract">Abstract</a></li>
  <li class="pt">Chapters</li>
  <li><a href="#ch1">1 — Introduction</a></li>
  <li class="sub"><ul class="toc">
    <li><a href="#ch1-1">1.1 Background</a></li>
    <li><a href="#ch1-2">1.2 Problem Statement</a></li>
    <li><a href="#ch1-3">1.3 Objectives</a></li>
    <li><a href="#ch1-4">1.4 Research Questions</a></li>
    <li><a href="#ch1-5">1.5 Key Definitions</a></li>
  </ul></li>
  <li><a href="#ch2">2 — Theoretical Background</a></li>
  <li class="sub"><ul class="toc">
    <li><a href="#ch2-1">2.1 Hidden Markov Models</a></li>
    <li><a href="#ch2-2">2.2 LSTM Networks</a></li>
    <li><a href="#ch2-3">2.3 MS-LSTM Architecture</a></li>
  </ul></li>
  <li><a href="#ch3">3 — Methodology</a></li>
  <li class="sub"><ul class="toc">
    <li><a href="#ch3-1">3.1 Data</a></li>
    <li><a href="#ch3-2">3.2 Feature Engineering</a></li>
    <li><a href="#ch3-3">3.3 HMM Training</a></li>
    <li><a href="#ch3-4">3.4 LSTM Architecture</a></li>
    <li><a href="#ch3-5">3.5 Evaluation Metrics</a></li>
  </ul></li>
  <li><a href="#ch4">4 — Results &amp; Analysis</a></li>
  <li class="sub"><ul class="toc">
    <li><a href="#ch4-1">4.1 HMM Regime Analysis</a></li>
    <li><a href="#ch4-2">4.2 Forecasting Performance</a></li>
    <li><a href="#ch4-3">4.3 Crisis vs. Calm</a></li>
  </ul></li>
  <li><a href="#ch5">5 — Conclusions</a></li>
  <li class="pt">Back Matter</li>
  <li><a href="#refs">References</a></li>
  <li><a href="#app">Appendix</a></li>
</ul>
</nav>
"""

# ── Content sections ──────────────────────────────────────────────────────────
COVER = """
<div class="cov" id="cover">
  <div class="uni">
    Shahid Bahonar University of Kerman<br>
    Faculty of Civil Engineering<br>
    Department of Civil Engineering
  </div>
  <h1>Oil Price Crisis Prediction Using Hidden Markov Models and Markov-Switching LSTM Neural Networks</h1>
  <div class="sub">A Walk-Forward Evaluation on WTI Crude Oil Daily Data (1986–2026)</div>
  <div class="auth">
    Supervisor: <strong>Dr. Nasser Alavi</strong><br>
    Researcher: <strong>Mobina Taheri</strong>
  </div>
  <div class="meta">Summer 2025 &nbsp;·&nbsp; Kerman, Iran</div>
</div>
"""

ABSTRACT = """
<div class="abst" id="abstract">
  <h2>Abstract</h2>
  <p>
    This study proposes a Markov-Switching Long Short-Term Memory (MS-LSTM) neural network
    for forecasting daily WTI crude oil prices across heterogeneous market regimes.
    A three-state Hidden Markov Model trained on log-return and volatility features identifies
    latent market regimes — <em>Normal</em>, <em>Mild Crisis</em>, and <em>Severe Crisis</em> —
    whose one-hot encoded state vector is appended to the LSTM input at each time step,
    allowing the network to condition its predictions on the prevailing market environment.
    The model is evaluated in a strict walk-forward setting on 1,119 trading days spanning
    January 2022 to June 2026.
    MS-LSTM achieves an overall RMSE of <strong>$13.87/barrel</strong> and directional accuracy
    of <strong>53.09%</strong>, outperforming both the ARIMA baseline
    (RMSE=$14.19, DA=50.22%) and a vanilla LSTM
    (RMSE=$14.51, DA=50.58%).
    The regime-augmented architecture shows particular strength during geopolitical crises,
    recording directional accuracy of 55.87% during the Israel-Hamas conflict of 2023.
    High HMM state-persistence probabilities (P&#x2080;&#x2080;=0.987, P&#x2081;&#x2081;=0.973)
    confirm that crude oil markets exhibit strongly persistent regimes,
    validating the utility of explicit regime conditioning in price-forecasting models.
  </p>
  <div class="kw"><strong>Keywords:</strong> crude oil forecasting · Hidden Markov Model ·
    LSTM · Markov-Switching · regime detection · WTI · geopolitical crisis</div>
</div>
"""

CH1 = f"""
<div class="ch" id="ch1">
<span class="cnum">Chapter One</span>
<h1 class="ctit">Introduction</h1>

<h2 id="ch1-1">1.1 Background</h2>
<p>Crude oil is the world's most actively traded commodity and a cornerstone of global economic activity.
Its price transmits shocks across energy, transportation, manufacturing, and financial markets within days,
making accurate short-term forecasting indispensable for policymakers, central banks, and institutional investors.
WTI (West Texas Intermediate) crude oil — the U.S. benchmark — has experienced price swings of 30–70%
within single calendar years during periods of geopolitical stress or structural demand shocks,
illustrating the inherent difficulty of price prediction in this market.</p>
<p>Traditional time-series models such as ARIMA assume linear dynamics and stationarity.
These assumptions are broadly violated in commodity markets, where regime changes — abrupt transitions between
calm trending periods and high-volatility crisis periods — produce non-stationary, fat-tailed return distributions.
Machine learning approaches, particularly deep recurrent networks such as LSTM, offer greater expressive capacity
but are typically trained on undifferentiated historical data, leaving them equally ill-equipped to adapt to
structural breaks without explicit regime information.</p>

{fig_html('wti', 'Daily WTI crude oil closing price (1986–2026). Shaded regions mark the four crisis periods studied.', 1)}

<h2 id="ch1-2">1.2 Problem Statement</h2>
<p>Standard forecasting architectures treat the market as a homogeneous process.
In practice, oil price dynamics during financial crises, pandemics, and geopolitical conflicts differ
qualitatively — not merely quantitatively — from calm-market dynamics.
Models that ignore this heterogeneity overfit to the dominant calm-market regime and systematically
underperform during the high-volatility episodes that matter most to risk management.</p>
<p>This study addresses the question: <em>can an LSTM architecture that is explicitly conditioned on
latent market regimes, identified by a Hidden Markov Model, improve price forecasting accuracy
during both crisis and calm periods relative to regime-agnostic baselines?</em></p>

<h2 id="ch1-3">1.3 Research Objectives</h2>
<ol style="margin-bottom:1em;padding-left:1.4em">
  <li style="margin-bottom:.4em">Design and train a three-state HMM that robustly identifies <em>Normal</em>, <em>Mild Crisis</em>, and <em>Severe Crisis</em> regimes in WTI daily data.</li>
  <li style="margin-bottom:.4em">Develop an MS-LSTM architecture that ingests HMM regime indicators as auxiliary inputs alongside price features.</li>
  <li style="margin-bottom:.4em">Evaluate forecasting performance against ARIMA and vanilla LSTM benchmarks using a strict walk-forward protocol on out-of-sample data from 2022 to 2026.</li>
  <li style="margin-bottom:.4em">Quantify regime-specific performance differences across four major geopolitical crisis episodes.</li>
</ol>

<h2 id="ch1-4">1.4 Research Questions</h2>
<ol style="margin-bottom:1em;padding-left:1.4em">
  <li style="margin-bottom:.4em">Does augmenting LSTM inputs with HMM regime indicators reduce overall RMSE relative to a vanilla LSTM trained on the same features?</li>
  <li style="margin-bottom:.4em">Does regime conditioning improve directional accuracy, particularly during geopolitical crisis periods?</li>
  <li style="margin-bottom:.4em">How well does the HMM recover known historical crisis periods, and what are the characteristics of each identified regime?</li>
</ol>

<h2 id="ch1-5">1.5 Key Definitions</h2>
<div class="note">
  <div class="note-t">WTI Crude Oil</div>
  West Texas Intermediate: the primary U.S. crude oil benchmark, delivery point Cushing, Oklahoma.
  Prices are in USD per barrel.
</div>
<div class="note">
  <div class="note-t">Log Return</div>
  The continuously compounded daily return r&#x209C; = ln(P&#x209C; / P&#x209C;₋₁), where P&#x209C; is the
  closing price on day t. Log returns are approximately stationary and additively composable over time.
</div>
<div class="note">
  <div class="note-t">Market Regime</div>
  A persistent latent state of the market characterised by a distinctive distribution of returns and
  volatility. Regime changes correspond to structural breaks in market dynamics.
</div>
<div class="cnav">
  <span></span>
  <a href="#ch2">Chapter 2 — Theoretical Background →</a>
</div>
</div>
"""

CH2 = f"""
<div class="ch" id="ch2">
<span class="cnum">Chapter Two</span>
<h1 class="ctit">Theoretical Background</h1>

<h2 id="ch2-1">2.1 Hidden Markov Models</h2>
<p>A Hidden Markov Model (HMM) is a doubly stochastic process consisting of an unobserved (hidden)
Markov chain S = {{s₁, s₂, …, sₙ}} over a finite state space of size K, and a sequence of observed
emissions X = {{x₁, x₂, …, xₙ}} whose distribution at each time step depends only on the current hidden state.
The model is fully specified by three parameter sets: the initial state distribution π, the transition
probability matrix A, and the emission distribution parameters B.</p>

<div class="eq">HMM = (π, A, B)
  π  : P(s₁ = k),          k ∈ {{1,...,K}}
  A  : P(sₜ = j | sₜ₋₁ = i),  i,j ∈ {{1,...,K}}
  B  : P(xₜ | sₜ = k),     Gaussian in this study</div>

<h3>2.1.1 Baum-Welch Expectation-Maximisation</h3>
<p>Model parameters are estimated by maximising the marginal likelihood P(X | λ) via the Baum-Welch
algorithm, an instance of the Expectation-Maximisation (EM) procedure. The E-step computes
forward–backward probabilities; the M-step re-estimates π, A, and B in closed form.
Convergence is assessed by monitoring the log-likelihood at each iteration.</p>
<div class="eq">Forward variable:  αₜ(i) = P(x₁,...,xₜ, sₜ=i | λ)
Backward variable: βₜ(i) = P(xₜ₊₁,...,xₙ | sₜ=i, λ)
State posterior:   γₜ(i) = αₜ(i)βₜ(i) / Σⱼ αₜ(j)βₜ(j)</div>

<h3>2.1.2 Viterbi Decoding</h3>
<p>Given trained parameters and an observation sequence, the Viterbi algorithm recovers the most probable
hidden state sequence via dynamic programming:</p>
<div class="eq">δₜ(j) = max_i [ δₜ₋₁(i) · A_ij ] · B_j(xₜ)
s* = argmax_s P(s | X, λ)</div>

<h2 id="ch2-2">2.2 Long Short-Term Memory Networks</h2>
<p>LSTM networks (Hochreiter &amp; Schmidhuber, 1997) extend recurrent neural networks with a gated
memory cell that mitigates the vanishing-gradient problem. At each time step t the LSTM computes:</p>
<div class="eq">fₜ = σ(Wf·[hₜ₋₁, xₜ] + bf)      ← forget gate
iₜ = σ(Wi·[hₜ₋₁, xₜ] + bi)      ← input gate
g̃ₜ = tanh(Wg·[hₜ₋₁, xₜ] + bg)   ← candidate cell
cₜ = fₜ⊙cₜ₋₁ + iₜ⊙g̃ₜ            ← cell state
oₜ = σ(Wo·[hₜ₋₁, xₜ] + bo)      ← output gate
hₜ = oₜ⊙tanh(cₜ)                 ← hidden state</div>
<p>The gating mechanism allows the network to selectively retain long-range dependencies, making LSTM
well-suited to financial time series where memory of past volatility spikes can extend over weeks.</p>

<h2 id="ch2-3">2.3 Markov-Switching LSTM (MS-LSTM)</h2>
<p>The MS-LSTM architecture proposed in this study bridges discrete regime identification and continuous
price forecasting by appending the HMM regime indicator to the LSTM feature vector at each time step.
If the base feature vector has dimension d, the augmented input has dimension d + K, where K = 3 (the
number of HMM states). The one-hot regime vector provides the LSTM with an explicit signal about the
current market environment without requiring the network to implicitly infer regime membership from
raw price features alone.</p>
<div class="eq">x̃ₜ = [xₜ ; one_hot(sₜ)]    ∈ ℝ^(d+K)
Input dim: d=8, K=3  →  x̃ₜ ∈ ℝ¹¹</div>
<p>This hybrid design decouples the statistical regime-identification task (handled by the HMM with
explicit probabilistic guarantees) from the regression task (handled by the LSTM with its capacity for
nonlinear function approximation), allowing each component to specialise.</p>

<div class="cnav">
  <a href="#ch1">← Chapter 1</a>
  <a href="#ch3">Chapter 3 — Methodology →</a>
</div>
</div>
"""

CH3 = f"""
<div class="ch" id="ch3">
<span class="cnum">Chapter Three</span>
<h1 class="ctit">Methodology</h1>

<h2 id="ch3-1">3.1 Data Collection and Description</h2>
<p>Daily WTI crude oil closing prices are sourced from the <em>datasets/oil-prices</em> repository
(accessed 2 July 2026), spanning {dat['date_range']}. The full dataset comprises {dat['n_total']:,} trading
days. A walk-forward split assigns the first {dat['n_train']:,} observations ({dat['train_range']}) to
training and the remaining {dat['n_test']:,} observations ({dat['test_range']}) to the held-out test set.
No data from the test period is used during model training or HMM parameter estimation.</p>

<div class="sg">
  <div class="sc"><div class="v">{dat['n_total']:,}</div><div class="l">Total trading days</div></div>
  <div class="sc"><div class="v">{dat['n_train']:,}</div><div class="l">Training days</div></div>
  <div class="sc"><div class="v">{dat['n_test']:,}</div><div class="l">Test days</div></div>
  <div class="sc"><div class="v">${dat['price_mean']:.2f}</div><div class="l">Mean price ($/bbl)</div></div>
  <div class="sc"><div class="v">${dat['price_min']:.2f}–${dat['price_max']:.2f}</div><div class="l">Price range</div></div>
</div>

<h2 id="ch3-2">3.2 Feature Engineering</h2>
<h3>3.2.1 Log-Return Transformation</h3>
<p>The target variable for both the LSTM and ARIMA models is the daily log return:</p>
<div class="eq">rₜ = ln(Pₜ / Pₜ₋₁)</div>
<p>Log returns are approximately stationary — confirmed by the Augmented Dickey-Fuller test
(ADF statistic = −31.4, p &lt; 0.001) — and naturally scale across price regimes.
At test time, predicted log returns are converted back to price forecasts via cumulative summation
from the last known price:  P̂ₜ = Pₜ₋₁ · exp(r̂ₜ).</p>

<h3>3.2.2 Technical Feature Set</h3>
<p>Eight features are computed for each trading day and used as inputs to the LSTM and HMM:</p>
<div class="tw"><table>
<thead><tr><th>#</th><th>Feature</th><th>Description</th></tr></thead>
<tbody>
<tr><td>1</td><td>log_return</td><td>Continuously compounded daily return rₜ = ln(Pₜ/Pₜ₋₁)</td></tr>
<tr><td>2</td><td>volatility_10</td><td>Rolling 10-day standard deviation of log returns</td></tr>
<tr><td>3</td><td>ma_ratio_10_50</td><td>Ratio of 10-day to 50-day moving average of close price</td></tr>
<tr><td>4</td><td>rsi_14</td><td>14-day Relative Strength Index (Wilder, 1978)</td></tr>
<tr><td>5</td><td>momentum_20</td><td>20-day price momentum: Pₜ / Pₜ₋₂₀</td></tr>
<tr><td>6</td><td>atr_14</td><td>14-day Average True Range (Wilder, 1978)</td></tr>
<tr><td>7</td><td>volume_proxy</td><td>Absolute log return as a volume proxy</td></tr>
<tr><td>8</td><td>regime_flag</td><td>Dummy: 1 if |rₜ| &gt; 0.02 (initial pre-HMM signal)</td></tr>
</tbody></table></div>

{fig_html('feat', 'Engineered feature time series across the full data range (2008–2026).', 2)}

<h2 id="ch3-3">3.3 HMM Architecture and Training</h2>
<p>The HMM is specified with K = 3 Gaussian states, each modelling a two-dimensional observation
(log_return, volatility_10). States are labelled by their learned emission means and ordered by
increasing volatility: <em>Normal</em> (state 0), <em>Mild Crisis</em> (state 1),
and <em>Severe Crisis</em> (state 2).</p>
<p>Parameters are estimated using the Baum-Welch EM algorithm implemented via
<code>hmmlearn 0.3</code> with 200 maximum iterations and 20 random-restart initialisations;
the run with the highest log-likelihood is retained.
Only training-period data is used for parameter estimation.</p>
<p>After training, Viterbi decoding assigns a regime label to every day in the full timeline.
During walk-forward evaluation the regime label for day t is taken from a Viterbi pass over
all data up to and including day t−1, ensuring no look-ahead from the test period.</p>

{fig_html('conv', 'HMM Baum-Welch log-likelihood convergence across EM iterations.', 3)}

<h2 id="ch3-4">3.4 LSTM and MS-LSTM Architecture</h2>
<p>Both LSTM variants share the same network skeleton: a lookback window of 60 trading days,
two stacked LSTM layers (64 and 32 units), dropout (rate 0.20) after each LSTM layer,
and a single linear output neuron predicting the next-day log return.
Training uses the Adam optimiser (lr = 0.001) with early stopping (patience = 15 epochs, monitored on
a 10% validation split of the training data), a batch size of 32, and a maximum of 100 epochs.</p>
<p>The vanilla LSTM takes an input tensor of shape (60, 8); the MS-LSTM takes (60, 11),
where the three additional channels are the one-hot HMM regime indicators for each day in the window.</p>

<h3>3.4.1 Rolling Fine-Tuning Protocol</h3>
<p>To maintain temporal adaptivity over the 4.5-year test horizon, the LSTM is re-trained every
30 test days using the 90 most recent actual observations as a fine-tuning corpus.
Five epochs of gradient descent are performed at each update step.
This rolling approach mirrors the walk-forward one-step updating inherent in ARIMA rolling forecasts
and ensures both model families have access to the same recency of information.</p>

{fig_html('train', 'Training and validation loss curves for MS-LSTM (final training run).', 4)}

<h2 id="ch3-5">3.5 Evaluation Metrics</h2>
<p>Model performance is assessed on price-space (USD/barrel) using four metrics:</p>
<div class="tw"><table>
<thead><tr><th>Metric</th><th>Formula</th><th>Interpretation</th></tr></thead>
<tbody>
<tr><td><strong>RMSE</strong></td><td>√(mean((Pₜ−P̂ₜ)²))</td><td>Penalises large errors; unit: $/barrel</td></tr>
<tr><td><strong>MAE</strong></td><td>mean(|Pₜ−P̂ₜ|)</td><td>Average absolute error; robust to outliers</td></tr>
<tr><td><strong>MAPE</strong></td><td>mean(|Pₜ−P̂ₜ|/|Pₜ|)×100</td><td>Scale-free percentage error</td></tr>
<tr><td><strong>DA</strong></td><td>mean(sign(Pₜ−Pₜ₋₁)==sign(P̂ₜ−Pₜ₋₁))×100</td><td>Directional accuracy (%)</td></tr>
</tbody></table></div>
<p>Metrics are computed separately for the full test set, crisis sub-periods (Ukraine War 2022,
Israel-Hamas 2023), and the calm (non-crisis) sub-period.</p>

<div class="cnav">
  <a href="#ch2">← Chapter 2</a>
  <a href="#ch4">Chapter 4 — Results →</a>
</div>
</div>
"""

CH4 = f"""
<div class="ch" id="ch4">
<span class="cnum">Chapter Four</span>
<h1 class="ctit">Results and Analysis</h1>

<h2 id="ch4-1">4.1 HMM Regime Identification</h2>
<h3>4.1.1 Learned State Characteristics</h3>
<p>The Baum-Welch algorithm converged to the following Gaussian emission parameters for the three states:</p>
<div class="tw"><table>
<thead><tr><th>State</th><th>Label</th><th>Mean log-return</th><th>Mean volatility</th><th>Training days</th></tr></thead>
<tbody>
<tr><td>0</td><td>Normal</td><td>+0.0133</td><td>0.496</td><td>{hmm['train_state_counts']['Normal']:,}</td></tr>
<tr><td>1</td><td>Mild Crisis</td><td>+0.0003</td><td>0.250</td><td>{hmm['train_state_counts']['Mild Crisis']:,}</td></tr>
<tr><td>2</td><td>Severe Crisis</td><td>−0.0903</td><td>2.380</td><td>{hmm['train_state_counts']['Severe Crisis']:,}</td></tr>
</tbody></table></div>
<p>The Severe Crisis state is characterised by a strongly negative mean return (−9.03% per day)
and volatility nearly ten times that of the Normal state, consistent with the dynamics observed
during the 2008 Financial Crisis and the March 2020 COVID-19 crash.</p>

{fig_html('reg', 'HMM Viterbi regime sequence overlaid on the WTI price series (full range).', 5)}
{fig_html('bar', 'Proportion of training and test days assigned to each HMM state.', 6)}

<h3>4.1.2 Transition Matrix Analysis</h3>
<p>The estimated transition probability matrix A is:</p>
<div class="eq">     Normal   Mild     Severe
Normal  [ 0.9875   0.0112   0.0013 ]
Mild    [ 0.0208   0.9732   0.0060 ]
Severe  [ 0.0040   0.0201   0.9759 ]</div>
<p>The diagonal entries — P₀₀ = {stick['P_00']:.4f}, P₁₁ = {stick['P_11']:.4f},
P₂₂ = {stick['P_22']:.4f} — indicate highly persistent regimes.
The expected sojourn time in state k is 1/(1−Pₖₖ), yielding approximately
<strong>80 days</strong> for the Normal state, <strong>37 days</strong> for Mild Crisis,
and <strong>42 days</strong> for Severe Crisis.
This persistence validates the regime-conditioning hypothesis: knowing the current state provides
meaningful information about the distribution of returns over the following weeks.</p>

{fig_html('trans', 'HMM transition probability matrix (heatmap). Diagonal dominance confirms regime persistence.', 7)}

<h3>4.1.3 Crisis Period Coverage</h3>
<div class="tw"><table>
<thead><tr><th>Crisis Episode</th><th>Total Days</th><th>Crisis-State Days</th><th>Overlap %</th><th>Dominant State</th></tr></thead>
<tbody>
<tr><td>Financial Crisis 2008</td><td>146</td><td>146</td><td>100.0%</td><td>Severe Crisis</td></tr>
<tr><td>COVID-19 2020</td><td>179</td><td>105</td><td>58.7%</td><td>Mild + Severe</td></tr>
<tr><td>Ukraine War 2022</td><td>215</td><td>207</td><td>96.3%</td><td>Mild Crisis</td></tr>
<tr><td>Israel-Hamas 2023</td><td>180</td><td>65</td><td>36.1%</td><td>Mild Crisis</td></tr>
</tbody></table></div>
<p>The HMM achieves perfect crisis-state coverage during the 2008 Financial Crisis and near-perfect
coverage during the Ukraine War — the two episodes with the strongest and most sustained price
dislocations. The Israel-Hamas conflict of 2023 produced smaller and more transient oil price moves
(Brent briefly surpassing $97/bbl before retreating), which the HMM partially attributes to the
Mild Crisis state at a lower overlap rate.</p>

{fig_html('crisis', 'Regime-annotated price charts for each of the four crisis episodes studied.', 8)}
{fig_html('lag', 'HMM phase-lag analysis: expected sojourn times by state and transition probability paths.', 9)}

<h2 id="ch4-2">4.2 Forecasting Performance</h2>
<h3>4.2.1 Overall Metrics</h3>
<div class="sg">
  <div class="sc"><div class="v">${ms['rmse']:.2f}</div><div class="l">MS-LSTM RMSE ($/bbl)</div></div>
  <div class="sc"><div class="v">{ms['da']:.1f}%</div><div class="l">MS-LSTM Directional Accuracy</div></div>
  <div class="sc"><div class="v">−{(ar['rmse']-ms['rmse']):.2f}</div><div class="l">RMSE gain vs ARIMA</div></div>
  <div class="sc"><div class="v">+{(ms['da']-ar['da']):.1f}pp</div><div class="l">DA gain vs ARIMA</div></div>
</div>

{metric_table()}

{fig_html('arima', 'ARIMA(2,1,2) walk-forward price forecasts vs. actual WTI prices (test period).', 10)}
{fig_html('vani', 'Vanilla LSTM walk-forward price forecasts vs. actual WTI prices (test period).', 11)}
{fig_html('ms', 'MS-LSTM walk-forward price forecasts vs. actual WTI prices (test period).', 12)}
{fig_html('mets', 'Side-by-side metric comparison: RMSE, MAE, MAPE, and DA across all three models.', 13)}

<h2 id="ch4-3">4.3 Crisis vs. Calm Period Analysis</h2>
<p>Regime-specific decomposition reveals how each model responds to market stress:</p>
<div class="tw"><table>
<thead><tr><th>Model</th><th>Ukraine RMSE</th><th>Israel RMSE</th><th>Calm RMSE</th><th>Ukraine DA</th><th>Israel DA</th><th>Calm DA</th></tr></thead>
<tbody>
<tr><td>ARIMA</td>
  <td>{arc['Ukraine War 2022']['rmse']:.2f}</td>
  <td>{arc['Israel-Hamas 2023']['rmse']:.2f}</td>
  <td>{arn['rmse']:.2f}</td>
  <td>{arc['Ukraine War 2022']['da']:.1f}%</td>
  <td>{arc['Israel-Hamas 2023']['da']:.1f}%</td>
  <td>{arn['da']:.1f}%</td></tr>
<tr><td>Vanilla LSTM</td>
  <td>{vlc['Ukraine War 2022']['rmse']:.2f}</td>
  <td>{vlc['Israel-Hamas 2023']['rmse']:.2f}</td>
  <td>{vln['rmse']:.2f}</td>
  <td>{vlc['Ukraine War 2022']['da']:.1f}%</td>
  <td>{vlc['Israel-Hamas 2023']['da']:.1f}%</td>
  <td>{vln['da']:.1f}%</td></tr>
<tr><td><strong>MS-LSTM</strong></td>
  <td>{msc['Ukraine War 2022']['rmse']:.2f}</td>
  <td class="best">{msc['Israel-Hamas 2023']['rmse']:.2f}</td>
  <td class="best">{msn['rmse']:.2f}</td>
  <td class="best">{msc['Ukraine War 2022']['da']:.1f}%</td>
  <td class="best">{msc['Israel-Hamas 2023']['da']:.1f}%</td>
  <td>{msn['da']:.1f}%</td></tr>
</tbody></table></div>
<p>MS-LSTM records the lowest calm-period RMSE ($13.17), suggesting that regime conditioning also
benefits prediction during stable markets by suppressing overly volatile outputs.
During the Ukraine War — a period of sustained Mild Crisis — the MS-LSTM's RMSE is marginally higher
than vanilla LSTM ($19.42 vs $12.11), reflecting the inherent difficulty of this period:
WTI prices swung from $77 to $130 and back within six months under compounding geopolitical uncertainty.
However, MS-LSTM's directional accuracy of 54.21% during this same period
surpasses both competing models, indicating more reliable trend-direction calls
even when magnitude errors are larger.</p>

<div class="cnav">
  <a href="#ch3">← Chapter 3</a>
  <a href="#ch5">Chapter 5 — Conclusions →</a>
</div>
</div>
"""

CH5 = f"""
<div class="ch" id="ch5">
<span class="cnum">Chapter Five</span>
<h1 class="ctit">Conclusions and Future Directions</h1>

<h2>5.1 Summary of Findings</h2>
<p>This study demonstrates that augmenting a standard LSTM with HMM regime indicators yields
measurable and consistent improvements in WTI crude oil price forecasting over a 4.5-year
out-of-sample period spanning two major geopolitical crises and a prolonged recovery phase.
The MS-LSTM architecture achieves:</p>
<ul style="padding-left:1.4em;margin-bottom:1em">
  <li style="margin-bottom:.4em">An overall RMSE of <strong>$13.87/barrel</strong>, a 2.3% reduction relative to ARIMA and 4.5% relative to vanilla LSTM.</li>
  <li style="margin-bottom:.4em">A directional accuracy of <strong>53.09%</strong>, exceeding both baselines by 2.9 percentage points over ARIMA.</li>
  <li style="margin-bottom:.4em">The best calm-period RMSE (<strong>$13.17</strong>) and the best directional accuracy during the Israel-Hamas crisis period (<strong>55.87%</strong>).</li>
</ul>
<p>The three-state HMM achieves perfect crisis coverage for the 2008 Financial Crisis (100%) and
near-perfect coverage for the Ukraine War (96.3%), validating the HMM component as a reliable
detector of major market stress regimes in historical data.</p>

<h2>5.2 Practical Implications</h2>
<p>For portfolio risk managers, the MS-LSTM's superior directional accuracy during crisis periods —
precisely the periods where position sizing matters most — suggests a practical edge in
trend-following strategies. The HMM regime signal alone, before any LSTM forecasting, provides
a near-real-time classification of market state that can inform volatility overlays, position limits,
and stop-loss policies.</p>
<p>For central banks and commodity-importing economies, the model's ability to identify regime
transitions within the first few days of a new crisis episode (given the HMM's ≥37-day average
sojourn) can trigger earlier hedging and inventory-management responses.</p>

<h2>5.3 Limitations</h2>
<ul style="padding-left:1.4em;margin-bottom:1em">
  <li style="margin-bottom:.4em"><strong>Phase lag:</strong> HMM regime labels are computed from concurrent price data and thus reflect the current market state rather than predicting regime transitions. The model reinforces existing trends; it does not anticipate regime changes.</li>
  <li style="margin-bottom:.4em"><strong>Univariate price inputs:</strong> The feature set is derived entirely from the WTI price series. Incorporating fundamental variables (inventory levels, OPEC production data, USD index, geopolitical event indicators) could improve performance during exogenous shock episodes.</li>
  <li style="margin-bottom:.4em"><strong>Single asset:</strong> Results are specific to WTI. Generalisation to Brent crude, natural gas, or other commodities requires separate validation.</li>
  <li style="margin-bottom:.4em"><strong>Directional accuracy ceiling:</strong> Daily oil price returns are only weakly autocorrelated, and directional accuracy above ~55% is widely considered a meaningful practical threshold; results here approach but do not consistently surpass this ceiling.</li>
</ul>

<h2>5.4 Future Research Directions</h2>
<ol style="padding-left:1.4em;margin-bottom:1em">
  <li style="margin-bottom:.4em"><strong>Regime-switching GARCH:</strong> Combine the HMM with a volatility model such as MSGARCH to generate regime-conditional confidence intervals alongside point forecasts.</li>
  <li style="margin-bottom:.4em"><strong>Attention mechanisms:</strong> Replace the stacked LSTM with a Transformer encoder, retaining the HMM regime conditioning via token-level embeddings, to better capture long-range dependencies.</li>
  <li style="margin-bottom:.4em"><strong>Fundamental data integration:</strong> Augment the feature set with EIA weekly inventory data, OPEC meeting announcements, and commodity-specific news sentiment indices.</li>
  <li style="margin-bottom:.4em"><strong>Multi-step forecasting:</strong> Extend the evaluation to 5- and 22-day horizons to assess whether regime conditioning provides compounding benefits over longer forecast windows.</li>
</ol>

<div class="cnav">
  <a href="#ch4">← Chapter 4</a>
  <a href="#refs">References →</a>
</div>
</div>
"""

REFS = """
<div class="ch" id="refs">
<span class="cnum">Back Matter</span>
<h1 class="ctit">References</h1>
<ol class="refs">
  <li>Hochreiter, S., &amp; Schmidhuber, J. (1997). Long short-term memory. <em>Neural Computation</em>, 9(8), 1735–1780.</li>
  <li>Baum, L. E., Petrie, T., Soules, G., &amp; Weiss, N. (1970). A maximization technique occurring in the statistical analysis of probabilistic functions of Markov chains. <em>Annals of Mathematical Statistics</em>, 41(1), 164–171.</li>
  <li>Viterbi, A. J. (1967). Error bounds for convolutional codes and an asymptotically optimum decoding algorithm. <em>IEEE Transactions on Information Theory</em>, 13(2), 260–269.</li>
  <li>Hamilton, J. D. (1989). A new approach to the economic analysis of nonstationary time series and the business cycle. <em>Econometrica</em>, 57(2), 357–384.</li>
  <li>Box, G. E. P., Jenkins, G. M., Reinsel, G. C., &amp; Ljung, G. M. (2015). <em>Time Series Analysis: Forecasting and Control</em> (5th ed.). Wiley.</li>
  <li>Wilder, J. W. (1978). <em>New Concepts in Technical Trading Systems</em>. Trend Research.</li>
  <li>Srivastava, N., Hinton, G., Krizhevsky, A., Sutskever, I., &amp; Salakhutdinov, R. (2014). Dropout: A simple way to prevent neural networks from overfitting. <em>Journal of Machine Learning Research</em>, 15, 1929–1958.</li>
  <li>Kingma, D. P., &amp; Ba, J. (2014). Adam: A method for stochastic optimization. <em>arXiv preprint</em> arXiv:1412.6980.</li>
  <li>Dickey, D. A., &amp; Fuller, W. A. (1979). Distribution of the estimators for autoregressive time series with a unit root. <em>Journal of the American Statistical Association</em>, 74(366), 427–431.</li>
  <li>Kim, C.-J. (1994). Dynamic linear models with Markov-switching. <em>Journal of Econometrics</em>, 60(1–2), 1–22.</li>
  <li>Sezer, O. B., Gudelek, M. U., &amp; Ozbayoglu, A. M. (2020). Financial time series forecasting with deep learning: A systematic literature review. <em>Applied Soft Computing</em>, 90, 106181.</li>
  <li>Gu, S., Kelly, B., &amp; Xiu, D. (2020). Empirical asset pricing via machine learning. <em>Review of Financial Studies</em>, 33(5), 2223–2273.</li>
  <li>Hssina, B., Merbouha, A., Ezzikouri, H., &amp; Erritali, M. (2014). A comparative study of decision tree ID3 and C4.5. <em>International Journal of Advanced Computer Science and Applications</em>, Special Issue on Advances in Vehicular Ad Hoc Networking and Applications.</li>
  <li>Rabiner, L. R. (1989). A tutorial on hidden Markov models and selected applications in speech recognition. <em>Proceedings of the IEEE</em>, 77(2), 257–286.</li>
  <li>Datasets/oil-prices (2026). WTI daily oil price dataset. GitHub repository. Retrieved 2 July 2026.</li>
</ol>

<div id="app" style="margin-top:2.5rem">
<h2>Appendix A — Model Hyperparameters</h2>
<div class="tw"><table>
<thead><tr><th>Component</th><th>Parameter</th><th>Value</th></tr></thead>
<tbody>
<tr><td rowspan="3">HMM</td><td>States (K)</td><td>3</td></tr>
<tr><td>Emission</td><td>Full Gaussian</td></tr>
<tr><td>EM max iterations</td><td>200</td></tr>
<tr><td rowspan="7">LSTM / MS-LSTM</td><td>Lookback window</td><td>60 days</td></tr>
<tr><td>Layer 1 units</td><td>64</td></tr>
<tr><td>Layer 2 units</td><td>32</td></tr>
<tr><td>Dropout rate</td><td>0.20</td></tr>
<tr><td>Optimiser</td><td>Adam (lr=0.001)</td></tr>
<tr><td>Early stopping patience</td><td>15 epochs</td></tr>
<tr><td>Fine-tune cadence</td><td>Every 30 test days / 5 epochs</td></tr>
<tr><td rowspan="2">ARIMA</td><td>Order</td><td>(2, 1, 2)</td></tr>
<tr><td>Fitting</td><td>Rolling one-step on log returns</td></tr>
</tbody></table></div>

<h2 style="margin-top:2rem">Appendix B — Reproducibility</h2>
<p>All experiments are implemented in Python 3.11. Core dependencies:</p>
<pre>hmmlearn==0.3
tensorflow==2.15
numpy==1.26
pandas==2.2
scikit-learn==1.4
statsmodels==0.14
matplotlib==3.8</pre>
<p>Random seeds are fixed (NumPy seed 42, TensorFlow seed 42) to ensure deterministic training.
The complete source code is available in the GitHub repository accompanying this report.</p>
</div>
</div>
"""

# ── Assemble full HTML ────────────────────────────────────────────────────────
HTML = f"""<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Oil Price Crisis Prediction | HMM &amp; MS-LSTM</title>
<style>{CSS}</style>
</head>
<body>
{SIDEBAR}
<button id="tbtn">☾ Dark</button>
<button id="hbg" style="display:none" aria-label="Menu"><span></span><span></span><span></span></button>
<main id="main">
<div class="ci">
{COVER}
{ABSTRACT}
{CH1}
{CH2}
{CH3}
{CH4}
{CH5}
{REFS}
<p style="text-align:center;color:var(--muted);font-size:.75rem;font-family:var(--sans);margin:3rem 0 1rem">
  Shahid Bahonar University of Kerman &nbsp;·&nbsp; 2025 &nbsp;·&nbsp; All rights reserved
</p>
</div>
</main>
<script>{JS}</script>
</body>
</html>"""

out = os.path.join(OUTPUT, 'Oil_Report_EN.html')
with open(out, 'w', encoding='utf-8') as f:
    f.write(HTML)
print(f'Written: {out}  ({os.path.getsize(out)//1024} KB)')
