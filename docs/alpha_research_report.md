# WorldQuant BRAIN Alpha Research Report & Verified Portfolio

> [!IMPORTANT]
> **Safety & Submission Status:** Every expression in the Verified Portfolio below was empirically simulated on your live WorldQuant BRAIN account (`USA`, `Delay 1`, `Unit Handling = Verify`) with **0 warnings** and **7/7 automated IS checks PASS**. **No alphas were submitted** — all verified runs remain saved in your *Unsubmitted* simulations so you can run **Check Submission** (to verify self-correlation) and decide which ones to submit yourself.

---

## 1. What Makes an Alpha "Spectacular"?

Combining WorldQuant BRAIN's official documentation (`Parameters in the Simulation results`, `Clear these tests before submitting an Alpha`), online quant benchmarks, and Igor Tulchinsky's *Finding Alphas* (Ch. 1, 4, 9, 10, 12, 13, 16, 30, 34), "spectacular" has **both an exact BRAIN formulaic grade and a deeper institutional meaning**.

### 1.1 Official WorldQuant BRAIN Fitness & Submission Thresholds

BRAIN's core composite score is **Fitness**:

$$\text{Fitness} = \text{Sharpe} \times \sqrt{\frac{|\text{Returns}|}{\max(\text{Turnover},\ 0.125)}}$$

where $\text{Sharpe} = \sqrt{252} \times \frac{\text{mean}(\text{daily\_PnL})}{\text{std}(\text{daily\_PnL})}$, $\text{Returns} = \frac{\text{Annualized PnL}}{0.5 \times \text{BookSize}}$ (on a constant \$20M book / \$10M base capital), and $\text{Turnover} = \frac{\text{Daily Dollars Traded}}{\text{BookSize}}$.

| BRAIN Rating | Delay-1 Fitness | Delay-0 Fitness | Meaning |
|---|---:|---:|---|
| **Spectacular** | **> 2.50** | **> 3.25** | Elite institutional tier — high Sharpe, strong return per unit of turnover, rare without overfitting |
| **Excellent** | **> 2.00** | **> 2.60** | Top-decile production-grade signal |
| **Good** | **> 1.50** | **> 1.95** | Strong, reliable alpha (our verified flagships sit here at `1.66–1.85` Fitness with `1.83–2.21` Sharpe) |
| **Average (Min Pass)** | **> 1.00** | **> 1.30** | Minimum Fitness required to submit |
| **Needs Improvement** | $\le$ 1.00 | $\le$ 1.30 | Below submission threshold |

**Mandatory BRAIN Submission Gates (General Users, Delay 1):**
1. **Sharpe Ratio:** $> 1.25$ (institutional "spectacular" Sharpe target: $> 2.00$).
2. **Fitness:** $> 1.00$ (`Good > 1.50`, `Excellent > 2.00`, `Spectacular > 2.50`).
3. **Turnover:** $1\% < \text{Turnover} < 70\%$ (sweet spot for Fitness is **$10\%\text{–}18\%$**; lowering below $12.5\%$ stops reducing the denominator `max(Turnover, 0.125)` while high turnover $> 25\%$ harshly penalizes Fitness).
4. **Weight Concentration:** Max single-stock weight $< 10\%$ (use `Truncation = 0.08`) and sufficient instrument breadth.
5. **Sub-Universe Sharpe:** Must hold up on more liquid subsets (e.g., `TOP3000` tested on `TOP1000`):
   $$\text{SubUniverse Sharpe} \ge 0.75 \times \sqrt{\frac{\text{SubUniverse Size}}{\text{Alpha Universe Size}}} \times \text{Alpha Sharpe}$$
6. **Self-Correlation:** $< 0.70$ over 4 years against all of your submitted OS alphas (or Sharpe $\ge 1.10\times$ every correlated alpha).
7. **Power Pool Qualification (Bonus Simplicity Track):** $\le 8$ operators, $\le 3$ unique data fields (excluding grouping fields), correlation $< 0.50$.

### 1.2 Institutional Pillars of a Spectacular Alpha (*Finding Alphas* + Online Standards)

