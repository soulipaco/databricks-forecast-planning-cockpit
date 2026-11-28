<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="portfolio/readme_banner.png">
    <img src="portfolio/readme_banner.png" alt="Banner with the benchmark's headline: one SQL function beat my tuned forecasting pipeline. Three score cards give the median series error, lower being better: 17.1% for Databricks ai_forecast v2, 19.5% for tuned Prophet and 25.0% for the weekly baseline. v2 was the most accurate on 17 of 21 series, but it forecast 14% low. Chips below note 21 series, 12 monthly origins, a 28-day horizon, 756/756 forecasts and a protocol frozen before 2025." width="100%">
  </picture>
</p>

<h1 align="center">Can one Databricks SQL function replace a forecasting pipeline?</h1>

<h3 align="center">A pre-registered benchmark for teams who forecast on Databricks: one SQL function against a tuned Prophet pipeline, on a year of NYC 311 demand.</h3>
<p align="center"><em>It was the most accurate on 17 of 21 series and still forecast 14.3% too little demand, so under the rule written before the test it does not qualify yet.</em></p>

<p align="center"><a href="#quick-start"><b>Run the checks locally, no Databricks account needed</b></a> &nbsp;·&nbsp; <a href="evidence/README.md"><b>Trace every number to its evidence</b></a></p>

<p align="center">
  <a href="https://github.com/soulipaco/databricks-forecast-planning-cockpit/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/soulipaco/databricks-forecast-planning-cockpit/ci.yml?branch=main&style=flat-square&label=CI&labelColor=1e2a32" alt="CI status"></a>
  <a href="https://github.com/soulipaco/databricks-forecast-planning-cockpit/releases"><img src="https://img.shields.io/github/v/release/soulipaco/databricks-forecast-planning-cockpit?style=flat-square&labelColor=1e2a32&color=c2672f" alt="Latest release"></a>
  <a href="evidence/freeze_manifest.json"><img src="https://img.shields.io/badge/protocol-frozen_before_2025-c2672f?style=flat-square&labelColor=1e2a32" alt="Protocol frozen before 2025"></a>
  <a href="evidence/leaderboard.csv"><img src="https://img.shields.io/badge/scored_cells-756%2F756-c2672f?style=flat-square&labelColor=1e2a32" alt="756 of 756 scored cells"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.12_%7C_3.13-c2672f?style=flat-square&logo=python&logoColor=white&labelColor=1e2a32" alt="Python 3.12 or 3.13"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-c2672f?style=flat-square&labelColor=1e2a32" alt="MIT licence"></a>
</p>

> A frozen-protocol benchmark of Databricks **`ai_forecast` v2** against a **tuned Prophet** pipeline and a **weekly seasonal baseline** on NYC 311 daily service requests: 21 series, 12 monthly forecast origins in 2025, a 28-day horizon. Every prediction is stored in Delta and served through a code-managed AI/BI dashboard.

<table>
  <tr>
    <td width="33%" valign="top"><b>Executed</b><br><sub>All 756 of 756 score cells (21 series × 12 monthly 2025 origins × 3 models), with 0 failed attempts. v2 ran as 252 SQL queries in a Databricks trial workspace, none served from the cache. The run was persisted to Delta with exact readback, and the headline recomputed three ways.</sub></td>
    <td width="34%" valign="top"><b>Not executed, and it says so</b><br><sub>v2 could not run on Databricks Free Edition. No monetary cost was measured, and runtime is not like-for-like (v2 in a SQL warehouse, Prophet locally). The claims ledger is self-reviewed with no independent human reviewer, and dashboard inspection is still open.</sub></td>
    <td width="33%" valign="top"><b>Not claimed</b><br><sub>Not a drop-in replacement: v2 forecast 14.3% below actual demand and fails the pre-registered bias gate. No universal winner or equivalence from 21 series of one dataset, and no staffing, capacity or savings claim.</sub></td>
  </tr>
</table>

**One SQL function, with no training code and no tuning, was more accurate than a tuned Prophet pipeline.** It had the lowest error on 17 of 21 series and in every complaint family. The one thing to watch is bias: it forecast about 14% less demand than actually arrived. Under the stricter rule written down before any 2025 data was downloaded, which requires low bias as well as accuracy, it does not yet qualify as a drop-in replacement. A bias check or calibration may close that gap; that is not tested here.

```sql
-- the entire model step on the v2 side
SELECT * FROM ai_forecast(TABLE(history), horizon => '2025-12-28',
  time_col => 'ds', value_col => 'y', version => '2')
```

## If you forecast on Databricks

