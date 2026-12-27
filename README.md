# WorldQuant BRAIN Alpha Research & Daily Automated Miner

Automated, anti-correlation-first **WorldQuant BRAIN** alpha research repository combining:
- Thorough synthesis of all 34 chapters of *Finding Alphas* (Igor Tulchinsky et al., 2015)
- Complete reference of all **66 unlocked `base`-tier operators** and **14 `USA Delay-1` datasets**
- Verified 6-round empirical research log (**54 live simulations**, reaching **2.21 Sharpe / 1.85 Fitness** with `0` unit warnings)
- A **daily GitHub Actions workflow** that generates, guards, simulates, checks (`SELF_CORRELATION < 0.70`), and submits up to **2 unique passing alphas per day** using the official WorldQuant BRAIN REST API and Google Gemini (`google-genai`).

> **Security & Copyright Note:** `.env` (your credentials) and `*.pdf` (copyrighted reference books) are strictly excluded via `.gitignore`. Never commit `.env`, passwords, or API keys—store them in GitHub Actions Repository Secrets.

---

## Architecture

Inspired by open-source BRAIN automation patterns (`QuantBrain` multi-LLM routing & knowledge grounding, `wq-alpha-agent` generate-guard-simulate-evaluate-refine loop, IQC uncorrelated staging engines, and auto-submission gate checkers):

```text
├── .github/workflows/daily_alpha_miner.yml   # Runs daily at 11:15 UTC + 19:15 UTC backup retry
├── WORLDQUANT_BRAIN_ALPHA_PLAYBOOK.md        # Master playbook, 66 ops, 14 datasets, registry
├── docs/
│   └── alpha_research_report.md              # Initial 6-round research report & verified alphas
├── src/alpha_miner/
│   ├── config.py                             # Safe env/.env loader (WQ_EMAIL/username, GEMINI_API_KEY)
│   ├── brain_client.py                       # Official BRAIN API client (Basic auth, Retry-After, /check, /submit)
│   ├── guards.py                             # Pre-sim static validator (66 base ops, no +0.0001, no hump=0.01, uniqueness)
│   ├── seed_bank.py                          # Curated zero-overlap orthogonal hypotheses (CL-4 to CL-13)
│   ├── llm_generator.py                      # Google Gemini (`google-genai`) generator + deterministic mutator
│   ├── evaluator.py                          # IS gates, unit warnings, yearly consistency, self-correlation check
│   ├── memory.py                             # Persistent trial diagnostics, registry sync & EST daily counter
│   └── runner.py                             # Daily orchestrator loop (stops cleanly at 2/2 submitted today)
├── state/
│   ├── orthogonality_registry.json           # Seeded with 13 existing active alphas so runs avoid overlap
│   └── alpha_history.json                    # Persistent diagnostics memory committed back by Actions
└── tests/                                    # Offline unit & end-to-end mocked tests
```

---

## 1. GitHub Setup (Required for Daily Auto-Submission)

Go to your GitHub repo (`Settings -> Secrets and variables -> Actions -> Repository secrets`) and add:

| Secret Name | Value |
|---|---|
| `WQ_EMAIL` | Your WorldQuant BRAIN login email |
| `WQ_PASSWORD` | Your WorldQuant BRAIN login password |
| `GEMINI_API_KEY` | Your Google Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey) *(optional — falls back to curated seed bank + mutations if unset)* |

Optional Repository Variables (`Settings -> Secrets and variables -> Actions -> Variables`):
- `GEMINI_MODEL` (default: `gemini-2.5-flash`)
- `DAILY_SUBMIT_TARGET` (default: `2`)
- `MAX_SIMULATIONS_PER_RUN` (default: `24`)
- `MIN_SHARPE` (default: `1.25`)
- `MIN_FITNESS` (default: `1.0`)
- `MAX_SELF_CORR` (default: `0.70`)

### Workflow Behavior
- Runs automatically every day at **`11:15 UTC`** (~6:15 AM EST, after BRAIN's 3 AM EST daily quota reset) with a **`19:15 UTC`** backup retry.
- First checks `GET /users/self/alphas?stage=OS` — if **2 alphas were already submitted today (EST)**, it exits immediately without wasting quota.
- Never bypasses CAPTCHA/persona/biometric prompts: if BRAIN requests interactive verification (`401` persona/inquiry), it exits cleanly with status `2` and posts the reason in the GitHub Actions run summary.
- Commits updated `state/alpha_history.json` and `state/orthogonality_registry.json` back to the repo with `[skip ci]`.
- Can also be triggered manually from **Actions -> Daily WorldQuant BRAIN Alpha Miner -> Run workflow** (including a `dry_run` toggle!).

---

## 2. Local Usage & Dry-Run

Your local `.env` is already ignored by Git (supports either `WQ_EMAIL`/`WQ_PASSWORD` or `username`/`password`).

```bash
pip install -r requirements.txt
pip install -e . --no-deps

# Run offline tests
pytest

# Dry-run locally (simulates & checks self-correlation, NEVER submits)
python -m alpha_miner.runner --dry-run --max-sims 6

# Auto-submit locally up to 2 unique passing alphas
python -m alpha_miner.runner --auto-submit --target 2 --max-sims 24
```

---

## 3. Core Research & Anti-Correlation Guardrails

Read [WORLDQUANT_BRAIN_ALPHA_PLAYBOOK.md](WORLDQUANT_BRAIN_ALPHA_PLAYBOOK.md) and [docs/alpha_research_report.md](docs/alpha_research_report.md) for the complete research base. Key enforced guardrails:
1. **Only 66 verified `base`-tier operators** — blocks hallucinated/legacy ops (`ts_min`, `ts_max`, `ts_ir`, `vec_max`, etc.).
2. **Zero unit warnings** — blocks scalar `+ 0.0001` epsilons and raw `ts_regression(returns, rel_ret_all, ...)`.
3. **Full cross-sectional breadth** — centers signals around `0` and combines via `add(..., filter=true)`.
4. **No `hump=0.01` freeze** on `TOP3000`/`TOP2000`.
5. **Strict uniqueness vs. your 13 existing active alphas** — automatically blocks saturated `options pcr_oi + iv_call`, `intraday close/open horro`, `anl4_dez1`, and high-Jaccard clones, and requires official BRAIN `/alphas/{id}/check` **`SELF_CORRELATION < 0.70`** before submitting.