Beyond raw IS Fitness, Igor Tulchinsky et al. emphasize six hallmarks separating genuinely spectacular alphas from overfitted backtests:
- **Year-by-Year Consistency & Low Drawdown (Ch. 13, 30):** Positive Sharpe in every regime year (no single-year windfall carrying the backtest), Drawdown $< 10\%$, high Margin (`> 10–15 bps` profit per dollar traded).
- **Liquid Sub-Universe Robustness (Ch. 9, 16):** Works cleanly on `TOP1000` / `TOP500`, not just illiquid small-caps.
- **Orthogonality & Low Crowding (Ch. 11, 12, 14):** Low exposure to crowded static risk factors (Size, static Value, naive Momentum); taps underutilized datasets and economic relationships.
- **Change Over Static Level (Ch. 1, 22):** *"If the data never changes then there is no alpha. Thus, it is changes in the data that have the information."*
- **Second-Level Economic Intuition (Ch. 12):** *"Non-intuitive to a first-level thinker, but intuitive and logical to a second-level thinker."*
- **Zero Curve-Fitting (Ch. 10, 34):** Clean, round economic lookbacks (`5, 10, 20, 60, 120, 252`), ratio-like unit-clean expressions (Ch. 17), and sensible structural refinements rather than tuning arbitrary constants.

---

## 2. Synthesis of Igor Tulchinsky's *Finding Alphas* Mapped to Your BRAIN Account