1. **Start with the one-function route.** Here it beat a pipeline with 420 tuning trials (median series error 17.1% vs 19.5%), with no training code to maintain.
2. **Check the bias before you plan capacity with it.** It ran low at all 12 origins, and its heating and residential-noise forecasts were about 25% below actual demand.
3. **Budget for setup, not for modelling.** v2 needed two previews, a warehouse restart and a fully provisioned workspace, and it does not run on Free Edition ([details](#running-ai_forecast-v2-what-it-actually-needed)).

## What the forecasts look like

![28-day forecasts against actual demand](portfolio/hero_forecasts.png)

*The two heating series selected by the protocol's featured-series rule, forecast from 30 Nov 2025. v2 (blue) tracks the typical level; in Brooklyn most demand spikes land above it.*

## Result

![Error and bias by model](portfolio/scoreboard.png)

| Model | Median series WAPE (primary) | Pooled WAPE | Signed bias | 80% interval coverage | Most accurate on |
|---|---|---|---|---|---|
| Weekly seasonal naïve | 25.0% | 32.4% | −4.8% | n/a | 0 / 21 series |
| Tuned Prophet (20 trials/series) | 19.5% | 34.2% | +0.5% | 77.7% | 4 / 21 |
| Databricks `ai_forecast` v2 | **17.1%** | **25.3%** | −14.3% | 77.9% | **17 / 21** |

**By complaint family** (pooled over 12 origins; lowest error in bold):

| Family | v2 error | Prophet error | Baseline error | v2 bias | Prophet bias |
|---|---|---|---|---|---|
| Illegal parking | **10.9%** | 12.3% | 13.9% | −2.4% | −0.5% |
| Unsanitary condition | **16.4%** | 16.5% | 23.5% | −3.1% | −2.5% |
| Street noise | **29.8%** | 40.8% | 41.8% | −10.0% | +3.7% |
| Heat / hot water | **37.9%** | 41.9% | 45.4% | −25.4% | 0.0% |
| Residential noise | **35.3%** | 58.4% | 45.4% | −25.9% | +1.7% |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/verdict-dark.svg">
  <img src="docs/img/verdict-light.svg" alt="The pre-registered practically-competitive rule, applied gate by gate to ai_forecast v2 against tuned Prophet: error passes (12.4% better, where at most 5% worse was allowed), completed cells pass (252 of 252, where at least 95% was required), and bias fails (13.8 points worse, where at most 2 were allowed: -14.3% against +0.5%), so v2 does not qualify as a drop-in replacement yet." width="100%">
</picture>

- **Verdict under the pre-registered rule:** "practically competitive" means error no more than 5% worse than Prophet **and** absolute bias no more than 2 points worse. v2 is 12% better on error but 13.8 points worse on bias, so it does **not** qualify yet.
- **The shortfall is not one bad month.** v2 was below actual demand at every one of the 12 origins; the largest gap was at the December 2024 origin (−39.4%):

![Signed bias by forecast origin](portfolio/bias_by_origin.png)

- **One series behaves like a different process.** Bronx residential-noise complaints jump to as much as eight times their usual monthly volume (52,688 in January 2025 against a median month of 6,247). That series produces Prophet's worst errors (above 100% WAPE) and dominates the volume-weighted figures. This is why the protocol ranks models by the *median* series.
- **Runtime is not like-for-like.** v2 took a median of 5.3 s per series-origin in a serverless SQL warehouse; Prophet refits took 0.26 s locally, excluding the separate tuning. No monetary cost was measured.

<details>
<summary>Error for every series (21 × 3 models)</summary>

![2025 WAPE by series and model](portfolio/final_benchmark_2025.png)

</details>

Every number above is recomputed three ways (the Python summary, SQL over the persisted Delta tables, and plain arithmetic on [`evidence/series_scores.csv`](evidence/series_scores.csv)) and listed in the [claims ledger](evidence/claims.csv).

## How the test was kept fair

1. **Series selection (2021–2023):** 21 borough × problem-family series chosen by fixed density rules ([data spec](docs/design/02_DATA_SPEC.md)).
2. **Prophet tuning (2024):** 20 Optuna trials per series, seed 42, scored on three 2024 inner origins.
3. **Development check (2024):** all three models were run at two origins to set a per-series champion policy.
4. **Freeze:** the protocol, config, series, tuning and development results were hash-locked ([`freeze_manifest.json`](evidence/freeze_manifest.json), tag `protocol-v1.0-frozen`). Three deviations were registered beforehand ([protocol](docs/design/03_BENCHMARK_PROTOCOL.md#registered-deviations-before-freeze)).
5. **2025 evaluation:** 2025 data was downloaded only after the freeze. Every stage re-checks the freeze hashes and refuses to run if a locked input changed.

Every model received exactly the last 1,095 days before each origin. The baseline repeats the last observed week. v2 queries carried unique tags, and query history confirmed that none of the 252 queries was served from the result cache.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/how-it-works-dark.svg">
  <img src="docs/img/how-it-works-light.svg" alt="How the benchmark runs, in five steps. Data: NYC 311 service requests from NYC Open Data become reconciled, hashed monthly snapshots and a daily Silver table of 21 series by 1,826 days. Freeze: the protocol, config, series, tuning and 2024 development run are hash-locked before any 2025 data is downloaded, and every later stage re-checks the hashes. Models: ai_forecast v2 as one SQL call in a serverless SQL warehouse, tuned Prophet with 20 Optuna trials per series, and a weekly naive model, each given the last 1,095 days before each origin. Scoring: a fixed grid of 21 series by 12 origins by 28 days by 3 models, with failed attempts kept, completes 756 of 756 cells. Outputs: Delta tables behind an AI/BI dashboard that reads stored rows only, and the evidence files." width="100%">
</picture>

<details>
<summary>The same flow as a Mermaid chart</summary>

```mermaid
flowchart LR
  A["NYC Open Data<br/>311 API"] --> B["Monthly aggregate<br/>snapshots<br/>(reconciled, hashed)"]
  B --> C["Daily Silver<br/>21 series × 1,826 days"]
  C --> D[("Unity Catalog<br/>Delta: daily_requests")]
  D --> E["ai_forecast v2<br/>serverless SQL warehouse"]
  C --> F["Weekly naïve +<br/>tuned Prophet<br/>(Python)"]
  E --> G["Fixed-grid scoring<br/>failures kept"]
  F --> G
  G --> H[("Delta: runs, attempts,<br/>forecasts, score cells")]
  H --> I["AI/BI dashboard<br/>(reads stored rows only)"]
  G --> J["evidence/<br/>leaderboard, claims,<br/>release manifest"]
```

</details>

| Stage | Code |
|---|---|
| Extraction and snapshots | `src/nyc311_forecast/ingest`, `src/nyc311_forecast/data` |
| Models | `src/nyc311_forecast/models`, `src/nyc311_forecast/platform/native_sql.py` |
| Scoring, freeze gate, final stages | `src/nyc311_forecast/evaluation`, `freeze.py`, `final_benchmark.py` |
| Delta and dashboard | `sql/`, `scripts/persist_final.py`, `dashboards/` |

Deployment is code-managed: a Databricks Asset Bundle ([`databricks.yml`](databricks.yml)) defines unscheduled, single-run serverless jobs. One of them reproduces the Silver payload byte-for-byte in the workspace.

## Running `ai_forecast` v2: what it actually needed

- **Free Edition:** the function fails while installing `onnxruntime`, because the SQL warehouse's isolated environment cannot reach PyPI, and the preview that enables that network access is not offered there ([decision record](docs/adr/native_v2_runtime_blocker.md)).
- **Trial or paid workspace:** it works once three things are in place:
  - the Predictive AI Functions preview is enabled;
  - *Enable networking for isolated workloads in Serverless SQL Warehouses* is enabled, followed by a warehouse restart;
  - a brand-new workspace has finished provisioning its system schemas (about an hour).
- **Horizon boundary:** v2 includes the `horizon` date, although the documentation calls it exclusive. The adapter requests exactly 28 days and fails on any other row count ([details](docs/adr/native_v2_horizon.md)).

## Repository layout

| Path | Contents |
|---|---|
| `src/nyc311_forecast/` | Ingestion, Silver, models, evaluation, freeze gate, final benchmark stages, Databricks adapters |
| `scripts/` | Workspace loads, Delta persistence with exact readback, dashboard deployment, release export, verification |
| `sql/` | Contract tables, serving views, headline leaderboard query |
| `dashboards/` | AI/BI dashboard definitions ([index](dashboards/README.md)) |
| `databricks.yml`, `resources/`, `jobs/` | Asset Bundle and job entry points |
| `data/` | Hashed source snapshots, series manifest, Silver payloads (aggregates only) |
| `evidence/` | Runs, scores, checks and release tables ([index](evidence/README.md)) |
| `docs/design/` | Protocol, data spec, contracts, operations and release gates |
| `docs/adr/` | Decision records |
| `tests/` | 85 tests: leakage, splits, metrics, contracts, retry policy, freeze gate, persistence |

## Quick start

Local validation needs no Databricks account. It installs the locked environment, runs the 85 tests, and checks that every frozen input still matches its hash:

```bash
git clone https://github.com/soulipaco/databricks-forecast-planning-cockpit.git
cd databricks-forecast-planning-cockpit
uv sync --all-extras
uv run pytest -q
uv run python -m nyc311_forecast.final_benchmark verify-freeze
```

Recompute every published score from the stored predictions:

```bash
uv run python scripts/verify_development_predictions.py --input evidence/final_three_model_20260929.json --silver data/silver/evaluation-silver-20260929/daily_requests.jsonl --output check.json
```

### Re-run the final benchmark

This needs a Databricks workspace where v2 works (see above), plus a local, untracked config such as `conf/trial.local.yaml` with `workspace_host`, `workspace_profile`, `warehouse_id`, `catalog` and `schema`:

```bash
uv run --extra prophet python -m nyc311_forecast.final_benchmark local --output <local.json>
uv run --extra platform --extra prophet python -m nyc311_forecast.final_benchmark native --config conf/trial.local.yaml --output <native.json>
uv run python -m nyc311_forecast.final_benchmark combine --local <local.json> --native <native.json> --output <combined.json> --summary <summary.json>
```

Each stage refuses to run if a frozen input has changed. In a three-repeat test, v2 produced identical outputs. Prophet's point forecasts were identical, but its interval bounds vary slightly because they are sampled.

## Limitations

- This is a retrospective backtest on a current snapshot of one public dataset, not a reconstruction of what was published at each origin.
- The v2 foundation model's training data is undisclosed and may include public NYC data.
- v2 ran in a Databricks trial workspace, while naïve and Prophet ran locally.
- The results cover 21 series and 12 origins, so they support no universal winner or equivalence claim.
- 311 service requests are not call-centre staffing; no capacity or savings claims are made.

## The stack

| | Its part here |
|---|---|
| ![Databricks](https://img.shields.io/badge/Databricks-ai__forecast_v2-FF3621?style=flat-square&logo=databricks&logoColor=white) | The model under test: `ai_forecast` v2 as one SQL call in a serverless SQL warehouse. Unity Catalog Delta tables hold runs, attempts, forecasts and scores; a code-managed AI/BI dashboard reads them; an Asset Bundle defines the unscheduled jobs. |
| ![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white) | Ingestion, Silver, the freeze gate, scoring and every final benchmark stage (`nyc311_forecast`). |
| ![Prophet](https://img.shields.io/badge/Prophet-tuned_pipeline-1e2a32?style=flat-square) ![Optuna](https://img.shields.io/badge/Optuna-20_trials%2Fseries-1e2a32?style=flat-square) | The tuned pipeline v2 is measured against, tuned on 2024 only (optional extra `prophet`, with pandas). |
| ![Databricks SDK](https://img.shields.io/badge/databricks--sdk-workspace_calls-1e2a32?style=flat-square) | Workspace loads, Delta persistence with readback and dashboard deployment from `scripts/` (optional extra `platform`). |
| ![matplotlib](https://img.shields.io/badge/matplotlib-figures-11557C?style=flat-square) | The PNG result figures under `portfolio/`, drawn from stored results only. |
| ![uv](https://img.shields.io/badge/uv-locked_env-DE5FE9?style=flat-square&logo=uv&logoColor=white) ![pytest](https://img.shields.io/badge/pytest-85_tests-0A9EDC?style=flat-square&logo=pytest&logoColor=white) ![Ruff](https://img.shields.io/badge/Ruff-lint-D7FF64?style=flat-square&logo=ruff&logoColor=black) | The locked environment (`uv.lock`), the test suite and the linter. |
| ![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI-2088FF?style=flat-square&logo=githubactions&logoColor=white) | On every push: a locked install, Ruff, the 85 tests and a package build, with no cloud secrets. |

The two code-drawn figures in this README (how it works, and the verdict) are drawn by [`docs/brand/build.py`](docs/brand/build.py) from the evidence files, so they cannot drift from them. The PNG figures are drawn by the scripts listed in [`portfolio/README.md`](portfolio/README.md).

## Credits

Data: [NYC Open Data, 311 Service Requests](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2010-to-Present/erm2-nwe9). This is an independent project with no NYC affiliation. The Prophet adapter reuses parts of [prophet-forecasting-mlops](https://github.com/soulipaco/prophet-forecasting-mlops) at commit `b2538be` ([adapter decision](docs/adr/prophet_adapter.md)). Git history was rewritten once to remove a private workspace host; the old-to-new commit map is in [`docs/history_rewrite.md`](docs/history_rewrite.md).

Code is released under the [MIT License](LICENSE); data attribution is in [NOTICE](NOTICE). Changes are listed in [CHANGELOG.md](CHANGELOG.md).
