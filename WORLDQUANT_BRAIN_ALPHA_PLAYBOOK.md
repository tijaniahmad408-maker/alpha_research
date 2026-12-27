# WorldQuant BRAIN Alpha Development Playbook & Anti-Correlation Knowledge Base

> **Purpose:** Permanent master reference for generating **original, unit-clean, non-overfitted, high-Sharpe / high-Fitness, low-self-correlation (`< 0.70`)** alphas on WorldQuant BRAIN.
>
> **Synthesized From:**
> - All 34 chapters of *Finding Alphas: A Quantitative Approach to Building Trading Strategies* (Igor Tulchinsky et al., 2015, Wiley)
> - All 26 official WorldQuant BRAIN Documentation articles (`/learn/documentation`)
> - All 66 unlocked `base`-tier BRAIN operators (`/learn/operators`)
> - All 14 unlocked `USA Delay-1` datasets and verified field catalogs (`/data/data-sets`)
> - 54 live empirical BRAIN simulations (Rounds 1–6, `USA`, `2019–2023` IS window)

---

## Table of Contents

1. [Golden Engineering Guardrails (Read Before Writing Any Alpha)](#1-golden-engineering-guardrails)
2. [What Defines a "Spectacular" Alpha & Official BRAIN Rules](#2-what-defines-a-spectacular-alpha--official-brain-rules)
3. [Self-Correlation & Uniqueness Architecture (Staying `< 0.70`)](#3-self-correlation--uniqueness-architecture-staying--070)
4. [Distilled Methodology from Igor Tulchinsky's *Finding Alphas* (Ch. 1–34)](#4-distilled-methodology-from-igor-tulchinskys-finding-alphas)
5. [Verified Reference: All 66 `base`-Tier Operators](#5-verified-reference-all-66-base-tier-operators)
6. [Verified Reference: All 14 Unlocked Datasets & Exact Field Catalogs](#6-verified-reference-all-14-unlocked-datasets--exact-field-catalogs)
7. [Empirical Pitfalls & Proven Breakthroughs (From 54 Live Simulations)](#7-empirical-pitfalls--proven-breakthroughs)
8. [10 Unexplored Orthogonal Alpha Blueprints (Zero Overlap With Existing Pool)](#8-10-unexplored-orthogonal-alpha-blueprints)
9. [Live Alpha Orthogonality Registry (Track Every Submitted Alpha Here)](#9-live-alpha-orthogonality-registry)

---

## 1. Golden Engineering Guardrails

Apply these **non-negotiable rules** on every future alpha session:

1. **Never add scalar epsilons (`+ 0.0001`) to typed fields.**
   Adding a dimensionless constant to `close`, `cap`, `implied_volatility_mean_*`, or accounting fields triggers `UNITS` warnings under `Unit Handling = Verify`. BRAIN handles division by zero safely as `NaN`—just divide cleanly (`x / y`).
2. **Make cross-dataset inputs dimensionless before combining or regressing.**
   Never add/subtract/regress raw fields with different units (e.g., `returns` has `Unit[TSPrice:1]` while `rel_ret_all` is `Unit[]`). Wrap inputs in `zscore(...)`, `rank(...)`, `quantile(...)`, `ts_rank(...)`, or same-unit ratios (`cashflow_op / enterprise_value`) first.
3. **Never combine partial-coverage fields with plain `+`.**
   In BRAIN, `a + b` becomes `NaN` if *either* side is `NaN` (dropping ~1,000 stocks when `enterprise_value` or `ebitda` is missing for financials/REITs). Always center each component around `0` (e.g., `ts_rank(...) - 0.5`, `group_rank(...) - 0.5`, `zscore(...)`, or `quantile(...)`) and combine with **`add(a, b, ..., filter=true)`** to preserve full cross-sectional breadth (`IR = IC * sqrt(Breadth)`).
4. **Never use `hump(..., hump=0.01)` on a 3,000-stock universe.**
   `hump=0.01` sets a `1%` book-weight threshold on a portfolio where typical single-stock weights are `0.05%–0.1%`, freezing rebalancing and collapsing turnover to `< 1%`. Control turnover cleanly with `Decay` (`4–12`), `ts_decay_linear`, or `hump=0.001` at most.
5. **Prefer time-series changes (`ts_rank`, `ts_zscore`, `ts_delta(..., 252)`) over static levels.**
   Static fundamental levels (raw FCF yield, raw leverage, raw SBC overhang) load heavily on the static Value-vs-Growth risk factor and suffer massive drawdowns in style rotations (e.g., 2020). Measuring each firm against its own historical baseline (`ts_rank(ratio, 252)`) removes style bias and produces all-weather Sharpe.
6. **Stick strictly to the 66 verified `base` operators (until Expert/Master/Grandmaster unlocks).**
   Do **not** use un-unlocked operators like `ts_min`, `ts_max`, `ts_ir`, `ts_skewness`, `ts_kurtosis`, `ts_decay_exp_window`, `group_median`, `vector_neut`, `regression_neut`, `vec_max`, `vec_min`, or `vec_count`.
7. **Zero curve-fitting (Ch. 10 & Ch. 34).**
   Use only clean economic lookbacks (`5, 10, 20, 60, 120, 252`) and clean mathematical transforms (`quantile`, `signed_power(..., 2)`, `signed_power(..., 3)`, `abs(z) > 1`). Never tune magic decimals (`1.37`, `43`, `0.173`) or flip individual sector signs to chase IS Sharpe.
8. **Check uniqueness BEFORE building.**
   Before designing a new alpha, consult [Section 9 (Alpha Orthogonality Registry)](#9-live-alpha-orthogonality-registry) and pick an **unused dataset, horizon, mechanism, universe, or neutralization axis** so self-correlation stays well below `0.70`.

---

## 2. What Defines a "Spectacular" Alpha & Official BRAIN Rules

### 2.1 How the BRAIN Simulator Works (7-Step Pipeline)

1. Evaluate the Fast Expression daily across the `Date x Stock` matrix (automatically enforcing `Delay = 1` so day `T` trades use `T-1` data; `NaN` = no capital allocated, `0` = zero raw signal before neutralization).
2. **Neutralize** within the chosen Settings group (`alpha = alpha - mean(alpha)` per group). Note: placing `group_neutralize(x, group)` as the outermost step with Settings Neutralization = `None` is equivalent.
3. **Normalize** weights so `sum(abs(weights)) = 1`, then cap individual weights at `Truncation` (recommended `0.05–0.08`).
4. **Allocate** across a constant **`$20 million` booksize** (`$10 million` base capital, 2x leverage; profits are not reinvested and losses are replenished).
5. **Apply linear decay** (`Decay = n`):
   `Decay_linear(x, n) = (x[t]*n + x[t-1]*(n-1) + ... + x[t-(n-1)]*1) / (n + (n-1) + ... + 1)`
6. Compute `daily_PnL = sum(position_size * daily_return)` where `daily_return = (today_close / yesterday_close) - 1.0`.
7. Aggregate over the rolling **5-year IS window** (`-7y` to `-2y`; latest 2 years are held out as Semi-OS). Consultants get a 10-year IS window.

### 2.2 Core Evaluation Formulas

- **Annualized Returns:** `Annualized_PnL / (0.5 * BookSize)` (i.e., divided by `$10M`)
- **Information Ratio (IR):** `mean(daily_PnL) / stdev(daily_PnL)`
- **Sharpe Ratio:** `sqrt(252) * IR ≈ 15.87 * IR`
- **Turnover:** `Average_Daily_Dollars_Traded / BookSize`
- **Margin (bps):** `PnL / Total_Dollars_Traded` (profit earned per dollar traded)
- **Drawdown:** `Largest_Peak_to_Trough_Drop / (0.5 * BookSize)` (target `< 10%`)
- **Fitness (BRAIN's Core Composite Score):**
  $$\text{Fitness} = \text{Sharpe} \times \sqrt{\frac{|\text{Returns}|}{\max(\text{Turnover},\ 0.125)}}$$

> **Key Mathematical Insight on Fitness:**
> - Reducing Turnover below `12.5%` stops lowering the denominator (`max(Turnover, 0.125)`), while Turnover above `20%–30%` heavily divides Fitness. The **ideal Turnover sweet spot is `10%–18%`**.
> - Because `sqrt(|Returns|)` sits in the numerator, over-flattening weights (e.g., plain uniform `rank` + tight `Subindustry` neutralization) suppresses volatility and caps Returns around `7%–9%`, dragging Fitness below Sharpe. Smooth tail conviction (`quantile`, `signed_power(..., 2)` / `3`, or `Industry` neutralization) raises Returns to `12%–18%+` while preserving Sharpe and `< 10%` Drawdown.

### 2.3 Official BRAIN Ratings & Institutional "Spectacular" Benchmarks

| Metric | Minimum Pass (D1) | Good | Great / Excellent | **Spectacular** |
|---|---:|---:|---:|---:|
| **BRAIN Fitness (Delay 1)** | `> 1.00` (`Average`) | `> 1.50` (`Good`) | `> 2.00` (`Excellent`) | **`> 2.50` (`Spectacular`)** |
| **BRAIN Fitness (Delay 0)** | `> 1.30` (`Average`) | `> 1.95` (`Good`) | `> 2.60` (`Excellent`) | **`> 3.25` (`Spectacular`)** |
| **Sharpe Ratio (Delay 1)** | `> 1.25` | `1.50 – 1.85` | `1.85 – 2.00` | **`> 2.00`** |
| **Turnover** | `1% – 70%` | `15% – 25%` | `10% – 15%` | **`< 12.5%`** (high return per trade) |
| **Margin** | `> 5 bps` | `10 – 15 bps` | `15 – 20 bps` | **`> 20 bps`** |
| **Max Drawdown** | — | `< 10%` | `< 7%` | **`< 5%`**, positive every IS year |
| **Self-Correlation** | `< 0.70` | `< 0.50` | `< 0.30` | **`< 0.15` or negative** |

### 2.4 All 6 Submission Tests & Power Pool Criteria

1. **Weight Test:** Max single-stock weight `< 10%` (enforce with `Truncation = 0.08`) + sufficient daily non-zero instrument breadth.
2. **Self-Correlation Test:** 4-year daily PnL correlation **`< 0.70`** against EVERY previously submitted OS alpha, **OR** the new alpha's Sharpe is **`>= 1.10x`** the Sharpe of *every* correlated alpha exceeding `0.70`. *(Research Consultants also face Prod-Correlation against the global BRAIN pool, IS-Ladder, and Bias tests.)*
3. **Fitness Test:** `> 1.0` (Delay 1) | `> 1.3` (Delay 0).
4. **Sharpe Test:** `> 1.25` (Delay 1) | `> 2.0` (Delay 0; D0 also runs `checkDelay1Sharpe`).
5. **Turnover Test:** `1% < Turnover < 70%`.
6. **Sub-Universe Test:** Must hold up when pasteurized to a smaller liquid subset (e.g., `TOP3000` tested on `TOP1000`):
   $$\text{SubUniverse Sharpe} \ge 0.75 \times \sqrt{\frac{\text{SubUniverse Size}}{\text{Alpha Universe Size}}} \times \text{Alpha Sharpe}$$
   - *How to pass Sub-Universe:* Never multiply by small-cap bias (`rank(-cap)`, `1 - rank(cap)`). Use clean signals that work on liquid stocks, or apply shorter decay to liquid stocks and longer decay to illiquid stocks.
7. **Power Pool Qualification (Bonus Simplicity Track):** Sharpe `>= 1.0`, `<= 8` operators (excluding `ts_backfill`), `<= 3` unique datafields (excluding group fields), Power Pool correlation `< 0.50`, all standard robustness checks passed.

### 2.5 Recommended Neutralization by Dataset Category (Official BRAIN Guide)

| Dataset Category | Recommended Neutralization | Notes |
|---|---|---|
| **Fundamental, Analysts, Earnings, Short Interest** | `Industry` or `Subindustry` | Accounting ratios vary structurally by industry |
| **News (`news12`, `news18`)** | `Subindustry` | Strips sector-wide macro news shocks |
| **Option (`option8`, `option9`)** | `Market` or `Sector` | Use `Market` for cross-asset IV ratios |
| **Price Volume (`pv1`)** | `Market`, `Sector`, or `Subindustry` | Test across levels; `pv13` dynamic sectors also work well |
| **Social Media, Sentiment, Insider** | `Industry` or `Subindustry` | Removes sector-wide retail hype cycles |
| **Model (`model16`, `model51`)** | Test all 4 (`Market` to `Subindustry`) | Depends on style vs. systematic risk subcategory |

### 2.6 Essential Data-Probing Expressions & Simulation Settings

Before building on any new field, run these 3 probes with **`Neutralization = None`, `Decay = 0`** and read `Long Count + Short Count`:
1. `datafield` → Coverage `% ≈ (Long + Short Count) / Universe Size`
2. `datafield != 0 ? 1 : 0` (or `if_else(datafield != 0, 1, 0)`) → Daily non-zero active count via Long Count
3. `if_else(ts_std_dev(datafield, N) != 0, 1, 0)` → Update frequency (`N=5` weekly, `N=20` monthly, `N=63` quarterly)

**Standard Settings Template:**
- `Pasteurization = On` (masks out-of-universe stocks to `NaN`)
- `NaN Handling = Off` (handle NaNs explicitly with `ts_backfill`, `group_backfill`, `add(..., filter=true)`)
- `Unit Handling = Verify` (always aim for `0` warnings)
- `Test Period = 1` or `2` years before submitting to inspect Out-of-Sample stability on the orange curve *(always click "Show test period" before submitting)*.
- **WorldQuant Challenge Scoring:** Daily cap `2,000` pts (refreshes 3 AM EST); rewards smaller liquid universes (`TOP1000`/`TOP500`), lower self-correlation, higher Fitness, and Delay 1 > Delay 0. Tiers: Bronze (`> 1,000`), Silver (`> 5,000`), Gold (`> 10,000` → Research Consultant invite).

---

## 3. Self-Correlation & Uniqueness Architecture (Staying `< 0.70`)

> **Why This Section Matters Most:** On BRAIN, submitting 10 clever variations of the same core signal hits the **`0.70` Self-Correlation wall** immediately—and even if bypassed via the `+10%` Sharpe rule, correlated alphas hurt your Challenge Quality Score, Consultant Production Correlation, and OS diversification. **Every new alpha must be engineered for orthogonality from Day 1.**

### 3.1 The 8 Axes of True Alpha Orthogonality

To guarantee a new alpha is genuinely unique (targeting `< 0.30–0.50` correlation, safely under `0.70`), deliberately vary **at least 2–3 of these 8 axes** from everything in your submitted registry:

1. **Axis 1 — Dataset Orthogonality (Strongest Lever, Ch. 14):**
   Signals derived from the same dataset carry intrinsic correlation even with different math. Rotate across all 7 unlocked dataset categories:
   - `fundamental6` (Core Financials) ≠ `fundamental2` (Footnotes: SBC, Leases, Deferred Taxes)
   - `analyst4` (EPS/Sales Revisions, Guidance, Dispersion, Broker Recs)
   - `option8` (IV Surface, Skew, Term Structure, Parkinson vs Historical Vol)
   - `option9` (Synthetic Forwards, Breakevens, Put/Call OI & Volume Ratios)
   - `pv13` (Revere Supply Chain, Competitor/Customer Returns, Graph PageRank/HITS, Dynamic Peer Clusters)
   - `news18` & `news12` (RavenPack Sentiment, Novelty, Relevance, Impact Projection, Event Categories)
   - `socialmedia12` & `socialmedia8` (Social Buzz Instability, Sentiment Volume, Twitter Z-Scores)
   - `model16` (0-Quota Underutilized Pentagon Style Scores) & `model51` (SPY Beta, Correlation, Systematic vs Idiosyncratic Variance)
   - `pv1` (OHLCV, VWAP, Intraday Range, Volume Microstructure)

2. **Axis 2 — Time Horizon / Rebalancing Frequency Orthogonality:**
   PnL streams across distinct holding horizons rarely correlate strongly:
   - **Short-term (`1–5d`):** Microstructure exhaustion, intraday range/VWAP, peer shock reversion.
   - **Swing (`10–20d`):** News/social drift, option skew/flow shifts, Spearman PV divergence.
   - **Quarterly (`60d`):** Analyst revision drift, earnings-cycle momentum, beta/vol regime shifts.
   - **Annual (`252d`):** Fundamental balance-sheet quality, footnotes dilution/tax changes, YoY efficiency.

3. **Axis 3 — Economic Mechanism Orthogonality:**
   Separate your alpha pool across fundamentally different return mechanisms:
   - *Mean Reversion* (overreaction / liquidity provision)
   - *Underreaction / Drift* (PEAD, analyst herding, slow news incorporation)
   - *Information Asymmetry* (options skew/spread, synthetic forward borrow fees, customer lead-lag)
   - *Accounting Quality / Forensic Risk* (Sloan accruals, deferred revenue, off-balance-sheet leases, cash-vs-book tax gap)
   - *Risk / Volatility Structure* (IV contango vs backwardation, Parkinson/close vol ratio, idiosyncratic variance share)
   - *Behavioral Attention* ("No news is good news", social buzz volatility penalty)

4. **Axis 4 — Universe & Liquidity Tier Orthogonality:**
   Build dedicated alphas across distinct universes: `TOP3000`, `TOP1000`, `TOP500`, `TOP200`, `TOPSP500`. Large-cap institutional behavior (`TOP500`/`TOP1000`) differs structurally from mid/small-cap (`TOP3000`)—and smaller liquid universes score higher on BRAIN.

5. **Axis 5 — Neutralization / Risk-Grouping Orthogonality:**
   Neutralizing against different grouping structures creates distinct residual PnL curves:
   - Standard GICS: `Market`, `Sector`, `Industry`, `Subindustry`
   - Economic Supply-Chain Clusters (`pv13`): `pv13_h_min2_3000_sector`, `pv13_r2_min2_3000_sector`, `pv13_h_min2_focused_pureplay_3000_sector`, `pv13_hierarchy_min10_3k_all_sector`
   - Dynamic Characteristic Buckets (`bucket`): Beta deciles (`beta_last_60_days_spy`), Size deciles (`cap`), Volatility deciles (`historical_volatility_60`), Liquidity deciles (`adv20 * close`).

6. **Axis 6 — Event / Regime Gating (`trade_when`, `if_else`):**
   Event-driven alphas that only update positions on specific triggers (e.g., high news novelty, earnings release window, volume spike `volume > 1.5 * adv20`, or high idiosyncratic variance `unsystematic_risk_last_60_days > 0.7`) behave very differently from always-on continuous signals.

7. **Axis 7 — Mathematical / Distributional Operator Orthogonality (Ch. 15 Reuleaux Triangle):**
   Vary the statistical lens: OLS regression residuals (`rettype=0`) vs slope (`rettype=2`) vs R² (`rettype=6`), Spearman rank correlation (`ts_corr(rank(x), rank(y), d)`), rolling time-since-peak/trough (`ts_arg_max`, `ts_arg_min`), dispersion/stability (`-ts_std_dev`), or ratio-of-volatilities (`parkinson_volatility_30 / historical_volatility_30`).

8. **Axis 8 — Explicit In-Expression Orthogonalization (When a Good Idea Correlates Too High!):**
   If a great new signal `S` accidentally loads on an existing factor or prior alpha driver `F` (e.g., short-term returns, beta, size, or earnings yield), strip out `F` cleanly inside Fast Expression using `base` operators:
   - **Non-linear Cross-Sectional Orthogonalization (removes linear & non-linear loading on `F`):**
     ```text
     group_neutralize(S, densify(bucket(rank(F), range="0, 1, 0.1")))
     ```
   - **Time-Series Regression Orthogonalization (removes rolling time-series co-movement with `F`):**
     ```text
     ts_regression(zscore(S), zscore(F), 60, lag=0, rettype=0)
     ```
   - **Double Neutralization (e.g., Beta-Neutral + Industry-Neutral):**
     Apply `group_neutralize(S, densify(bucket(rank(beta_last_60_days_spy), range="0, 1, 0.1")))` in the expression and set Simulation Settings Neutralization = `Industry` or `Subindustry`.

### 3.2 Practical Rule for Multi-Pillar Composites vs. Single-Dataset Alphas

- **Do NOT submit multiple composites that share the same core pillars** (e.g., submitting both a 3-pillar and a 4-pillar version of `fnd6 + anl4 + pv13` will fail Self-Correlation `> 0.70`).
- **Best portfolio build strategy:**
  1. Submit **at most ONE** flagship multi-pillar composite per pillar combination.
  2. Submit **clean, standalone single-dataset alphas** across completely separate datasets (`fundamental6` on `TOP1000`, `analyst4` on `TOP3000`, `fundamental2` footnotes, `option8`/`option9`, `news18`/`socialmedia12`, `pv13` graph/customer, `model16`, `model51`).
  3. Log EVERY submitted Alpha ID, dataset, field list, and mechanism in [Section 9](#9-live-alpha-orthogonality-registry) immediately after submission.

---

## 4. Distilled Methodology from Igor Tulchinsky's *Finding Alphas*

### Part I — Philosophy & Alpha Life-Cycle (Ch. 1–3)
- **Change Contains Information (Ch. 1, Igor Tulchinsky):** Markets price static states quickly; *changes* (`A - B`, `A / B`, `ts_rank`, `ts_delta`, `ts_zscore`) carry predictive signal. Good alphas are simple, elegant, insensitive to small parameter changes, work across universes/regions, and reach recent PnL highs.
- **Alpha Life-Cycle & Crowding (Ch. 2, Geoffrey Lauprete):** Profitable alphas attract capital until returns shrink and volatility spikes—creating new patterns for the next generation of alphas. Relative cross-sectional predictions are far easier than absolute price forecasts.
- **The UnRule & Cutting Losses (Ch. 3, Igor Tulchinsky):** *No single rule ever works forever.* Do not fall in love with an expression; cut failing hypotheses immediately and combine many distinct imperfect rules simultaneously.

### Part II — Design, Risk, Overfitting & Robustness (Ch. 4–18)
- **Systematic 7-Step Pipeline & Ch. 6 Case Study (Ch. 4–6):** `Data → Economic Idea → Raw Expression → Neutralization (cuts drawdown dramatically) → Rank/Quantile (tames outliers) → Decay (cuts turnover & boosts IR/Margin) → Robustness Check`.
- **Fundamental Analysis & Sloan Accruals (Ch. 7):** Earnings = Cash Flow + Accruals. Cash-flow earnings persist; accountant-estimated accruals mean-revert (`(cashflow_op - income) / assets`). **Footnotes** (`fundamental2`) are where firms hide accounting changes, dilution, leases, and off-balance-sheet liabilities.
- **Fundamental Law of Active Management (Ch. 8):** `IR = IC * sqrt(Breadth)`. Maximizing active stock count (`~3,000` stocks via `add(..., filter=true)`) directly multiplies Sharpe for the same predictive skill (`IC`).
- **Turnover & Spreads (Ch. 9):** Top 500 US stocks average ~5 bps spread; broader/emerging universes face far wider spreads. Evaluate how well an alpha retains Sharpe as turnover is lowered—that proves true tradability.
- **Overfitting & Multiple Testing (Ch. 10):** Testing just 7 random configurations over 2 years is expected to produce a false Sharpe `> 1.0` with `0` true OS Sharpe. Combat overfitting with economic theory, unit consistency, minimal parameters, longer windows, and tracking trial count.
- **Risk Factors & Portfolio Orthogonality (Ch. 11–12):** Common factors (CAPM Beta, Size, Value, Liquidity, Momentum) are *hedge fund betas* prone to violent deleveraging crashes (e.g., Aug 2007 Quant Crisis). True alpha lives in the **orthogonal complement** of known factors. Apply **second-level thinking**: unappealing/non-obvious to a first-level thinker, logical to a second-level thinker.
- **Drawdowns, Concentration & Quintiles (Ch. 13):** Check that PnL isn't driven by just 1–2 sectors. Inspect quintile monotonicity: ideally Q1 > Q2 > Q3 > Q4 > Q5; when signal concentrates in Q1 & Q5 tails, smooth outer-quantile emphasis (`signed_power(..., 2/3)` or `abs(z) > 1`) boosts Returns while `Truncation = 0.08` caps single-name risk.
- **Data Validation & Diversity (Ch. 14–15):** New datasets deliver both better performance and lower correlation. Different implementations of the same economic driving force (e.g., the "Reuleaux Triangle" of non-round wheels) create diverse, lower-correlation alphas.
- **Robust Statistics (Ch. 16, Michael Kozlov):**
  - Replace fragile Pearson correlation with **Spearman rank correlation** (`ts_corr(rank(x), rank(y), d)`).
  - Use **quantile / Gaussian normalization** (`quantile`, `zscore`, `winsorize(x, std=3 or 4)`) to neutralize non-stationary outliers.
- **Ratio-Like Inputs & Category Discipline (Ch. 17, Yu Huang):** Make every predictor cross-sectionally homogeneous either by comparing to its *own history* (`ts_rank`/`ts_zscore`) or scaling by a *same-category size denominator* (`assets`, `sales`, `enterprise_value`, `cap`). Avoid dumping too many unrelated data frequencies into one unreasoned fit.
- **Signal Processing & Boosting (Ch. 18, Sunny Mahajan):**
  - **Boosting:** Combining multiple weakly/moderately profitable *independent* learners yields a far stronger composite signal.
  - **Digital Filtering:** Low-pass = smooth trend (`ts_decay_linear`/`ts_mean`); High-pass cycle = `x - low_pass(x)` (`ts_av_diff(x, d)` or `ts_regression(x, ts_step(1), d, rettype=0)`).

### Part III — Domain-Specific Alpha Sources (Ch. 19–25)
- **News & Social Media (Ch. 19):** Key dimensions are **Sentiment**, **Novelty** (repeated stories have little edge), **Relevance** (company-specific > macro), **Category** (earnings, M&A, legal), and **Expected vs. Unexpected** (positive tone on already-rallied stocks reverses; unexpected tone on unmoved stocks drifts). **"No news is good news"**: excessive news/buzz increases volatility and prompts institutional risk cuts.
- **Stock Options Market (Ch. 20):** Informed traders use options for leverage and to bypass equity short-sale constraints:
  - **Volatility Skew** (Xing et al. 2010): Steep OTM put skew (`implied_volatility_mean_skew_*`) predicts negative future returns (-10.9%/yr).
  - **Volatility Spread** (Cremers & Weinbaum 2010; Ofek et al. 2004): High call IV minus put IV predicts positive returns (+50 bps/wk).
  - **Put-Call Parity Synthetic Forward** (Ofek et al. 2004): `forward_price / close` dropping reflects hidden equity short-sale borrow fees.
  - **Option Volume & Open Interest** (Johnson & So 2011; Fodor et al. 2010): Rising put OI / high O/S ratio predicts negative equity returns.
- **Momentum, Underreaction & Group Lead-Lag (Ch. 21):** Investors and sell-side analysts underreact to new information (peer pressure causes gradual forecast revisions). Economically linked stocks (product overlap, customers, supply chain) exhibit **lead-lag co-movement**: leaders reprice first, laggards catch up.
- **Financial Statement Analysis (Ch. 22):**
  - **Piotroski Quality (2000):** Positive NI & CFO, CFO > NI, rising ROA/gross margin/asset turnover/current ratio, falling LT debt, no share dilution.
  - **Mohanram Growth Quality (2004):** Industry-relative profitability, low earnings/margin variance, high R&D/Capex intensity relative to assets.
  - **Abarbanell & Bushee Governance (1997):** Falling inventory/sales, falling receivables/sales, rising gross margin, falling SG&A/sales, rising sales/employee.
  - **Beneish & Nichols Short Signals (2009) & Nissim-Penman (2003):** High accruals (sales >> FCF), heavy acquisitions (`fnd6_aqc`), share issuance, high financial leverage (`debt_lt / equity`).
  - **Seasonality & Sector Caveats:** Always take **YoY (`252d`) changes** on quarterly statements to remove seasonality; treat financials/banks carefully (`add(..., filter=true)` when `ebitda`/`enterprise_value` is `NaN`).
- **Institutional & Analyst Research (Ch. 23):** Analysts have **positive bias** (way more buys than sells) and **herding** (reluctance to deviate from consensus). Focus on *revisions*, *deviations from consensus*, and *dispersion* rather than raw ratings.
- **Term Structure & Risk-On/Risk-Off (Ch. 24–25):** Contango vs. backwardation (applies directly to equity option IV term structure `iv_180 / iv_30`!) and volatility-regime conditioning.

### Part IV–V — WebSim/BRAIN & Quant Habits (Ch. 26–34)
- **Seven Habits of Highly Successful Quants (Ch. 34, Richard Hu):** (1) Steady extra effort, (2) Always make sensible economic changes—never blindly tune parameters, (3) Explore new datasets early before crowding, (4) Prioritize genuinely new ideas over minor tweaks, (5) Urgency to test hypotheses, (6) Synergistic collaboration, (7) Set high targets.

---

## 5. Verified Reference: All 66 `base`-Tier Operators

> **Important:** Only these **66 operators** are unlocked at `base` Genius level. Do NOT use un-unlocked operators (`ts_min`, `ts_max`, `ts_ir`, `ts_skewness`, `group_median`, `vec_max`, `vec_count`, etc.) unless you have unlocked higher Genius tiers.

### 5.1 Arithmetic (15)
| Operator | Notes & Usage |
|---|---|
| `abs(x)` | Absolute value |
| `add(x, y, ..., filter = false)` / `x + y` | **Set `filter=true` to treat NaNs as `0` (critical for multi-field breadth!)** |
| `densify(x)` | Compresses sparse grouping buckets (`pv13`, `bucket`) into dense `0..n-1` for speed |
| `divide(x, y)` / `x / y` | Division (`x / 0` becomes `NaN`; **do NOT add `+ 0.0001` to typed fields**) |
| `inverse(x)` | `1 / x` |
| `log(x)` | Natural log (`NaN` for `x <= 0`) |
| `max(x, y, ...)` | Element-wise max across ≥ 2 inputs (NOT rolling time-series max) |
| `min(x, y, ...)` | Element-wise min across ≥ 2 inputs (NOT rolling time-series min) |
| `multiply(x, y, ..., filter = false)` / `x * y` | Set `filter=true` to treat NaNs as `1` |
| `power(x, y)` | `x ^ y` (drops sign for non-integer `y`; prefer `signed_power`) |
| `reverse(x)` | `-x` |
| `sign(x)` | `+1`, `-1`, `0`, or `NaN` |
| `signed_power(x, y)` | `sign(x) * (abs(x) ^ y)` — preserves sign; great for smooth quadratic (`2`) / cubic (`3`) tail conviction |
| `sqrt(x)` | Non-negative square root (`NaN` for `x < 0`) |
| `subtract(x, y, ..., filter = false)` / `x - y` | Left-to-right subtraction; `filter=true` treats NaNs as `0` |

### 5.2 Logical (11)
`and(a, b)`, `or(a, b)`, `not(x)`, `is_nan(x)`, `if_else(cond, val_true, val_false)`, `<`, `<=`, `==`, `>`, `>=`, `!=`.

### 5.3 Time Series (24)
| Operator | Notes & Usage |
|---|---|
| `days_from_last_change(x)` | Days elapsed since `x` last changed (great for stale/fresh fundamental/estimate timing!) |
| `hump(x, hump = 0.01)` | Limits daily change magnitude; **WARNING: `0.01` freezes `TOP3000` alphas!** |
| `kth_element(x, d, k, ignore="NaN")` | `k`-th most recent non-ignored value in past `d` days |
| `last_diff_value(x, d)` | Most recent value in past `d` days different from today's value (great for fundamental step-change!) |
| `ts_arg_max(x, d)` | Days ago (`0`=today) of max value in past `d` days |
| `ts_arg_min(x, d)` | Days ago (`0`=today) of min value in past `d` days |
| `ts_av_diff(x, d)` | `x - ts_mean(x, d)` ignoring NaNs (high-pass cycle extractor!) |
| `ts_backfill(x, lookback = d, k = 1)` | Replaces `NaN` with `k`-th most recent valid value within `d` days (`120` for quarterly, `252` for annual, `<= 5` for IV) |
| `ts_corr(x, y, d)` | Rolling `d`-day Pearson correlation; use `ts_corr(rank(x), rank(y), d)` for Spearman! |
| `ts_count_nans(x, d)` | Count of `NaN`s in past `d` days |
| `ts_covariance(y, x, d)` | Rolling `d`-day covariance |
| `ts_decay_linear(x, d, dense = false)` | Linearly weighted average over `d` days (`dense=false` treats NaNs as `0`) |
| `ts_delay(x, d)` | Value `d` days ago |
| `ts_delta(x, d)` | `x[t] - x[t-d]` |
| `ts_mean(x, d)` | Rolling `d`-day mean |
| `ts_product(x, d)` | Rolling `d`-day product |
| `ts_quantile(x, d, driver="gaussian")` | Rolling `ts_rank` mapped via inverse CDF (`"gaussian"`, `"uniform"`, `"cauchy"`) |
| `ts_rank(x, d, constant = 0)` | Rolling percentile rank in `[0, 1]` over past `d` days (eliminates static style bias!) |
| `ts_regression(y, x, d, lag = 0, rettype = 0)` | Rolling OLS `y ~ α + βx`: `0`=residual, `1`=intercept `α`, `2`=slope `β`, `3`=y_hat, `4`=SSE, `5`=SST, `6`=R², `7`=MSE, `8`=SE(`β`), `9`=SE(`α`). Wrap inputs in `zscore()` if units differ! |
| `ts_scale(x, d, constant = 0)` | Rolling min-max `(x - min)/(max - min) + constant` |
| `ts_std_dev(x, d)` | Rolling `d`-day standard deviation |
| `ts_step(1)` | Day counter incrementing by 1 each day (use as `x` in `ts_regression` for linear trend/detrending!) |
| `ts_sum(x, d)` | Rolling `d`-day sum |
| `ts_zscore(x, d)` | Rolling `(x - mean) / std` |

### 5.4 Cross Sectional (6)
- `normalize(x, useStd = false, limit = 0.0)` — Subtract cross-sectional mean (optional `/ std` and `[-limit, +limit]` clamp).
- `quantile(x, driver = gaussian, sigma = 1.0)` — Cross-sectional rank mapped through inverse CDF (`gaussian` best for Sharpe & low TO; `cauchy` heavier tails but raises TO).
- `rank(x, rate = 2)` — Uniform cross-sectional rank in `[0.0, 1.0]` (`rate=0` exact sorting).
- `scale(x, scale = 1, longscale = 1, shortscale = 1)` — Scales `sum(abs(x)) = scale`.
- `winsorize(x, std = 4)` — Clamps outliers beyond `mean ± std * stddev` (recommended `3` or `4`).
- `zscore(x)` — Cross-sectional `(x - mean) / std`.

### 5.5 Vector (2), Transformational (2) & Group (6)
- **Vector:** `vec_avg(x)`, `vec_sum(x)` (required to reduce `Vector` fields into `Matrix` before time-series/cross-sectional ops).
- **Transformational:**
  - `bucket(rank(x), range="0, 1, 0.1", skipBoth=False, NaNGroup=False)` or `buckets="2,5,6,7,10"` — Creates custom dynamic grouping fields (always wrap in `densify(...)` before `group_*`!).
  - `trade_when(trigger, new_alpha, exit_cond)` — Event-driven trading (`exit_cond = -1` disables exit; exit sets `NaN`).
- **Group:** `group_backfill(x, group, d, std = 4.0)`, `group_mean(x, weight, group)` *(weighted harmonic mean)*, `group_neutralize(x, group)`, `group_rank(x, group)`, `group_scale(x, group)`, `group_zscore(x, group)`.

---

## 6. Verified Reference: All 14 Unlocked Datasets & Exact Field Catalogs

**Account Scope (`USA`, `Delay 1`, `EQUITY`):** Universes `TOP3000`, `TOP2000`, `TOP1000`, `TOP500`, `TOP200`, `TOPSP500`.

| Dataset ID | Category | Fields | Inst Cov | Value Score | Crowdedness (Alphas) | Notes |
|---|---|---:|---:|---:|---:|---|
| `model16` | Model | 24 | 56%–100% | **7** | **16,862** (very low!) | **Underutilized (0 daily quota!)** |
| `model51` | Model | 16 | **96%** | **7** | **48,914** (very low!) | SPY beta, corr, systematic/idiosyncratic risk |
| `option8` | Option | 64 | **97%** | **6** | 269,230 | IV surface, skew, Parkinson & hist vol |
| `option9` | Option | 74 | **98%** | **6** | **108,861** (low!) | Breakevens, synthetic forwards, PCR OI & Vol |
| `analyst4` | Analyst | 1,324 | 73%–100% | **5** | 818,758 | Guidance, consensus, dispersion, broker revisions |
| `fundamental2` | Fundamental | 766 | 44%–93% | 3 | **154,858** (low!) | Accounting footnotes (SBC, leases, cash taxes) |
| `fundamental6` | Fundamental | 886 | 50%–100% | 3 | 946,333 | Core financial statements |
| `news18` | News | 121 | 73%–100% | 3 | **64,334** (low!) | RavenPack sentiment, novelty, relevance |
| `news12` | News | 875 | 82% | 3 | 206,924 | US News data |
| `pv13` | Price Volume | 165 | 80%–100% | 2 | **174,676** (low!) | Revere supply-chain/peer clusters & returns |
| `socialmedia8` | Social Media | 4 | **100%** | 2 | **18,686** (very low!) | Twitter sentiment Z-score & tweet volume |
| `socialmedia12` | Social Media | 18 | **99%–100%** | 2 | **67,979** (low!) | Sentiment & buzz volume |
| `pv1` | Price Volume | 24 | **100%** | 2 | 2,416,922 (crowded) | Core OHLCV, VWAP, cap, sharesout, groups |
| `univ1` | Price Volume | 6 | 100% | 3 | 133 | `top3000`, `top2000`, `top1000`, `top500`, `top200`, `topsp500` |

### Verified Field Catalogs (100% Live-Confirmed IDs)

- **`pv1` (All 24):**
  - *Matrix:* `open`, `high`, `low`, `close`, `vwap`, `volume`, `adv20`, `returns`, `cap`, `sharesout`, `dividend`, `split`, `adjfactor`
  - *Group:* `market`, `sector`, `industry`, `subindustry`, `country`, `currency`, `exchange`
  - *Symbol:* `cusip`, `isin`, `sedol`, `ticker`
- **`option8` (All 64, Matrix, 95%–98% cov):**
  - `historical_volatility_{10,20,30,60,90,120,150,180}`
  - `parkinson_volatility_{10,20,30,60,90,120,150,180}`
  - `implied_volatility_call_{10,20,30,60,90,120,150,180,270,360,720,1080}`
  - `implied_volatility_put_{10,20,30,60,90,120,150,180,270,360,720,1080}`
  - `implied_volatility_mean_{10,20,30,60,90,120,150,180,270,360,720,1080}`
  - `implied_volatility_mean_skew_{10,20,30,60,90,120,150,180,270,360,720,1080}` *(IV 90% moneyness − IV 110% moneyness)*
- **`option9` (All 74, Matrix, 98% cov):**
  - `call_breakeven_{10..1080}`, `put_breakeven_{10..1080}`, `option_breakeven_{10..1080}`, `forward_price_{10..1080}`
  - `pcr_oi_{10..1080,all}`, `pcr_vol_{10..1080,all}`
- **`model16` (All 24, Matrix — 0 Daily Quota Underutilized!):**
  - *100% cov derivative ranks (note: empirically inverted sign on `TOP3000` — test negated `-` and `ts_rank`!):* `analyst_revision_rank_derivative`, `cashflow_efficiency_rank_derivative`, `composite_factor_score_derivative`, `earnings_certainty_rank_derivative`, `growth_potential_rank_derivative`, `multi_factor_acceleration_score_derivative`, `multi_factor_static_score_derivative`, `relative_valuation_rank_derivative`
  - *37–38% cov backfilled / 29–30% raw scores:* `fscore_bfl_{growth,momentum,profitability,quality,value,surface,surface_accel,total}` & `fscore_{...}`
- **`model51` (All 16, Matrix, 94%–98% cov):**
  - `beta_last_{30,60,90,360}_days_spy`
  - `correlation_last_{30,60,90,360}_days_spy`
  - `systematic_risk_last_{30,60,90,360}_days` *(SPY regression R²)*
  - `unsystematic_risk_last_{30,60,90,360}_days` *(Idiosyncratic variance `1 - R²`)*
- **`socialmedia12` (All 18) & `socialmedia8` (All 4):**
  - *Matrix (`100%` cov):* `scl12_buzz`, `scl12_sentiment`, `snt_buzz`, `snt_buzz_bfl`, `snt_buzz_ret`, `snt_value` (plus `*_fast_d1` at 98% cov)
  - *Vector:* `scl12_buzzvec`, `scl12_sentvec`, `scl12_typevec`, `scl12_alltype_buzzvec`, `scl12_alltype_sentvec`, `scl12_alltype_typevec`
  - *`socialmedia8` Matrix (`100%` cov):* `snt_social_value`, `snt_social_value_fast_d1`, `snt_social_volume`, `snt_social_volume_fast_d1`
- **`news18` (RavenPack, Top 40):**
  - *Matrix (`100%` cov, sparse on no-news days → always `ts_backfill` or smooth!):* `mean_event_novelty_score`, `mean_earnings_evaluation_sentiment`, `mean_merger_acquisition_sentiment`, `mean_news_impact_projection`, `mean_composite_sentiment_score`, `mean_equity_sentiment_score`, `mean_editorial_commentary_sentiment`, `mean_corporate_action_sentiment`, `mean_event_sentiment_score`, `mean_entity_relevance_score`
  - *Vector (use `vec_avg`/`vec_sum`):* `nws18_bam`, `nws18_bee`, `nws18_ber`, `nws18_event_relevance`, `nws18_qcm`, `nws18_qep`, `nws18_qmb`, `nws18_relevance`, `nws18_ssc`, `event_novelty_score_2`, `global_event_novelty_score_2`, `news_impact_projection_score`, `equity_sentiment_score`, `earnings_evaluation_sentiment`, `event_sentiment_score`, `composite_sentiment_score_2`, `corporate_action_sentiment`, `story_event_record_count_fast_d1`
- **`pv13` (Revere Relationship / Supply Chain):**
  - *Group (`100%` cov — wrap in `densify(...)`):* `pv13_h_min2_3000_sector`, `pv13_r2_min2_3000_sector`, `pv13_r2_min20_3000_sector`, `pv13_h_min2_focused_pureplay_3000_sector`, `pv13_hierarchy_min10_3k_all_sector`, `pv13_hierarchy_min20_3k_sector`, `pv13_di_5l`, `pv13_di_6l`, `pv13_rcsed_6l`
  - *Matrix:* `rel_num_all` (99%), `rel_ret_all` (96% — peer return), `pv13_custretsig_retsig` (93% — customer return sign), `pv13_com_rk_au` (91%), `pv13_ompetitorgraphrank_hub_rank` (91% — exact spelling!), `pv13_com_page_rank` (91%), `rel_num_comp` (89%), `rel_ret_comp` (82% — competitor return), `pv13_ustomergraphrank_auth_rank` (79% — exact spelling!), `pv13_ustomergraphrank_hub_rank` (79%), `pv13_ustomergraphrank_page_rank` (79%), `rel_num_part` (78%)
- **`fundamental6` (Core Accounting, Matrix — use `ts_backfill(..., 120)` + `add(..., filter=true)`):**
  - *Income/Margins:* `revenue`, `sales`, `sales_growth`, `sales_ps`, `cogs`, `fnd6_newa1v1300_gp`, `operating_expense`, `sga_expense`, `rd_expense`, `operating_income`, `ebitda`, `ebit`, `depre_amort`, `fnd6_am`, `interest_expense`, `pretax_income`, `income_tax`, `income_beforeextra`, `income`
  - *Cash Flow:* `cashflow`, `cashflow_op`, `cashflow_invst`, `cashflow_fin`, `cashflow_dividends`, `capex`, `fnd6_fopo`, `fnd6_aqc`, `fnd6_dltis`, `fnd6_dltr`
  - *Balance Sheet:* `assets`, `assets_curr`, `cash`, `cash_st`, `receivable`, `inventory`, `inventory_turnover`, `ppent`, `goodwill`, `fnd6_intan`, `working_capital`, `invested_capital`, `liabilities`, `liabilities_curr`, `fnd6_newqv1300_lltq`, `fnd6_cptnewqv1300_apq`, `fnd6_drc`, `fnd6_drlt`, `debt`, `debt_lt`, `debt_st`, `equity`, `fnd6_teq`, `retained_earnings`, `bookvalue_ps`, `enterprise_value`, `return_assets`, `return_equity`, `employee`, `fnd6_newqv1300_cshoq`
- **`fundamental2` (Footnotes, Matrix, 77%–93% cov — use `ts_backfill(..., 252)`):**
  - `common_stock_shares_outstanding_count` (93%), `allocated_sbp_expense_total` (86%), `net_deferred_tax_assets_liabilities_2` (85%), `income_tax_expense_total_3` (84%), `deferred_tax_liabilities_total_4` (84%), `unrecognized_compensation_cost_nonvested_awards` (83%), `deferred_tax_assets_net_value` (83%), `income_taxes_paid_total` (82%), `operating_leases_minimum_payments_due_year2` (82%), `operating_leases_min_payments_3y` (82%), `current_minimum_operating_lease_payment` (82%), `option_awards_granted_count` (81%), `ppe_gross_value` (81%), `share_award_expense_total` (80%), `non_option_equity_awards_granted_count` (80%), `income_tax_expense_total` (80%), `net_interest_paid` (80%), `sbp_equity_nonvested_count` (80%), `current_income_tax_expense_amount` (79%), `accumulated_depreciation_depletion_amortization_ppne` (79%), `debt_repayments_total_2` (79%), `annual_deferred_income_tax_expense` (78%), `future_minimum_operating_lease_payments` (78%), `comprehensive_income_net_tax` (78%), `deferred_tax_assets_loss_carryforward` (77%)
- **`analyst4` (Estimates, Guidance, Dispersion & Broker Revisions):**
  - *Matrix Actuals & Consensus:* `actual_eps_value_quarterly` (100%), `actual_sales_value_annual` (99%), `ebitda_reported_value` (81%), `free_cash_flow_reported_value` (53%), `earnings_per_share_median_value` (100%), `anl4_qfv4_median_eps` (100%), `anl4_afv4_median_eps` (100%), `anl4_qfv4_eps_low` (100%), `earnings_per_share_maximum` (100%), `sales_estimate_average_annual` (100%), `sales_estimate_median_quarterly` (100%), `sales_estimate_maximum` (100%), `sales_estimate_minimum` (100%), `ebit_avg` (91%), `est_sales` (75%)
  - *Matrix Dispersion:* `earnings_per_share_standard_deviation` (72%), `anl4_qfv4_dts_spe` (72%), `sales_estimate_dispersion` (68%), `ebit_stddev` (63%), `adj_net_income_stddev` (56%), `ebitda_stddev` (49%)
  - *Matrix Guidance (`100%` cov):* `min_adjusted_net_income_guidance`, `max_adjusted_net_income_guidance`, `max_adjusted_eps_guidance`, `eps_adjusted_min_guidance_qtr`, `sales_max_guidance_quarterly`, `sales_min_guidance_quarterly`, `operating_profit_max_guidance_qtr`, `max_free_cashflow_guidance`, `min_free_cashflow_guidance`, `net_debt_min_guidance_qtr`, `net_debt_max_guidance_qtr`
  - *Matrix Revision Flags:* `anl4_epsa_flag` (100%), `anl4_tbve_ft` (93%), `anl4_fcfps_flag` (89%), `anl4_epsr_flag` (87%), `anl4_ebitda_flag` (86%), `anl4_cfo_flag` (83%), `anl4_cff_flag` (82%)
  - *Vector (wrap in `vec_avg` / `vec_sum`):* `anl4_dez1basicafv4_est` / `_preest` (100%), `anl4_dez1basicqfv4_est` / `_preest` (100%), `eps_estimate_value` / `eps_previous_estimate_value` (99%), `sales_estimate_value` / `sales_previous_estimate_value` (99%), `anl4_detailrecv4_est` (100%), `anl4_fs_detail_rec_v4_nd_estimate` (98%)

---

## 7. Empirical Pitfalls & Proven Breakthroughs

Lessons verified directly across 54 live `USA Delay-1` simulations (`2019–2023`):

| What Failed / Pitfall | Exact Empirical Evidence | Proven Fix |
|---|---|---|
| Static fundamental levels (`cf_accrual`, `fcf_yield`, `sbc_overhang`) | Crashed `-2.90` Sharpe in 2020 (Value-vs-Growth rotation) | Use own-history **`ts_rank(..., 252)`** or `ts_zscore(..., 252)` — turned `fundamental6` positive in **all 5 years** (`1.87` Sharpe on `TOP1000`) |
| Adding `+ 0.0001` to typed denominators | Triggered `UNITS` warnings (`expected Unit[CSPrice:1]`) | Remove `+ 0.0001`; BRAIN handles `/ 0` safely as `NaN` |
| Regressing `returns` on `rel_ret_all` raw | Triggered `UNITS` warning (`TSPrice:1` vs `Unit[]`) | Wrap both in **`zscore(...)`** inside `ts_regression` (unit-clean + Kozlov outlier robustness) |
| Combining partial-coverage fields with plain `+` | Dropped ~1,000 stocks (financials missing `ebitda`/`enterprise_value`), cutting `TOP1000` Fitness from `1.74` down to `1.22` | Center around `0` (`- 0.5`) and use **`add(..., filter=true)`** to preserve ~100% breadth |
| `hump(x, hump=0.01)` on `TOP3000` | Froze rebalancing (`Turnover` collapsed to `0.41%–1.29%`) | Remove `hump=0.01`; use clean `Decay = 6–12` or `ts_decay_linear` |
| Heavy-tailed `quantile(..., driver=cauchy)` | Inflated TO (`15% → 23.5%`), cut Sharpe (`1.90 → 1.56`) & doubled DD (`4.94% → 8.76%`) | Use **Gaussian `quantile(...)`** for peak Sharpe/DD, or smooth **`signed_power(quantile(...), 2)` / `3`** for higher Returns & Margin without TO blowup |
| Over-smoothing short-term reversion (`10d` + `Decay=12`) | Erased standalone `pv13` residual (`1.56 → 0.19`) | Keep reversion components at natural horizons (`5d` / `10d`) and smooth only moderately (`Decay = 6–10`) |
| Unbackfilled `news18` fields | Dropped L/S to `~850` (`CONCENTRATED_WEIGHT` fail, `76.5%` TO) | Apply `ts_backfill(..., 20)` + `ts_decay_linear(..., 20)` |
| Assumed positive sign on `model16` `*_rank_derivative` | Raw composite gave `-0.81` Sharpe, `-79.5 bps` Margin | Inverted (`-`) flipped sign to `+0.79` Sharpe (`Underutilized`, 0 quota!) — investigate individual fields + `ts_rank` |

---

## 8. 10 Unexplored Orthogonal Alpha Blueprints

> **Guaranteed Uniqueness Design:** None of these 10 blueprints reuse our already-built core trio (`cashflow_op`/`operating_income` yield `ts_rank`, `anl4_dez1` EPS revisions, or `rel_ret_all` regression residual). Build and test these one by one to grow a deeply uncorrelated portfolio (`< 0.50` pairwise self-correlation!).

1. **Forensic Footnotes Time-Series Deterioration (`fundamental2` only, `Industry`, `Decay=0–4`, `TOP3000`/`TOP1000`):**
   - *Thesis (Ch. 7 & Ch. 22):* Instead of static levels (which failed in Round 1), measure **252-day own-history increases** in off-balance-sheet obligations & dilution (`-ts_rank(ts_backfill(unrecognized_compensation_cost_nonvested_awards, 252) / cap, 252)`, `-ts_rank(ts_backfill(future_minimum_operating_lease_payments, 252) / cap, 252)`) paired with rising cash-tax discipline (`ts_rank(ts_backfill(income_taxes_paid_total, 252) / cap, 252)`) and debt paydowns (`ts_rank(ts_backfill(debt_repayments_total_2, 252) / cap, 252)`).
2. **Deferred Revenue & Working-Capital Efficiency Momentum (`fundamental6` unused fields, `Subindustry`, `Decay=4`):**
   - *Thesis (Ch. 22 Abarbanell-Bushee):* Uses completely different accounting lines than cashflow/OI: surging upfront customer bookings (`ts_rank(ts_backfill(fnd6_drc, 120) / ts_backfill(sales, 120), 252)`), tightening receivables (`-ts_rank(ts_backfill(receivable, 120) / ts_backfill(sales, 120), 252)`), and tightening inventory (`-ts_rank(ts_backfill(inventory, 120) / ts_backfill(sales, 120), 252)`), combined via `add(..., filter=true)`.
3. **Options Volatility-of-Volatility & Parkinson-to-Close Range Ratio (`option8` time-series changes, `Market`/`Sector`, `Decay=6–10`):**
   - *Thesis (Ch. 20 & Ch. 24):* Rather than raw IV levels/skew, test **changes in the Variance Risk Premium** (`ts_zscore(implied_volatility_mean_30 / historical_volatility_30, 60)`), **intraday-vs-close volatility efficiency** (`-ts_mean(parkinson_volatility_30 / historical_volatility_30, 10)`), and **skew change** (`-ts_delta(implied_volatility_mean_skew_60 / implied_volatility_mean_60, 20)`), optionally beta-bucket neutralized via `model51`!
4. **Options Breakeven Range Compression & Put-Call Parity Change (`option9` time-series changes, `Sector`, `Decay=6–10`):**
   - *Thesis (Ch. 20 Ofek et al. / Fodor et al.):* Measure *changes* in implied borrow carry (`ts_zscore(forward_price_90 / close, 60)`), *changes* in call-vs-put breakeven asymmetry (`ts_zscore((call_breakeven_60 - close) / (close - put_breakeven_60), 60)`), and *falling* put-call open interest (`-ts_rank(pcr_oi_all, 120)`).
5. **Analyst Management Guidance Range & Dispersion Contraction (`analyst4` unused guidance/dispersion/rec fields, `Industry`, `Decay=6`):**
   - *Thesis (Ch. 23 Herding & Uncertainty):* Completely separate from `anl4_dez1` EPS revisions! Track rising management guidance midpoint (`ts_rank((sales_max_guidance_quarterly + sales_min_guidance_quarterly) / cap, 120)`), **narrowing guidance uncertainty** (`-ts_rank((sales_max_guidance_quarterly - sales_min_guidance_quarterly) / sales_max_guidance_quarterly, 120)`), **falling analyst dispersion** (`-ts_rank(ts_backfill(earnings_per_share_standard_deviation, 60) / close, 120)`), and broker recommendation drift (`ts_delta(ts_mean(vec_avg(anl4_fs_detail_rec_v4_nd_estimate), 20), 60)`).
6. **Underutilized `model16` Time-Series Acceleration (0 Daily Quota!, `Industry`/`Subindustry`, `Decay=4–8`):**
   - *Thesis (Ch. 1 & Ch. 14):* We found `model16` has 0 daily quota and inverted raw sign (`-0.81`). Probe **each of the 8 `100%`-coverage `*_rank_derivative` fields individually** with `ts_rank(..., 120)` / `ts_delta(..., 60)` and both signs (`+` and `-`) across `TOP1000` & `TOP3000`, plus `fscore_bfl_surface_accel` backfilled via `group_backfill`.
7. **Systematic vs. Idiosyncratic Risk Regime Shift (`model51` + `pv1`, `Industry`, `Decay=8`):**
   - *Thesis (Ch. 11–12):* Stocks whose market correlation (`correlation_last_60_days_spy`) or beta (`beta_last_60_days_spy`) is *falling* relative to their own 252-day history (`-ts_rank(beta_last_60_days_spy, 252)`) while idiosyncratic variance share rises (`ts_rank(unsystematic_risk_last_60_days, 120)`) exhibit distinct defensive/alpha-driven returns—and you can gate momentum vs. reversion by `systematic_risk_last_60_days`!
8. **Supply-Chain Graph Centrality & Customer-Competitor Divergence (`pv13` unused graph fields, `Subindustry` / `pv13_r2_min2_3000_sector`, `Decay=6–10`):**
   - *Thesis (Ch. 21):* Completely separate from `rel_ret_all`! Use **competitor returns (`rel_ret_comp`)**, **customer PageRank/HITS authority (`pv13_ustomergraphrank_page_rank`, `pv13_com_page_rank`)**, and **customer return sign (`pv13_custretsig_retsig`)** interacted with volume/returns (e.g., central suppliers whose customers rallied while the supplier's volume remained quiet).
9. **Event-Gated RavenPack Earnings & Corporate-Action Drift (`news18`, `Subindustry`, `Decay=6–10`):**
   - *Thesis (Ch. 19 Expected vs. Unexpected News):* Use `trade_when` gated on **high novelty & high relevance** (`mean_event_novelty_score > 70` and `mean_entity_relevance_score > 75`) on specific high-impact categories (`mean_earnings_evaluation_sentiment`, `mean_corporate_action_sentiment`, `mean_news_impact_projection`), conditioned on price not having already overreacted!
10. **Social Attention Contrarian & Volume-Stability Alpha (`socialmedia8` + `socialmedia12`, `Subindustry`, `Decay=8–12`, `TOP1000`):**
    - *Thesis (Ch. 19 "No News is Good News"):* Combine `socialmedia8`'s 100%-coverage `snt_social_value` / `snt_social_volume` (only 18,686 alphas platform-wide!) with `-ts_std_dev(scl12_buzz, 20)` and `-ts_zscore(snt_social_volume, 60)` (penalize sudden retail tweet spikes while rewarding steady positive sentiment).

---

## 9. Live Alpha Orthogonality Registry

> **How to Use This Registry:** Whenever you submit an alpha on BRAIN, mark `Status = SUBMITTED` and record its `Cluster Tag`, `Datasets`, and `Core Fields`. **Never build a new alpha in an already-SUBMITTED Cluster Tag** unless you are intentionally replacing it with a `>= 1.10x` higher-Sharpe version.

### Already SUBMITTED / ACTIVE Alphas on Account (13 Total — Checked `2026-12-18`, DO NOT DUPLICATE!)

> **Critical Overlap Warning:** Your submitted pool is heavily concentrated in **Options `pcr_oi` + `implied_volatility_call` (5 alphas)** and **Intraday / OHLC `horro` / `returns` Reversion (6 alphas)**. New alphas MUST avoid those two families and target completely untouched datasets (`fundamental2`, unused `fundamental6` working capital, `model16`, `model51`, `news18`, `socialmedia8/12`, unused `analyst4` guidance/dispersion/PEAD, unused `pv13` graph/competitor/customer).

| Alpha ID | Name | Submitted (EST) | Universe | Rating | Sharpe | Fitness | TO | Returns | DD | Margin | Family / Core Fields (Avoid!) |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| **`QPNmGGXG`** | Day 11 - II | 12/17/2026 | `TOP3000` | Good | 1.91 | 1.84 | 17.51% | 16.31% | 7.16% | 18.63 bps | **`CL-1A`** `fnd6` (`cashflow_op`/`operating_income`) + `anl4_dez1` + `pv13` `rel_ret_all` |
| **`Xgvqxpm1`** | Day 11 - I | 12/17/2026 | `TOP3000` | Excellent | 2.01 | 2.11 | 7.10% | 13.84% | 7.23% | 38.97 bps | `goodwill/ppent` × `anl4_fs_actual_1qf` (`netprofita/ebitda`, `anl4_capex_high`, `grossincome/ebitda`) − `netprofit_number` |
| **`WjomnVwG`** | Day 10 | 12/16/2026 | `TOP3000` | Spectacular | 1.88 | 4.00 | 7.02% | 56.63% | 28.45% | 161.40 bps | Intraday `close/open` + CLV + `anl4` `grossincome/ebitda` `group_mean` |
| **`wp2p3o31`** | day 9 | 12/15/2026 | `TOP3000` | Spectacular | 2.39 | 5.60 | 10.05% | 68.64% | 22.56% | 136.57 bps | Intraday `close/open` `horro` + `anl4` `grossincome/ebitda` |
| **`wp37Pewx`** | day 8 | 12/14/2026 | `TOP3000` | — | 2.51 | 2.49 | — | — | — | — | Options `pcr_oi_150` + `implied_volatility_call_150` `trade_when` |
| **`j2oOo67O`** | day 7 | 12/13/2026 | `TOP3000` | — | 1.79 | 1.41 | — | — | — | — | Options `pcr_oi_90/20` + `implied_volatility_call_60` `trade_when` |
| **`88VV1NZl`** | day 6 | 12/12/2026 | `TOP3000` | Good | 1.73 | 1.69 | 15.16% | 14.51% | 9.22% | 19.13 bps | Options `pcr_oi_30` + `implied_volatility_call_30` `trade_when` |
| **`2r9m7VJP`** | alpha correct | 12/11/2026 | `TOP3000` | Average | 1.91 | 1.03 | 56.33% | 16.41% | 6.93% | 5.83 bps | Short-term `returns` reversion (`ts_sum(returns,2)/ts_std_dev(returns,10)`) |
| **`3q1X0XAQ`** | day 5 | 12/11/2026 | `TOP3000` | Spectacular | 1.99 | 3.24 | — | — | — | — | Intraday `close/open` / `cap` `horro` reversion |
| **`blJQ5RQr`** | day 4 | 12/10/2026 | `TOP3000` | Spectacular | 2.28 | 2.88 | 4.80% | 19.99% | 8.85% | 83.38 bps | Options `pcr_oi_150/20` + `implied_volatility_call_150` `trade_when` |
| **`783d85g2`** | Ahmad Tijani | 12/09/2026 | `TOP3000` | Excellent | 1.83 | 2.14 | 5.01% | 17.14% | 10.07% | 68.48 bps | Options `pcr_oi_120/30` + `implied_volatility_call_120` `trade_when` |
| **`A1eOambQ`** | alpha ahmad | 12/08/2026 | `TOP3000` | — | 2.11 | 4.60 | — | — | — | — | Intraday `close/open` / `cap` `horro` reversion |
| **`GrX09JwZ`** | anonymous | 12/07/2026 | `TOP3000` | Spectacular | 1.70 | 3.48 | — | — | — | — | Intraday OHLC `(high+low+close)/(3*open)-1` vol-weighted reversion (`decay=350`) |

### Unsubmitted Passing Alphas from Rounds 1–6 (Check Self-Corr Against `QPNmGGXG`!)

| Cluster Tag | Live Alpha ID | Status | Universe | Neut / Decay | Rating | Sharpe | Fitness | TO | Returns | DD | Margin | Sub-U | Datasets & Core Fields Used |
|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **`CL-1A`** *(3-Pillar Composite)* | `XgvXndxx` | Unsubmitted | `TOP3000` | Subind / 8 | **Good** | **2.21** | **1.85** | 18.08% | 12.62% | 5.12% | 13.96 bps | 1.62 | Same pillars as submitted `QPNmGGXG` *(expected > 0.70 corr!)* |
| **`CL-1A`** *(Cubic Ind-Neut)* | `QPNmGGXG` | **SUBMITTED** | `TOP3000` | Ind / 12 | **Good** | 1.91 | **1.84** | 17.51% | **16.31%** | 7.16% | **18.63 bps** | 1.36 | Submitted on 12/17/2026 as "Day 11 - II" |
| **`CL-1A`** *(4-Pillar + PV)* | `LLmOdLYv` | Unsubmitted | `TOP3000` | Subind / 10 | **Good** | 2.14 | 1.84 | 17.25% | 12.73% | 5.16% | 14.76 bps | 1.42 | Same + `pv1` Spearman *(expected > 0.70 corr with `QPNmGGXG`!)* |
| **`CL-1A`** *(5-Pillar + Soc/News)* | `YPEX01Vq` | Unsubmitted | `TOP3000` | Subind / 10 | **Good** | 2.09 | 1.81 | 18.96% | 14.17% | 5.44% | 14.94 bps | 1.25 | Same + `scl12_buzz`, `mean_composite_sentiment_score` *(expected > 0.70 corr!)* |
| **`CL-2A`** *(Pure Fnd6 TOP1000)* | `le5JlQOO` | Unsubmitted | **`TOP1000`** | Subind / 6 | **Good** | 1.83 | **1.74** | 11.43% | 11.32% | 6.52% | **19.81 bps** | **1.69** | `fundamental6` (`cashflow_op`, `operating_income`, `enterprise_value`) + `pv1` (`cap`) — quadratic |
| **`CL-2A`** *(Ultra-Low TO)* | `1Yl6d1NW` | Unsubmitted | **`TOP1000`** | Subind / 6 | **Good** | 1.87 | 1.66 | **9.34%** | 9.87% | **5.11%** | **21.13 bps** | 1.56 | Same as `le5JlQOO` (Gaussian) |
| **`CL-3A`** *(Pure Anl4 TOP3000)* | `e7Ve0rv6` | Unsubmitted | `TOP3000` | Ind / 6 | Average | 1.61 | 1.34 | 18.25% | 12.63% | 6.23% | 13.84 bps | 1.02 | `analyst4` (`anl4_dez1basicafv4_est/preest`, `anl4_afv4_median_eps`, `sales_estimate_average_annual`) + `pv1` |
| **`CL-3A`** *(Simple Anl4)* | `j2PNdEzO` | Unsubmitted | `TOP3000` | Ind / 5 | Average | 1.51 | 1.17 | 13.68% | 8.19% | 5.24% | 11.98 bps | 1.00 | Simpler 2-component version of `e7Ve0rv6` |

### Early Untouched-Cluster Probes (`2026-12-18`, Pre-Restart)

| Probe | Live Alpha ID | Dataset | Universe / Neut / Decay | Sharpe | Fitness | TO | Returns | DD | Margin | Yearly Sharpes (2019–2023) | Notes |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---|
| **U1** | `E58r88Z9` | `option8` | `TOP3000` / Subind / 6 | 0.14 | 0.02 | 37.70% | 0.55% | 6.45% | 0.29 bps | `-1.84, 0.01, 2.31, -0.30, 0.45` | Weak / noisy |
| **U2** | `npeOerlM` | `option9` | `TOP3000` / Subind / 6 | 0.20 | 0.03 | 31.66% | 0.72% | 10.06% | 0.46 bps | `0.04, 1.44, -0.71, -1.02, 1.89` | Weak / overlaps option family |
| **U3** | `VkmYmRlJ` | `model16` (0 quota!) | `TOP3000` / Subind / 6 | **0.91** | 0.63 | **2.13%** | 6.04% | 13.33% | **56.83 bps** | `1.17, -1.39, 1.67, 1.66, 0.19` | **Promising 0-quota signal!** Needs 2020 drawdown protection / `TOP1000` / sub-field check |
| **U4–U6** | *In progress (Sim 58–60)* | `model51`, `fundamental2`, `fnd6 WC` | — | — | — | — | — | — | — | — | Started before restart — harvest next session! |

### Future Alpha Slot Tracker (Fill In As You Discover New Unique Clusters!)

| Cluster Tag | Alpha ID | Status | Universe | Datasets / Core Fields | Mechanism & Horizon | Sharpe | Fitness | Max Self-Corr |
|---|---|---|---|---|---|---:|---:|---:|
| **`CL-4` (`fundamental2`)** | *TBD* | Open | `TOP3000` / `TOP1000` | Footnotes: SBC, leases, cash taxes, debt repay | 252d own-history deterioration | — | — | — |
| **`CL-5` (`fundamental6` WC)** | *TBD* | Open | `TOP3000` / `TOP1000` | `fnd6_drc`, `receivable`, `inventory`, `sales` | 252d working-cap & deferred-rev efficiency | — | — | — |
| **`CL-6` (`option8`)** | *TBD* | Open | `TOP3000` / `TOP1000` | `implied_volatility_*`, `parkinson_volatility_*`, `skew` | 10–60d VRP / vol-ratio / skew change | — | — | — |
| **`CL-7` (`option9`)** | *TBD* | Open | `TOP3000` / `TOP1000` | `forward_price_*`, `*_breakeven_*`, `pcr_oi_*` | 20–120d parity borrow carry & OI flow | — | — | — |
| **`CL-8` (`analyst4` Guid/Disp)** | *TBD* | Open | `TOP3000` | `*_guidance_*`, `*_standard_deviation`, `anl4_fs_detail_rec_*` | 60–120d guidance tightness & dispersion drop | — | — | — |
| **`CL-9` (`model16`)** | *TBD* | Open | `TOP1000` / `TOP3000` | `*_rank_derivative`, `fscore_bfl_*` (0-quota!) | 60–120d style acceleration | — | — | — |
| **`CL-10` (`model51`)** | *TBD* | Open | `TOP3000` | `beta_last_*`, `correlation_last_*`, `unsystematic_risk_*` | 60–252d beta/idiosyncratic regime shift | — | — | — |
| **`CL-11` (`pv13` Graph)** | *TBD* | Open | `TOP3000` | `pv13_*graphrank*`, `rel_ret_comp`, `pv13_custretsig_retsig` | 5–20d supply-chain centrality & customer drift | — | — | — |
| **`CL-12` (`news18`)** | *TBD* | Open | `TOP3000` | `mean_earnings_evaluation_sentiment`, `novelty`, `relevance` | Event-gated (`trade_when`) unexpected news | — | — | — |
| **`CL-13` (`socialmedia8/12`)** | *TBD* | Open | `TOP1000` / `TOP3000` | `snt_social_value`, `snt_social_volume`, `scl12_buzz` | 10–60d calm attention & contrarian hype | — | — | — |

### Verified Expressions Already Built on This Account (Reference Only — Do Not Clone!)

- **`CL-1A` Flagship (`XgvXndxx` — `TOP3000`, Subindustry, Decay `8`, Truncation `0.08`, Sharpe `2.21`, Fitness `1.85`):**
  ```text
  fnd = add(group_rank(ts_rank(ts_backfill(cashflow_op, 120) / enterprise_value, 252), industry) - 0.5, group_rank(ts_rank(ts_backfill(operating_income, 120) / cap, 252), industry) - 0.5, filter=true);
  anl = add(group_rank(ts_mean(vec_avg(anl4_dez1basicafv4_est) / abs(vec_avg(anl4_dez1basicafv4_preest)), 20), industry) - 0.5, group_rank(ts_rank(ts_backfill(anl4_afv4_median_eps, 60) / close, 60), industry) - 0.5, group_rank(ts_rank(ts_backfill(sales_estimate_average_annual, 60) / cap, 60), industry) - 0.5, filter=true);
  peer = group_neutralize(-quantile(ts_decay_linear(ts_regression(zscore(returns), zscore(rel_ret_all), 20, lag=0, rettype=0), 5)), densify(pv13_h_min2_3000_sector));
  quantile(add(quantile(fnd), quantile(anl), peer, filter=true))
  ```
- **`CL-1A` Cubic Industry-Neutral (`QPNmGGXG` — `TOP3000`, Industry, Decay `12`, Truncation `0.08`, Sharpe `1.91`, Fitness `1.84`, Returns `16.31%`, Margin `18.63 bps`):** Same `fnd`, `anl`, `peer` as `XgvXndxx` with final line `signed_power(quantile(add(quantile(fnd), quantile(anl), peer, filter=true)), 3)`.
- **`CL-2A` Single-Dataset Liquid `TOP1000` (`le5JlQOO` — `TOP1000`, Subindustry, Decay `6`, Truncation `0.08`, Sharpe `1.83`, Fitness `1.74`, TO `11.43%`, Margin `19.81 bps`):**
  ```text
  cf_ev = ts_rank(ts_backfill(cashflow_op, 120) / enterprise_value, 252) - 0.5;
  oi_ev = ts_rank(ts_backfill(operating_income, 120) / enterprise_value, 252) - 0.5;
  cf_cap = ts_rank(ts_backfill(cashflow_op, 120) / cap, 252) - 0.5;
  oi_cap = ts_rank(ts_backfill(operating_income, 120) / cap, 252) - 0.5;
  signed_power(quantile(group_zscore(add(cf_ev, oi_ev, cf_cap, oi_cap, filter=true), industry)), 2)
  ```
- **`CL-3A` Standalone Analyst4 (`e7Ve0rv6` — `TOP3000`, Industry, Decay `6`, Truncation `0.08`, Sharpe `1.61`, Fitness `1.34`):**
  ```text
  rev = group_rank(ts_mean(vec_avg(anl4_dez1basicafv4_est) / abs(vec_avg(anl4_dez1basicafv4_preest)), 20), industry) - 0.5;
  eps_ym = group_rank(ts_rank(ts_backfill(anl4_afv4_median_eps, 60) / close, 60), industry) - 0.5;
  sal_ym = group_rank(ts_rank(ts_backfill(sales_estimate_average_annual, 60) / cap, 60), industry) - 0.5;
  signed_power(quantile(add(rev, eps_ym, sal_ym, filter=true)), 2)
  ```

---

### Quick Copy-Paste Prompt Starter for Future Sessions

Whenever you start a new alpha-generation session, simply instruct:
> *"Read `WORLDQUANT_BRAIN_ALPHA_PLAYBOOK.md`, check Section 9 (Alpha Orthogonality Registry) so we do NOT duplicate any submitted cluster, and design + simulate brand-new orthogonal alphas targeting Cluster `CL-X` using only the 66 verified `base` operators, verified field IDs, `Unit Handling = Verify` (0 warnings), and `add(..., filter=true)`."*
