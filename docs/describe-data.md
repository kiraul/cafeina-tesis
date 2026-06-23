# describe-data — Descriptive statistics

**Command:** `describe-data`  
**Configuration file:** `config/describe.yaml`

## What this tool does

`describe-data` reads the intake-enriched dataset and produces **descriptive statistics** aligned with the thesis objectives:

1. **Sample characteristics** — demographics and survey completion.
2. **Consumption** — prevalence by source, daily average mg, additional delta and high-day total mg, timing, motives, energy-drink brands.
3. **Knowledge** — quiz scores, per-item correctness, domain sub-scores, attitudes, label awareness.
4. **Health context** — sleep, anxiety, adverse effects, withdrawal.
5. **Stratified summaries** — intake and prevalence broken down by gender, year, budget, self-rated knowledge, and knowledge score tertiles.

Output is a folder of **CSV tables** (ready to paste into Word or import into R/SPSS), plus a short **Markdown report** and a **JSON summary**.

For how each statistic is calculated (formulas, denominators, stratification rules), see the [statistical methods reference](describe-statistics.md).

## Why we do this

The thesis proposal calls for characterizing caffeine consumption and knowledge in the study sample before testing associations (e.g. knowledge vs intake). Running descriptives through a documented pipeline keeps every table **traceable** to the same cleaned data, caffeine key, and variable definitions — important for the methods and results sections.

## Before you start

You need:

1. `**data/intake/responses_with_intake.csv`** — from `estimate-intake`.
2. Python 3.9+ with project dependencies (see [Setup](../README.md#setup)).
3. To run from the **project root**.

If the intake file is missing, `describe-data` will **run `estimate-intake` automatically** (which requires `data/clean/responses.csv`).

## How to run it

### Step 1 — Activate the environment

```bash
source .venv/bin/activate
```

### Step 2 — Run the tool

```bash
describe-data
```

Example output:

```
Input:  data/intake/responses_with_intake.csv
Output: data/describe
N:      475
Tables: 72 files in data/describe/tables
Report: data/describe/describe_report.md
```

### Step 3 — Review outputs

Start with `**data/describe/describe_report.md**` for headline numbers, then open individual CSVs in `**data/describe/tables/**` as needed.

## Output files


| File                     | Use this for                                                           |
| ------------------------ | ---------------------------------------------------------------------- |
| `**describe_report.md**` | Quick human-readable summary (N, mean age, mean mg, quiz score, etc.). |
| `**summary.json**`       | Full machine-readable results — all tables embedded as JSON.           |
| `**tables/*.csv**`       | Individual tables for the thesis (one file per topic).                 |


## Table guide (by thesis objective)

### Sample and demographics (Table 1 material)


| CSV file                 | Contents                                            |
| ------------------------ | --------------------------------------------------- |
| `sample_size.csv`        | Analytic N                                          |
| `age_summary.csv`        | Mean, SD, median, min–max age                       |
| `gender.csv`             | n (%) by gender                                     |
| `year_of_study.csv`      | n (%) by year                                       |
| `career.csv`             | Top 10 careers + Other                              |
| `transport.csv`          | % endorsing each transport mode (multi-select)      |
| `financial_support.csv`  | % endorsing each support type (multi-select)        |
| `caffeine_budget.csv`    | Personal budget for energy drinks / caffeine drinks |
| `section_completion.csv` | Mean answered items per survey section              |
| `survey_duration.csv`    | Median/IQR survey duration (seconds)                |


### Objective 1 — Consumption


| CSV file                                | Contents                                                                                                     |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| `gate_prevalence.csv`                   | n (%) who consume each source (energy drinks, coffee, tea, soda, bars, pills, other)                         |
| `consumption_typology.csv`              | Mixed vs energy-only vs coffee/tea-only vs none                                                              |
| `intake_daily_caffeine_mg.csv`          | Mean, SD, median, IQR, min–max daily average mg                                                              |
| `intake_additional_caffeine_mg.csv`     | Same stats for additional delta on high-caffeine days                                                        |
| `intake_high_day_caffeine_mg.csv`       | Same stats for high-day total (daily average + delta)                                                        |
| `intake_energy_drink_mg.csv`            | Same stats for energy drinks only (daily average)                                                            |
| `intake_coffee_mg.csv`                  | Coffee mg/day (daily average)                                                                                |
| `intake_tea_mg.csv`                     | Tea/mate mg/day (daily average)                                                                              |
| `intake_soda_mg.csv`                    | Soda mg/day (daily average)                                                                                  |
| `intake_other_mg.csv`                   | Bars, pills, other mg/day (daily average)                                                                    |
| `intake_additional_energy_drink_mg.csv` | Additional energy-drink delta mg                                                                             |
| `intake_additional_coffee_mg.csv`       | Additional coffee delta mg                                                                                   |
| `intake_additional_tea_mg.csv`          | Additional tea/mate delta mg                                                                                 |
| `intake_additional_soda_mg.csv`         | Additional soda delta mg                                                                                     |
| `intake_additional_other_mg.csv`        | Additional bars/pills/other delta mg                                                                         |
| `exceedance.csv`                        | % exceeding 200 mg, 400 mg, and 500 mg for daily average and high-day total (full sample and consumers only) |
| `sources_used.csv`                      | Mean/median number of caffeine source types used                                                             |
| `energy_drink_brands.csv`               | Brand mix among energy-drink users                                                                           |
| `energy_drink_frequency.csv`            | ED gate prevalence, daily-user rate, mean/median units, unit bins (0 / 1 / 2+)                               |
| `self_perceived_intake.csv`             | Self-rated caffeine intake level (QID91)                                                                     |
| `bedtime_within_6h.csv`                 | Caffeine within 6 hours of bedtime                                                                           |
| `situations_energy_drinks.csv`          | When they drink energy drinks (multi-select)                                                                 |
| `situations_coffee_tea.csv`             | When they drink coffee/tea                                                                                   |
| `motives_energy_drinks.csv`             | Why they drink energy drinks                                                                                 |
| `motives_coffee_tea.csv`                | Why they drink coffee/tea                                                                                    |
| `perceived_vs_intake_tertile.csv`       | Cross-tab of self-perceived intake vs daily average mg tertiles (row-normalized %)                           |
| `perceived_vs_actual_intake.csv`        | Same cross-tab with row- and column-normalized %                                                             |
| `knowledge_400mg_vs_exceedance.csv`     | QID29 correct (400 mg limit) vs daily/high-day exceedance                                                    |
| `self_informedness_vs_quiz_tertile.csv` | Self-rated informedness vs quiz score tertile                                                                |
| `beverage_counts_among_consumers.csv`   | Mean units/day per beverage line item (Tier 2)                                                               |
| `soda_variant_preference.csv`           | Normal vs zero vs light among soda users (Tier 2)                                                            |
| `counterfactual_would_consume_more.csv` | “Would drink more if…” gates (exploratory)                                                                   |


### Objective 2 — Knowledge and attitudes


| CSV file                         | Contents                                                |
| -------------------------------- | ------------------------------------------------------- |
| `quiz_total.csv`                 | Mean, SD, median quiz score (max 16, Qualtrics scoring) |
| `quiz_items.csv`                 | Per-question n (%) correct and “No sé” rate             |
| `quiz_domains.csv`               | Sub-scores by domain (content, potency, safety, myths)  |
| `self_informedness.csv`          | Self-rated knowledge level                              |
| `quiz_confidence.csv`            | Confidence in quiz answers                              |
| `attitude_QID13_5.csv`           | Likert distribution — importance of knowing intake      |
| `attitude_QID13_5_agreement.csv` | Collapsed % agreement                                   |
| `attitude_QID13_6.csv`           | Students adequately informed                            |
| `attitude_QID13_6_agreement.csv` | Collapsed % agreement                                   |
| `attitude_QID13_7.csv`           | Excessive use has serious consequences                  |
| `attitude_QID13_7_agreement.csv` | Collapsed % agreement                                   |
| `seen_labels.csv`                | Ever seen warning labels on energy drinks               |
| `labels_recalled.csv`            | Which labels recalled (among those who saw them)        |


### Health and adverse effects


| CSV file                                  | Contents                                                   |
| ----------------------------------------- | ---------------------------------------------------------- |
| `health_conditions.csv`                   | Self-reported conditions                                   |
| `sleep_problems.csv`                      | Sleep problems (Sí/No)                                     |
| `anxiety_stress.csv`                      | Anxiety/stress/panic (Sí/No)                               |
| `adverse_effects.csv`                     | % endorsing each adverse effect (multi-select)             |
| `adverse_by_energy_drink_use.csv`         | Any adverse effect reported: ED users vs non-users         |
| `adverse_effects_by_energy_drink_use.csv` | Per-effect endorsement: ED users vs non-users              |
| `sleep_anxiety_by_intake_tertile.csv`     | Sleep problems and anxiety/stress by intake tertile        |
| `sleep_anxiety_by_ed_use.csv`             | Sleep problems and anxiety/stress by ED use                |
| `withdrawal.csv`                          | Withdrawal when skipping daily caffeine                    |
| `manual_intake_text_summary.csv`          | Free-text pill/other mg entries: non-empty n, parseable mg |


### Objective 3 prep — Stratified descriptives

These tables preview the knowledge–consumption relationship before formal hypothesis tests:


| CSV file                           | Stratified by                                             |
| ---------------------------------- | --------------------------------------------------------- |
| `by_knowledge_tertile.csv`         | Quiz score tertiles (Low / Medium / High)                 |
| `by_intake_tertile.csv`            | Daily mg tertiles → knowledge metrics (reverse direction) |
| `by_self_informedness.csv`         | Self-rated informedness                                   |
| `by_gender.csv`                    | Gender                                                    |
| `by_year_of_study.csv`             | Year of study                                             |
| `by_caffeine_budget.csv`           | Personal budget for caffeine drinks                       |
| `by_financial_support_primary.csv` | Primary financial support type (first selected option)    |


Each stratified table reports n, mean/median daily and high-day mg, exceedance percentages (200/400/500 mg), energy-drink prevalence, mean energy-drink mg, mean quiz score, and mean quiz domain sub-scores for that group.

### Intake-group comparisons (≤400 vs >400 mg/day)

Participants are split by **daily average caffeine intake** at the 400 mg/day threshold (≤400 mg/day vs >400 mg/day). For each demographic variable, the pipeline produces a crosstab with *n* and column percentages, plus a **Pearson chi-square test of independence**.


| CSV file | Contents |
|----------|----------|
| `intake_400mg_vs_gender.csv` | Gender × intake group |
| `intake_400mg_vs_year_of_study.csv` | Year of study × intake group |
| `intake_400mg_vs_career.csv` | Career (top 10 + Other) × intake group |
| `intake_400mg_vs_caffeine_budget.csv` | Caffeine budget × intake group |
| `intake_400mg_vs_transport_metro.csv` | Metro vs No Metro (transport) × intake group |
| `intake_400mg_vs_financial_support_gratuidad.csv` | Gratuidad vs No Gratuidad × intake group |
| `intake_400mg_demographics_chi2.csv` | Chi-square statistic, df, and *p*-value per demographic variable |

Crosstab columns: `under_400_n` / `under_400_pct` (% within ≤400 mg group), `over_400_n` / `over_400_pct` (% within >400 mg group), and `under_400_pct_row` / `over_400_pct_row` (% of each category in each intake group). See [statistical methods](describe-statistics.md#method-18--intake-group-crosstabs-and-chi-square-test).

Configured in `config/describe.yaml` → `intake_group_tests`.

## Knowledge quiz scoring

The tool uses two sources:

1. **Qualtrics score** (`SC_3Jkll3AwFeoEZJc`) — primary total score, maximum **16 points**.
2. **Answer key** in `config/describe.yaml` — for per-item and domain statistics (18 items; Qualtrics scores 16 of them).

Domains defined in config:


| Domain              | Items                             |
| ------------------- | --------------------------------- |
| Caffeine content    | QID15, QID17, QID18, QID22, QID23 |
| Comparative potency | QID24, QID84, QID26               |
| Safety and risk     | QID27–QID35 (subset)              |
| Ingredients / myths | QID30, QID87                      |


## Missing data

Partial survey completion is expected (some participants answer knowledge but skip consumption, or vice versa). Each table includes a **valid_n** count showing how many responses contributed to that statistic — not always equal to total N.

Multi-select questions (transport, situations, motives, brands, adverse effects) report **% of valid respondents** endorsing each option; options do not sum to 100%. Options containing commas (e.g. stomach/GI adverse effects) are parsed using canonical option lists in `config/describe.yaml` (`multiselect_options`).

## Survey limitations

Some topics in the thesis proposal are only partially covered by the survey instrument and cannot be recovered from existing data:

- **Taurine / sugar composition** — only indirect items (e.g. QID27, QID30); no dedicated taurine knowledge question.
- **Empty-stomach consumption habit** — not fielded.
- **Race/ethnicity** — not fielded (nationality used as inclusion filter only).

Acknowledge these gaps in the methods or limitations section. Additional inferential tests (e.g. correlation) and charts are planned as separate pipeline steps. Chi-square tests for demographics by 400 mg intake groups are included when `intake_group_tests.enabled` is true.

## Configuration

Main settings in `config/describe.yaml`:

```yaml
input:
  responses_path: data/intake/responses_with_intake.csv

output:
  dir: data/describe

thresholds:
  exceeds_400mg: 400
  exceeds_200mg: 200
  exceeds_500mg: 500
  career_top_n: 10
```

Column mappings, quiz answer key, domains, stratifiers, and `multiselect_options` are also in this file. Change them if Qualtrics column names or study definitions change — then re-run `describe-data`.

## Writing the methods section

> Descriptive statistics were computed on the analytic sample with documented scripts. Categorical variables are reported as n (%). Continuous intake variables (mg/day) are reported as mean (SD) and median (IQR). Knowledge quiz scores used Qualtrics automated scoring (maximum 16 points). Likert items are reported as full distributions and as collapsed agreement (De acuerdo + Totalmente de acuerdo). Multi-select items are reported as endorsement percentages among valid respondents. Daily caffeine intake exceeded 400 mg/day in *X*% of participants. Stratified descriptives by knowledge tertile, gender, and self-rated informedness were prepared to inform subsequent correlation analyses.

Replace *X* with values from `exceedance.csv` or `describe_report.md`.

## Common issues


| Problem                | What to check                                                                     |
| ---------------------- | --------------------------------------------------------------------------------- |
| Intake file missing    | Run `estimate-intake` first, or let `describe-data` run it automatically.         |
| Empty or sparse tables | Many participants may have skipped that section; check `valid_n` in the CSV.      |
| Quiz totals look wrong | Compare `quiz_total.csv` with Qualtrics; answer key is in `config/describe.yaml`. |
| Command not found      | Activate venv and `pip install -r requirements.txt`.                              |


## What this tool does *not* do

- It does not clean survey data (`clean-data`) or estimate mg (`estimate-intake`) unless intake file is missing.
- It does not run Pearson correlation or other multivariable models (planned next).
- It does not produce charts (planned).

## Full workflow

See the [documentation index](README.md) for the complete pipeline from Qualtrics export to results tables.