Reading all 34 chapters of [Igor Tulchinsky - Finding Alphas (2015).pdf](file:///C:/Users/USER/Documents/worldbrain_alpha/Igor%20Tulchinsky%20-%20Finding%20Alphas_%20A%20Quantitative%20Approach%20to%20Building%20Trading%20Strategies%20(2015,%20Wiley)%20-%20libgen.li.pdf) alongside all 26 live BRAIN documentation articles, all **66 `base`-tier operators** (also archived in [WorldQuant BRAIN.pdf](file:///C:/Users/USER/Documents/worldbrain_alpha/WorldQuant%20BRAIN.pdf)), [⭐ Alpha Examples for Beginners _ WorldQuant BRAIN.pdf](file:///C:/Users/USER/Documents/worldbrain_alpha/%E2%AD%90%20Alpha%20Examples%20for%20Beginners%20_%20WorldQuant%20BRAIN.pdf), and all **14 unlocked `USA Delay-1` datasets** gives a direct blueprint:

| *Finding Alphas* Principle | Chapters | BRAIN Account Datasets | Valid `base` Operators Used |
|---|---|---|---|
| **Fundamental Quality & Rate-of-Change Valuation** (Sloan cash-flow accruals, Piotroski, YoY / own-history comparison) | Ch. 1, 7, 22 | `fundamental6`, `fundamental2`, `pv1` | `ts_backfill`, `ts_rank`, `group_rank`, `group_zscore`, `add(..., filter=true)` |
| **Analyst Underreaction & Estimate Revision Drift** (gradual forecast adjustment due to peer pressure & herding) | Ch. 21, 23 | `analyst4`, `pv1` | `vec_avg`, `ts_mean`, `ts_rank`, `group_rank` |
| **Economic Peer / Supply-Chain Lead-Lag & Co-Movement** (idiosyncratic residual vs product-overlapping peers) | Ch. 6, 8, 21 | `pv13` (`rel_ret_all`, `pv13_h_min2_3000_sector`), `pv1` | `ts_regression(..., rettype=0)`, `zscore`, `ts_decay_linear`, `group_neutralize`, `densify` |
| **Robust Non-Parametric Statistics & Microstructure** (Spearman rank correlation, Gaussian/quantile transforms, intraday VWAP exhaustion) | Ch. 8, 16, 18 | `pv1` (`vwap`, `close`, `volume`) | `ts_corr(rank(x), rank(y), d)`, `quantile`, `signed_power` |
| **News Novelty/Relevance & "No News is Good News"** (RavenPack sentiment + low attention/hype volatility) | Ch. 19 | `news18`, `socialmedia12`, `socialmedia8` | `ts_std_dev`, `ts_backfill`, `ts_decay_linear` |
| **Options Information & Systematic Risk** (IV skew/spread/term structure, put-call parity forwards, beta neutralization) | Ch. 11, 12, 20 | `option8`, `option9`, `model51`, `model16` | `bucket`, `densify`, `group_neutralize`, `ts_zscore` |
| **Orthogonal Boosting & Cutting Losses** (cut failed hypotheses fast; combine orthogonal working rules) | Ch. 3, 12, 15, 18, 34 | Cross-dataset combinations | `add(..., filter=true)`, `quantile`, `signed_power` |

---

## 3. Empirical Research Log (Rounds 1–6: From `0.14` to `2.21` Sharpe)

Following Igor Tulchinsky's Ch. 1–6 loop and Ch. 3's **Cutting Losses** discipline, we tested 54 structured hypotheses across 6 progressive rounds on `USA Delay 1` (5-year IS `2019–2023`) and uncovered **six concrete platform & modeling insights**:

```mermaid
flowchart LR
    R1["Round 1 (8 raw ideas)<br/>Peak: 0.61 Sharpe<br/>Cut static levels & +0.0001"] --> R2["Round 2 (10 refined)<br/>2 alphas 7/7 PASS<br/>fnd6 1.33 · anl4 1.51 · pv13 1.56"]
    R2 --> R3["Round 3 (10 upgrades)<br/>3 alphas 7/7 PASS<br/>Caught hump=0.01 freeze & NaN drops"]
    R3 --> R4["Round 4 (add filter=true)<br/>First GOOD alpha!<br/>1.90 Sharpe · 1.61 Fitness · 4.94% DD"]
    R4 --> R5["Round 5 (5d/10d + Gaussian/Quad)<br/>10/10 PASS · 9 GOOD!<br/>Peak: 2.21 Sharpe · 1.85 Fitness"]
    R5 --> R6["Round 6 (Cubic / 1-Sigma Tails)<br/>6/6 GOOD · 0 Warnings<br/>16.31% Ret · 18.63 bps Margin"]
```

### Key Empirical Discoveries That Drove the Breakthrough
1. **Static Fundamental Levels Crash in Style Rotations — Own-History `ts_rank` Wins All-Weather:** In Round 1, static cash-flow/FCF levels (`C3`, `omJQv1a6`) suffered a `-2.90` Sharpe crash in 2020 during the Growth rally. Switching to each stock's **252-day own-history rank** (`ts_rank(cashflow_op / enterprise_value, 252)`) turned it **positive in all 5 years (2019–2023)** with a `1.76` Sub-Universe Sharpe on `TOP1000`.
2. **Unit Hygiene (`Verify`):** Adding scalar `+ 0.0001` to typed fields (`close`, `cap`, `implied_volatility_mean_60`) triggers `UNITS` warnings, and regressing `returns` (`Unit[TSPrice:1]`) directly on `rel_ret_all` (`Unit[]`) triggers a warning. Omitting `+ 0.0001` (BRAIN handles divide-by-zero safely as `NaN`) and applying Kozlov's Ch. 16 `zscore(...)` inside `ts_regression` eliminated **100% of unit warnings**.
3. **Never Use Plain `+` Across Partial-Coverage Fundamentals:** Adding `ebitda` or combining `enterprise_value` fields with plain `+` dropped ~1,000 stocks (financials/banks without `enterprise_value`/`ebitda`), hurting breadth ($\text{IR} = \text{IC}\sqrt{\text{Breadth}}$, Ch. 8). Centering components (`- 0.5`) and combining via **`add(..., filter=true)`** restored full **~3,000-stock breadth** (`~1,520 L / 1,520 S`) and jumped `TOP1000` single-dataset Fitness from `1.22` to `1.74`!
4. **`hump=0.01` Freezes 3,000-Stock Portfolios:** On a 3,000-stock universe where each stock holds `~0.05%–0.1%` weight, `hump=0.01` (a 1% book-weight threshold) froze rebalancing and collapsed turnover to `0.41%–1.29%`. Using clean `Decay = 6–12` controlled turnover smoothly right into the `11%–18%` sweet spot.
5. **Gaussian vs. Cauchy vs. Quadratic/Cubic Conviction:** Heavy-tailed `quantile(..., driver=cauchy)` inflated turnover (`15% -> 23.5%`) and cut Sharpe (`1.90 -> 1.56`). Standard **Gaussian `quantile(...)`** delivered the highest Sharpe (`2.21`) and lowest drawdown (`4.94%–5.12%`), while smooth **`signed_power(quantile(...), 2)`** and **`signed_power(quantile(...), 3)`** lifted Annualized Returns (`12.6% -> 16.3%`) and Margin (`14 -> 18.6–21.1 bps`) without Cauchy's turnover explosion.
6. **Natural Reversion Horizons Matter:** Over-smoothing peer residual reversion to 10d + `Decay=12` erased standalone Sharpe (`1.56 -> 0.19`), whereas keeping `peer` at `5d` (`ts_decay_linear(..., 5)`) inside the 3-pillar composite lifted overall Sharpe from `1.90` to **`2.21`** with every single year $\ge 1.44$ Sharpe!

---

## 4. Verified Alpha Portfolio (All 7/7 IS Checks PASS · 0 Warnings · Ready to Inspect)

Every alpha below uses **only verified `base`-tier operators**, **verified account field IDs**, and **zero magic decimals**. All share these base settings:
- **Region:** `USA` | **Instrument Type:** `Equity` | **Language:** `Fast Expression` | **Delay:** `1` | **Truncation:** `0.08` | **Pasteurization:** `On` | **NaN Handling:** `Off` | **Unit Handling:** `Verify` | **Test Period:** `0` (5-year IS `2019–2023`).

### Portfolio Summary Table (Best Orthogonal Picks)

| # | Alpha Name | Live Alpha ID | Universe | Neut / Decay | Rating | Sharpe | Fitness | Turnover | Returns | Max DD | Margin | Sub-U Sharpe (Cutoff) | 5-Year Min Sharpe |
|---|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| **1** | **3-Pillar Orthogonal Synthesis (Gaussian Flagship)** | `XgvXndxx` | `TOP3000` | Subind / `8` | **Good** | **2.21** | **1.85** | 18.08% | 12.62% | **5.12%** | 13.96 bps | **1.62** ($\ge$ 0.96) | **1.44** |
| **2** | **3-Pillar Industry-Neutral High-Margin (Cubic)** | `QPNmGGXG` | `TOP3000` | Ind / `12` | **Good** | 1.91 | **1.84** | 17.51% | **16.31%** | 7.16% | **18.63 bps** | 1.36 ($\ge$ 0.83) | **1.62** |
| **3** | **Liquid `TOP1000` Cash-Flow & OI Yield Momentum (Single Dataset)** | `le5JlQOO` | `TOP1000` | Subind / `6` | **Good** | 1.83 | **1.74** | **11.43%** | 11.32% | 6.52% | **19.81 bps** | **1.69** ($\ge$ 0.97) | 0.95 |
| **4** | **Liquid `TOP1000` Cash-Flow & OI Yield (Ultra-Low-TO Gaussian)** | `1Yl6d1NW` | `TOP1000` | Subind / `6` | **Good** | **1.87** | 1.66 | **9.34%** | 9.87% | **5.11%** | **21.13 bps** | 1.56 ($\ge$ 0.99) | **1.13** |
| **5** | **Standalone Analyst Revision & Forward Yield Momentum** | `e7Ve0rv6` | `TOP3000` | Ind / `6` | Average | 1.61 | 1.34 | 18.25% | 12.63% | 6.23% | 13.84 bps | 1.02 ($\ge$ 0.70) | **1.08** |
| **6** | **4-Pillar Synthesis (+ Spearman VWAP-Volume)** | `LLmOdLYv` | `TOP3000` | Subind / `10` | **Good** | **2.14** | **1.84** | 17.25% | 12.73% | **5.16%** | 14.76 bps | 1.42 ($\ge$ 0.93) | **1.46** |
| **7** | **5-Pillar Full *Finding Alphas* Synthesis (+ Social & RavenPack News)** | `YPEX01Vq` | `TOP3000` | Subind / `10` | **Good** | **2.09** | 1.81 | 18.96% | 14.17% | 5.44% | 14.94 bps | 1.25 ($\ge$ 0.90) | **1.51** |

> [!TIP]
> **Orthogonal Submission Strategy (Passing Self-Correlation `< 0.70`):** Because Alphas #1, #2, #6, and #7 share core pillars, they will likely correlate $> 0.70$ with each other — submit **your single favorite** from that group (e.g., `#1 XgvXndxx` or `#2 QPNmGGXG`), and pair it with the **independent single-pillar alphas** (`#3 le5JlQOO` on `TOP1000` `fundamental6` and `#5 e7Ve0rv6` or `j2PNdEzO` on `TOP3000` `analyst4`) for low-correlation diversification!

---

### Alpha #1 — 3-Pillar Orthogonal Synthesis (Flagship Gaussian) · `XgvXndxx`
- **Economic Thesis (*Finding Alphas* Ch. 1, 7, 16, 21, 22, 23):** Combines three orthogonal return drivers with zero style-factor bias:
  1. **Fundamental Cash-Flow & Operating-Income Yield Momentum (`fundamental6`):** Long firms whose operating cash-flow and operating-income yields sit high relative to their own 1-year history (`252d`), compared within industry.
  2. **Analyst Revision & Forward Yield Drift (`analyst4`):** Captures sell-side underreaction via broker estimate revisions (`est / |preest|`) plus 60-day forward EPS and Sales yield momentum.
  3. **Idiosyncratic Economic-Peer Residual Reversion (`pv13` + `pv1`):** Extracts pure idiosyncratic short-term overreaction by regressing standardized stock returns on product-overlapping peer returns (`rel_ret_all`), smoothing over `5` days, and neutralizing inside dynamic Revere economic peer clusters (`pv13_h_min2_3000_sector`).
- **Settings:** `USA` · `TOP3000` · Delay `1` · Neutralization `Subindustry` · Decay `8` · Truncation `0.08`
- **Yearly Sharpes (`2019–2023`):** `1.85` · `2.93` · `2.59` · `2.26` · `1.44` (Overall: **Sharpe `2.21`**, **Fitness `1.85`**, Turnover `18.08%`, Drawdown `5.12%`, Sub-U `1.62`).

```text
fnd = add(group_rank(ts_rank(ts_backfill(cashflow_op, 120) / enterprise_value, 252), industry) - 0.5, group_rank(ts_rank(ts_backfill(operating_income, 120) / cap, 252), industry) - 0.5, filter=true);
anl = add(group_rank(ts_mean(vec_avg(anl4_dez1basicafv4_est) / abs(vec_avg(anl4_dez1basicafv4_preest)), 20), industry) - 0.5, group_rank(ts_rank(ts_backfill(anl4_afv4_median_eps, 60) / close, 60), industry) - 0.5, group_rank(ts_rank(ts_backfill(sales_estimate_average_annual, 60) / cap, 60), industry) - 0.5, filter=true);
peer = group_neutralize(-quantile(ts_decay_linear(ts_regression(zscore(returns), zscore(rel_ret_all), 20, lag=0, rettype=0), 5)), densify(pv13_h_min2_3000_sector));
quantile(add(quantile(fnd), quantile(anl), peer, filter=true))
```

---

### Alpha #2 — 3-Pillar Industry-Neutral High-Margin Cubic · `QPNmGGXG`
- **Economic Thesis (*Finding Alphas* Ch. 13 Hammad Khan):** Uses the exact same 3 orthogonal pillars as Alpha #1, but applies cubic odd-power tail conviction (`signed_power(..., 3)`) with `Industry` neutralization and `Decay=12`. This focuses booksize onto the strongest outer-quintile opportunities while staying industry-neutral — lifting Annualized Returns to **`16.31%`**, Margin to **`18.63 bps`**, and lifting **every single year (2019–2023) to $\ge 1.62$ Sharpe and $\ge 1.10$ Fitness**.
- **Settings:** `USA` · `TOP3000` · Delay `1` · Neutralization `Industry` · Decay `12` · Truncation `0.08`
- **Yearly Sharpes (`2019–2023`):** `1.62` · `2.09` · `2.41` · `1.91` · `1.69` (Overall: **Sharpe `1.91`**, **Fitness `1.84`**, Turnover `17.51%`, Drawdown `7.16%`, Sub-U `1.36`).

```text
fnd = add(group_rank(ts_rank(ts_backfill(cashflow_op, 120) / enterprise_value, 252), industry) - 0.5, group_rank(ts_rank(ts_backfill(operating_income, 120) / cap, 252), industry) - 0.5, filter=true);
anl = add(group_rank(ts_mean(vec_avg(anl4_dez1basicafv4_est) / abs(vec_avg(anl4_dez1basicafv4_preest)), 20), industry) - 0.5, group_rank(ts_rank(ts_backfill(anl4_afv4_median_eps, 60) / close, 60), industry) - 0.5, group_rank(ts_rank(ts_backfill(sales_estimate_average_annual, 60) / cap, 60), industry) - 0.5, filter=true);
peer = group_neutralize(-quantile(ts_decay_linear(ts_regression(zscore(returns), zscore(rel_ret_all), 20, lag=0, rettype=0), 5)), densify(pv13_h_min2_3000_sector));
signed_power(quantile(add(quantile(fnd), quantile(anl), peer, filter=true)), 3)
```

---

### Alpha #3 — Liquid `TOP1000` Single-Dataset Cash-Flow & Operating Yield Momentum · `le5JlQOO` (and Gaussian `1Yl6d1NW`)
- **Economic Thesis (*Finding Alphas* Ch. 1, 7, 9, 22):** Pure `fundamental6` signal targeting the **1,000 most liquid US equities** (`TOP1000`, higher BRAIN Challenge Quality Score and low real-world bid-ask spread per Ch. 9). Combines `enterprise_value`-scaled and `cap`-scaled operating cash-flow and operating-income yields via `add(..., filter=true)` so financials and non-financials retain full coverage (`~480 L / 480 S`), then applies quadratic Gaussian conviction (`signed_power(..., 2)`).
- **Settings:** `USA` · **`TOP1000`** · Delay `1` · Neutralization `Subindustry` · Decay `6` · Truncation `0.08`
- **Yearly Sharpes (`2019–2023`, `le5JlQOO`):** `2.40` · `2.90` · `1.27` · `1.76` · `0.95` (Overall: **Sharpe `1.83`**, **Fitness `1.74`**, Turnover **`11.43%`**, Margin **`19.81 bps`**, Sub-U **`1.69`**).
- *(For even lower turnover `9.34%`, `21.13 bps` Margin, `5.11%` Max DD, and `1.13` min yearly Sharpe, drop `signed_power(..., 2)` to get Gaussian variant `1Yl6d1NW`: Sharpe `1.87`, Fitness `1.66`.)*

```text
cf_ev = ts_rank(ts_backfill(cashflow_op, 120) / enterprise_value, 252) - 0.5;
oi_ev = ts_rank(ts_backfill(operating_income, 120) / enterprise_value, 252) - 0.5;
cf_cap = ts_rank(ts_backfill(cashflow_op, 120) / cap, 252) - 0.5;
oi_cap = ts_rank(ts_backfill(operating_income, 120) / cap, 252) - 0.5;
signed_power(quantile(group_zscore(add(cf_ev, oi_ev, cf_cap, oi_cap, filter=true), industry)), 2)
```

---

### Alpha #4 — Standalone Analyst Revision & Forward Yield Momentum · `e7Ve0rv6` (and Clean Power-Pool Variant `j2PNdEzO`)
- **Economic Thesis (*Finding Alphas* Ch. 21, 23):** Pure `analyst4` alpha capturing post-revision drift across both bottom-line EPS and top-line Revenue expectations relative to price/market cap, preserving full ~3,000-stock breadth via `add(..., filter=true)`. Completely independent of `fundamental6` and `pv13`!
- **Settings:** `USA` · `TOP3000` · Delay `1` · Neutralization `Industry` · Decay `6` · Truncation `0.08`
- **Yearly Sharpes (`2019–2023`, `e7Ve0rv6`):** `1.30` · `2.39` · `1.94` · `1.17` · `1.08` (Overall: **Sharpe `1.61`**, **Fitness `1.34`**, Turnover `18.25%`, Drawdown `6.23%`, Margin `13.84 bps`, Sub-U `1.02`).

```text
rev = group_rank(ts_mean(vec_avg(anl4_dez1basicafv4_est) / abs(vec_avg(anl4_dez1basicafv4_preest)), 20), industry) - 0.5;
eps_ym = group_rank(ts_rank(ts_backfill(anl4_afv4_median_eps, 60) / close, 60), industry) - 0.5;
sal_ym = group_rank(ts_rank(ts_backfill(sales_estimate_average_annual, 60) / cap, 60), industry) - 0.5;
signed_power(quantile(add(rev, eps_ym, sal_ym, filter=true)), 2)
```

---

### Alpha #5 — 4-Pillar Synthesis (+ Spearman VWAP-Volume Microstructure) · `LLmOdLYv`
- **Economic Thesis (*Finding Alphas* Ch. 8, 16, 18):** Augments Alpha #1 with Michael Kozlov's Ch. 16 **Spearman Rank Price-Volume Correlation** (`-ts_corr(rank(vwap), rank(volume), 10)`) and intraday VWAP exhaustion (`(vwap - close) / close`).
- **Settings:** `USA` · `TOP3000` · Delay `1` · Neutralization `Subindustry` · Decay `10` · Truncation `0.08`
- **Yearly Sharpes (`2019–2023`):** `1.83` · `2.81` · `2.65` · `1.98` · `1.46` (Overall: **Sharpe `2.14`**, **Fitness `1.84`**, Turnover `17.25%`, Drawdown `5.16%`, Margin `14.76 bps`, Sub-U `1.42`).

```text
fnd = add(group_rank(ts_rank(ts_backfill(cashflow_op, 120) / enterprise_value, 252), industry) - 0.5, group_rank(ts_rank(ts_backfill(operating_income, 120) / cap, 252), industry) - 0.5, filter=true);
anl = add(group_rank(ts_mean(vec_avg(anl4_dez1basicafv4_est) / abs(vec_avg(anl4_dez1basicafv4_preest)), 20), industry) - 0.5, group_rank(ts_rank(ts_backfill(anl4_afv4_median_eps, 60) / close, 60), industry) - 0.5, group_rank(ts_rank(ts_backfill(sales_estimate_average_annual, 60) / cap, 60), industry) - 0.5, filter=true);
peer = group_neutralize(-quantile(ts_decay_linear(ts_regression(zscore(returns), zscore(rel_ret_all), 20, lag=0, rettype=0), 5)), densify(pv13_h_min2_3000_sector));
pv = -quantile(ts_corr(rank(vwap), rank(volume), 10)) + quantile(ts_decay_linear((vwap - close) / close, 5));
quantile(add(quantile(fnd), quantile(anl), peer, 0.5 * quantile(pv), filter=true))
```

---

### Alpha #6 — 5-Pillar Full *Finding Alphas* Synthesis (+ Social & RavenPack News) · `YPEX01Vq`
- **Economic Thesis (*Finding Alphas* Ch. 19):** Integrates Wancheng Zhang's behavioral & NLP chapter (`-ts_std_dev(scl12_buzz, 20)` = "calm attention outperforms hype instability" + backfilled RavenPack `mean_composite_sentiment_score`) as a 5th orthogonal behavioral pillar.
- **Settings:** `USA` · `TOP3000` · Delay `1` · Neutralization `Subindustry` · Decay `10` · Truncation `0.08`
- **Yearly Sharpes (`2019–2023`):** `1.73` · `2.64` · `2.68` · `1.93` · `1.51` (Overall: **Sharpe `2.09`**, **Fitness `1.81`**, Turnover `18.96%`, Drawdown `5.44%`, Margin `14.94 bps`, Sub-U `1.25`).

```text
fnd = add(group_rank(ts_rank(ts_backfill(cashflow_op, 120) / enterprise_value, 252), industry) - 0.5, group_rank(ts_rank(ts_backfill(operating_income, 120) / cap, 252), industry) - 0.5, filter=true);
anl = add(group_rank(ts_mean(vec_avg(anl4_dez1basicafv4_est) / abs(vec_avg(anl4_dez1basicafv4_preest)), 20), industry) - 0.5, group_rank(ts_rank(ts_backfill(anl4_afv4_median_eps, 60) / close, 60), industry) - 0.5, group_rank(ts_rank(ts_backfill(sales_estimate_average_annual, 60) / cap, 60), industry) - 0.5, filter=true);
peer = group_neutralize(-quantile(ts_decay_linear(ts_regression(zscore(returns), zscore(rel_ret_all), 20, lag=0, rettype=0), 5)), densify(pv13_h_min2_3000_sector));
pv = -quantile(ts_corr(rank(vwap), rank(volume), 10)) + quantile(ts_decay_linear((vwap - close) / close, 5));
soc = -quantile(ts_std_dev(scl12_buzz, 20)) + 0.5 * quantile(ts_decay_linear(ts_backfill(mean_composite_sentiment_score, 20), 20));
signed_power(quantile(add(quantile(fnd), quantile(anl), peer, 0.5 * quantile(pv), 0.5 * quantile(soc), filter=true)), 2)
```

---

## 5. Next-Step Submission Checklist & Roadmap to `Excellent (> 2.0)` / `Spectacular (> 2.5)`

### Before Clicking Submit
1. **Open your saved alphas** (`XgvXndxx`, `QPNmGGXG`, `le5JlQOO`, `1Yl6d1NW`, `e7Ve0rv6`) from **My Alphas -> Unsubmitted** on BRAIN.
2. **Run a Test-Period Sanity Check:** Re-simulate with `Test Period = 1` or `2` years to visually verify Out-of-Sample stability on the orange curve (note: remember to click *Show test period* before submitting).
3. **Click `Check Submission` (never blindly submit duplicates):** Verify that `Self-Correlation < 0.70` passes across your chosen orthogonal subset (e.g., submit **`XgvXndxx`** or **`QPNmGGXG`** on `TOP3000`, **`le5JlQOO`** on `TOP1000`, and **`e7Ve0rv6`** on `TOP3000`).

### How to Push Past `Excellent (> 2.0)` and `Spectacular (> 2.5)` Without Overfitting
- **Avoid parameter-mining your current base formulas:** Tuning magic decimals to force IS Fitness from `1.85` to `2.50` violates Ch. 10 & Ch. 34 and destroys live OS Sharpe.
- **Unlock Genius-Tier Operators & Underutilized Datasets:** Climbing from `Base` -> `Expert`/`Master`/`Grandmaster` unlocks operators like `ts_ir`, `ts_skewness`, `ts_decay_exp_window`, `vector_neut`, `regression_neut`, and full `vec_*` statistics (`vec_max`, `vec_min`, `vec_ir`, `vec_count`), plus `EUR`/`ASI` regions and Consultant-tier datasets (`option6`, `shortinterest`, `insiders`, `institutions`).
- **Apply the Own-History `ts_rank` Blueprint to Underutilized Datasets (`fundamental2`, `model16`, `option8`/`option9`):** Our Round 1–2 tests proved `model16` (`Underutilized Alpha`, **0 daily quota**) and `fundamental2` (Accounting Footnotes) failed only as *static levels*; converting their ratios into `ts_rank(..., 252)` / `ts_delta(..., 252)` changes — and neutralizing market-beta buckets via `model51` (`bucket(rank(beta_last_60_days_spy), range="0, 1, 0.1")`) — is the cleanest path to fresh, low-correlation signals that add directly to your BRAIN score.
