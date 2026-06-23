# describe-data — Statistical methods reference

This document describes **how each descriptive statistic is calculated** in the `describe-data` pipeline. It is intended for the methods section of the thesis and for reviewers who need to trace a table back to its definition.

**Related guides:** [describe-data overview](describe-data.md) · [intake estimation](estimate-intake.md) · [data cleaning](clean-data.md)

**Implementation:** `cafeina_tesis/describe/stats.py`, `tables.py`, `derived.py`, `pipeline.py` · **Configuration:** `config/describe.yaml`

---

## Scope and limitations

- Most statistics are **descriptive** (no confidence intervals unless noted).
- **Pearson chi-square tests of independence** are run for demographic variables by ≤400 vs >400 mg/day intake group when enabled in config (`intake_group_tests`).
- The analytic sample is every row in `data/intake/responses_with_intake.csv` at run time (after `clean-data` and `estimate-intake` exclusions). `sample_size.csv` reports this **N**.
- Additional inferential methods (Pearson/Spearman correlation, regression) are **not** part of this pipeline yet.

---

## Shared definitions

### Valid responses

A response is **valid** for a variable when it is non-missing and not an empty/whitespace-only string after trimming. Statistics that depend on a variable use only valid responses for that variable. Tables report the contributing count as `valid_n`, `n`, or `consumer_n` depending on context.

### Missing data

Partial survey completion is expected. Different tables can have different effective sample sizes. Always check the `n` / `valid_n` column in the relevant CSV.

### Rounding

Means, medians, percentages, and other reported values are rounded to **two decimal places** before export, unless the value is an integer count.

---

## Upstream variables (from `estimate-intake`)

Several tables summarize columns created by `estimate-intake`, not recomputed by `describe-data`:

| Variable | Definition |
|----------|------------|
| `daily_caffeine_mg` | Sum of source-specific daily averages (energy drinks, coffee, tea, soda, other) in mg/day, from consumption counts × `config/caffeine_key.yaml` unit mg values. |
| `additional_caffeine_mg` | Additional delta (mg) reported for a high-caffeine day, summed across sources. |
| `high_day_caffeine_mg` | `daily_caffeine_mg + additional_caffeine_mg`. |
| `exceeds_200mg`, `exceeds_400mg` | Boolean: `daily_caffeine_mg` > 200 or > 400 mg. |
| `high_day_exceeds_200mg`, `high_day_exceeds_400mg` | Boolean: `high_day_caffeine_mg` > 200 or > 400 mg. |
| `any_caffeine_consumer` | `True` if the participant answered “yes” to at least one consumption gate (energy drinks, coffee, tea, soda, bars, pills, other). |
| `caffeine_sources_used` | Count of consumption gates answered “yes”. |

`describe-data` additionally derives `exceeds_500mg` and `high_day_exceeds_500mg` (threshold from `config/describe.yaml`, default 500 mg) and `high_day_uplift_ratio` = `additional_caffeine_mg / daily_caffeine_mg` where `daily_caffeine_mg > 0`.

---

## Method 1 — Continuous descriptive statistics

**Method name:** Sample mean, sample standard deviation, median, quartiles (Q1, Q3), interquartile range (IQR), minimum, maximum.

**Procedure:**

1. Coerce values to numeric; drop non-numeric/missing.
2. **Mean** = arithmetic mean.
3. **SD** = sample standard deviation (Bessel correction, *n* − 1 denominator; `pandas.Series.std(ddof=1)`).
4. **Median** = 50th percentile.
5. **Q1, Q3** = 25th and 75th percentiles (`quantile(0.25)`, `quantile(0.75)`).
6. **IQR** = Q3 − Q1.
7. **Min, max** = smallest and largest observed values.

**Tables using this method:**

| CSV file | Variable |
|----------|----------|
| `age_summary.csv` | Age (years) |
| `survey_duration.csv` | Survey duration (seconds) |
| `quiz_total.csv` | Qualtrics quiz total score (`SC_3Jkll3AwFeoEZJc`); also reports `max_score` (16) and `pct_correct_mean` = mean / max × 100 |
| `intake_daily_caffeine_mg.csv` | Daily average caffeine (mg/day) |
| `intake_additional_caffeine_mg.csv` | Additional delta on high-caffeine days (mg) |
| `intake_high_day_caffeine_mg.csv` | High-day total (mg) |
| `intake_energy_drink_mg.csv` | Energy-drink component (daily average) |
| `intake_coffee_mg.csv` | Coffee component |
| `intake_tea_mg.csv` | Tea/mate component |
| `intake_soda_mg.csv` | Soda component |
| `intake_other_mg.csv` | Bars, pills, other (daily average) |
| `intake_additional_energy_drink_mg.csv` | Additional energy-drink delta |
| `intake_additional_coffee_mg.csv` | Additional coffee delta |
| `intake_additional_tea_mg.csv` | Additional tea/mate delta |
| `intake_additional_soda_mg.csv` | Additional soda delta |
| `intake_additional_other_mg.csv` | Additional bars/pills/other delta |
| `sources_used.csv` | Number of caffeine source types used |

---

## Method 2 — Categorical frequency distribution (single-select)

**Method name:** Frequency table with **n** and **percent** (% of valid responses).

**Procedure:**

1. Restrict to valid responses for the variable.
2. Count responses per category (`value_counts`).
3. **n** = count in category.
4. **pct** = *n* / valid_n × 100.

**Tables using this method:**

| CSV file | Variable |
|----------|----------|
| `gender.csv` | Gender |
| `year_of_study.csv` | Year of study |
| `caffeine_budget.csv` | Personal budget for caffeine drinks |
| `self_informedness.csv` | Self-rated knowledge level |
| `quiz_confidence.csv` | Confidence in quiz answers |
| `self_perceived_intake.csv` | Self-rated caffeine intake (QID91) |
| `bedtime_within_6h.csv` | Caffeine within 6 h of bedtime |
| `health_conditions.csv` | Self-reported health conditions |
| `sleep_problems.csv` | Sleep problems (Sí/No) |
| `anxiety_stress.csv` | Anxiety/stress/panic (Sí/No) |
| `withdrawal.csv` | Withdrawal when skipping daily caffeine |
| `seen_labels.csv` | Ever seen warning labels on energy drinks |
| `attitude_QID13_5.csv` | Likert — importance of knowing intake |
| `attitude_QID13_6.csv` | Likert — students adequately informed |
| `attitude_QID13_7.csv` | Likert — excessive use has serious consequences |
| `consumption_typology.csv` | Derived consumption pattern (see Method 5) |
| `soda_variant_preference.csv` | Soda variant among soda users (conditional; see Method 10) |

---

## Method 3 — Multi-select endorsement rates

**Method name:** Option endorsement frequency among valid respondents (% endorsing each option).

**Procedure:**

1. Restrict to valid responses.
2. Parse comma-separated Qualtrics strings using **longest-match** against canonical option lists in `config/describe.yaml` (`multiselect_options`), so options containing commas (e.g. GI adverse effects) are split correctly.
3. For each option, **n** = number of respondents who endorsed it (a respondent can endorse multiple options).
4. **pct_of_valid** = option *n* / valid_n × 100.

Options **do not** sum to 100% because respondents may select multiple answers.

**Tables using this method:**

| CSV file | Variable |
|----------|----------|
| `transport.csv` | Transport modes |
| `financial_support.csv` | Financial support types |
| `situations_energy_drinks.csv` | When they drink energy drinks |
| `situations_coffee_tea.csv` | When they drink coffee/tea |
| `motives_energy_drinks.csv` | Why they drink energy drinks |
| `motives_coffee_tea.csv` | Why they drink coffee/tea |
| `adverse_effects.csv` | Adverse effects experienced |
| `energy_drink_brands.csv` | Brands (among energy-drink users only; see Method 10) |
| `labels_recalled.csv` | Labels recalled (among those who saw labels; see Method 10) |

---

## Method 4 — Top-*N* categorical frequency with “Other”

**Method name:** Frequency table retaining the *N* most common categories; remaining categories aggregated as **Other**.

**Procedure:**

1. Same as Method 2 for valid responses.
2. Rank categories by count descending.
3. Report top *N* categories individually (*N* = `career_top_n` in config, default 10).
4. Sum all remaining categories into **Other** (if any).

**Tables using this method:**

| CSV file | Notes |
|----------|-------|
| `career.csv` | Top 10 careers + Other |

---

## Method 5 — Binary gate prevalence

**Method name:** Proportion answering “yes” to a consumption or counterfactual gate.

**Procedure:**

1. Restrict to valid (non-empty) responses on the gate column.
2. **yes_n** = count where response is classified as yes (`_is_yes`, including exact match to `"Sí"`).
3. **yes_pct** = yes_n / valid_n × 100.

**Tables using this method:**

| CSV file | Notes |
|----------|-------|
| `gate_prevalence.csv` | One row per consumption source gate |
| `counterfactual_would_consume_more.csv` | “Would consume more if…” gates (exploratory) |

**Related — composite typology** (`consumption_typology.csv`): After classifying gate responses, each participant is assigned one of four patterns — *No caffeine sources*, *Energy drinks only*, *Coffee/tea only (no energy drinks)*, *Mixed sources* — then summarized with Method 2.

---

## Method 6 — Threshold exceedance proportions

**Method name:** Proportion exceeding a fixed caffeine threshold (mg/day).

**Procedure:**

1. Define exceedance as intake **strictly greater than** the threshold (200, 400, or 500 mg).
2. Compute for **daily average** (`daily_caffeine_mg`) and **high-day total** (`high_day_caffeine_mg`).
3. Report for two **scopes**:
   - **full_sample** — all analytic rows (*n* = total N).
   - **consumers_only** — rows where `any_caffeine_consumer` is true.
4. **exceeded_n** = count exceeding; **pct** = exceeded_n / scope_n × 100.

**Tables using this method:**

| CSV file | Thresholds |
|----------|------------|
| `exceedance.csv` | 200 mg and 400 mg (daily and high-day); 500 mg (daily and high-day, derived in describe pipeline) |

Stratified exceedance percentages in `by_*.csv` tables (Method 8) use the same boolean columns, averaged within each subgroup.

---

## Method 7 — Quiz item and domain scoring

### Total quiz score

**Method name:** Qualtrics automated scoring (imported).

The total score in `quiz_total.csv` comes directly from column `SC_3Jkll3AwFeoEZJc` (maximum **16 points**). It is **not** recomputed from the answer key in this pipeline.

### Per-item correctness

**Method name:** Proportion correct per quiz item (exact match to answer key).

**Procedure:**

1. For each item in `config/describe.yaml` → `quiz_answer_key`, restrict to valid responses.
2. **correct_n** = responses exactly equal to the keyed correct answer.
3. **correct_pct** = correct_n / valid_n × 100.
4. **no_se_pct** = proportion answering `"No sé"`.

**Tables:** `quiz_items.csv`

### Domain sub-scores

**Method name:** Domain correct-count score (sum of items correct within domain).

**Procedure:**

1. Domains and items are defined in `config/describe.yaml` → `quiz_domains`.
2. For each participant, **domain score** = number of items in that domain answered correctly (exact match to answer key).
3. `quiz_domains.csv` reports the **mean** and **sample SD** of domain scores across the full sample.
4. Stratified tables report **mean** domain scores within each subgroup (Method 8).

**Tables:** `quiz_domains.csv`; domain means also appear in `by_*.csv` stratified tables.

---

## Method 8 — Likert collapsed agreement

**Method name:** Collapsed agreement percentage.

**Procedure:**

1. Full Likert distribution is reported with Method 2 (`attitude_QID13_*.csv`).
2. **Agreement** = responses in `{ "De acuerdo", "Totalmente de acuerdo" }` (from `likert_agreement_values` in config).
3. **agreement_pct** = agreement_n / valid_n × 100.

**Tables using this method:**

| CSV file |
|----------|
| `attitude_QID13_5_agreement.csv` |
| `attitude_QID13_6_agreement.csv` |
| `attitude_QID13_7_agreement.csv` |

---

## Method 9 — Tertile stratification (equal-sized groups)

**Method name:** Tertiles via **equal-frequency grouping** (`pandas.qcut` on ranked values).

**Procedure:**

1. Coerce the stratifying variable to numeric.
2. Assign ranks with `rank(method="first")` to break ties.
3. Split into three groups of (approximately) equal size labeled **Low**, **Medium**, **High**.

**Used for:**

- `by_knowledge_tertile.csv` — tertiles of quiz score (`SC_3Jkll3AwFeoEZJc`)
- `by_intake_tertile.csv` — tertiles of `daily_caffeine_mg`
- Crosstabs that pair a categorical variable with intake or quiz tertiles (Methods 11–12)

---

## Method 10 — Stratified subgroup summaries

**Method name:** Subgroup **n**, means, medians, and proportions within categorical or tertile strata.

**Procedure:**

For each stratum (gender, year, budget, self-informedness, knowledge tertile, intake tertile, primary financial support):

1. **n** = participants in stratum.
2. **mean_daily_caffeine_mg**, **median_daily_caffeine_mg** — mean/median of `daily_caffeine_mg` in stratum.
3. Same for **high_day_caffeine_mg** and **additional_caffeine_mg**.
4. **pct_exceeds_200mg**, **pct_exceeds_400mg**, **pct_high_day_exceeds_400mg**, **pct_exceeds_500mg** — mean of boolean exceedance flags × 100 (equivalent to proportion exceeding).
5. **energy_drink_prevalence_pct** — proportion with energy-drink gate = yes × 100.
6. **mean_energy_drink_mg** — mean energy-drink mg in stratum (includes zeros for non-users).
7. **mean_quiz_score** — mean Qualtrics quiz score in stratum.
8. **mean_quiz_domain_*** — mean domain correct-count scores in stratum.

**Primary financial support:** For `by_financial_support_primary.csv`, multi-select `QID8` is reduced to the **first** parsed option (longest-match order) per respondent before stratifying.

**Tables using this method:**

| CSV file | Stratifier |
|----------|------------|
| `by_knowledge_tertile.csv` | Quiz score tertile |
| `by_intake_tertile.csv` | Daily caffeine tertile |
| `by_self_informedness.csv` | Self-rated informedness |
| `by_gender.csv` | Gender |
| `by_year_of_study.csv` | Year of study |
| `by_caffeine_budget.csv` | Caffeine budget |
| `by_financial_support_primary.csv` | First selected financial support option |

---

## Method 11 — Contingency tables (crosstabs)

**Method name:** Cross-tabulation with **row percentages**, **column percentages**, or **within-row** normalization.

**Procedure:**

1. Drop rows with missing values on either dimension.
2. **n** = cell count for each (row, column) pair.
3. Normalized percentages:
   - **pct_within_row** = cell_n / row total × 100.
   - **pct_within_col** = cell_n / column total × 100.
   - **pct_within_perceived** or **pct_within_knowledge** = cell_n / marginal total for the conditioning variable × 100 (single normalization only).

**Tables using this method:**

| CSV file | Dimensions | Normalization |
|----------|------------|---------------|
| `perceived_vs_actual_intake.csv` | Self-perceived intake × intake tertile | Row and column % |
| `self_informedness_vs_quiz_tertile.csv` | Self-informedness × quiz tertile | Row and column % |
| `perceived_vs_intake_tertile.csv` | Self-perceived intake × intake tertile | Row % only (`pct_within_perceived`) |
| `knowledge_400mg_vs_exceedance.csv` | QID29 correct vs exceedance | Within knowledge (`pct_within_knowledge`) |

**QID29 coding** in `knowledge_400mg_vs_exceedance.csv`: **correct** if response equals `"400 mg"` (answer key); compared against daily and high-day exceedance of 400 mg.

---

## Method 12 — Conditional / subgroup-restricted frequencies

**Method name:** Frequencies or endorsements computed **within a defined subgroup** (not the full sample).

**Procedure:** Apply a boolean mask, then use Method 2 or Method 3 on the subset. Denominator is the subgroup size unless noted.

**Tables using this method:**

| CSV file | Subgroup | Then |
|----------|----------|------|
| `energy_drink_brands.csv` | Energy-drink gate = yes | Method 3 (brands) |
| `labels_recalled.csv` | Seen labels = `"Sí"` | Method 3 (labels recalled) |
| `soda_variant_preference.csv` | Soda gate = yes | Method 2 (variant) |
| `adverse_by_energy_drink_use.csv` | ED users vs non-users | Any adverse effect reported (%) |
| `adverse_effects_by_energy_drink_use.csv` | ED users vs non-users | Per-effect endorsement (Method 3, by group) |
| `sleep_anxiety_by_intake_tertile.csv` | By intake tertile | Method 2 distribution of sleep/anxiety within tertile |
| `sleep_anxiety_by_ed_use.csv` | ED users vs non-users | Method 2 distribution within group |

For `sleep_anxiety_by_*` tables, **pct_within_tertile** / **pct_within_group** = cell_n / stratum_n × 100 (distribution of the health variable within the stratum).

---

## Method 13 — Energy-drink frequency and units

**Method name:** Gate prevalence, unit counts, and binned unit distributions.

**Procedure:**

1. **energy_drink_units_per_day** = sum of numeric columns `QID41_*` (per-brand daily unit counts), set to 0 if energy-drink gate ≠ yes.
2. Report:
   - Gate yes: *n* and % of full sample.
   - Daily user (gate yes and units > 0): *n* and % of gate-yes respondents.
   - Mean/median units among all gate-yes respondents and among daily users (units > 0).
   - Unit bins: 0, 1, 2+ units (% of gate-yes).
   - **mean_high_day_uplift_ratio** among consumers with `daily_caffeine_mg > 0`.

**Tables:** `energy_drink_frequency.csv`

---

## Method 14 — Beverage unit counts among consumers (Tier 2)

**Method name:** Mean, SD, median units and % with count > 0, among gate-positive consumers.

**Procedure:**

1. For each beverage line item in `config/caffeine_key.yaml`, restrict to rows where that source’s gate = yes.
2. Coerce count column to numeric (missing → 0).
3. Report mean, sample SD, median units, and **pct_gt_zero** = proportion with units > 0.

**Tables:** `beverage_counts_among_consumers.csv`

---

## Method 15 — Free-text caffeine amount parsing

**Method name:** Descriptive summary of manually entered mg in free-text fields.

**Procedure:**

1. **non_empty_n** = non-empty text responses.
2. Parse numeric mg from text via `parse_mg_from_text` (same parser as intake estimation).
3. **parseable_mg_n** = responses where a numeric mg value could be extracted.
4. If any parseable values exist, report mean and median parsed mg.

**Tables:** `manual_intake_text_summary.csv` (pill text `QID53_TEXT`, other caffeine text `QID54_1_TEXT`)

---

## Method 16 — Section completion index

**Method name:** Mean number of answered items per survey section.

**Procedure:**

For each participant, count non-empty answers in predefined column lists (demographics, knowledge, consumption gates, late-section context). Report the **arithmetic mean** of those counts across the analytic sample. The `min_answers` column documents the quality threshold used in `clean-data`, not a filter applied here.

**Tables:** `section_completion.csv`

---

## Method 17 — Simple analytic count

**Method name:** Row count.

**Tables:** `sample_size.csv` — **n** = number of rows in the intake-enriched analytic file.

---

## Method 18 — Intake-group crosstabs and chi-square test

**Method name:** Crosstabulation with column and row percentages; **Pearson chi-square test of independence** (`scipy.stats.chi2_contingency`).

**Grouping:** Daily average caffeine (`daily_caffeine_mg`) split at 400 mg/day:

- **≤400 mg/day** — intake ≤ 400 mg (same cutoff as `exceeds_400mg`, which is strictly > 400).
- **>400 mg/day** — intake > 400 mg.

**Crosstab procedure:**

1. Restrict to participants with valid demographic response and non-missing intake group.
2. For **career**, collapse to top 10 categories + **Other** before tabulating (same rule as `career.csv`).
3. For **transport** (`QID7` multiselect), code **Metro** if the respondent selected Metro (other modes ignored), else **No Metro**.
4. For **financial support** (`QID8` multiselect), code **Gratuidad** if selected, else **No Gratuidad** (other support types ignored).
5. For each category, report:
   - `under_400_n`, `over_400_n` — cell counts.
   - `under_400_pct`, `over_400_pct` — **column %** (share of each intake group in that category).
   - `under_400_pct_row`, `over_400_pct_row` — **row %** (share of each category in each intake group).
6. Append a **Total** row with column marginals.

**Chi-square procedure:**

1. Build a contingency table (demographic category × intake group).
2. Compute Pearson χ², degrees of freedom, and two-sided *p*-value via `chi2_contingency` (no Yates correction).
3. Report `expected_min` (smallest expected cell count) for assumption checking; categories with very low expected counts may warrant caution or collapse.

**Tables:**

| CSV file | Variable |
|----------|----------|
| `intake_400mg_vs_gender.csv` | Gender |
| `intake_400mg_vs_year_of_study.csv` | Year of study |
| `intake_400mg_vs_career.csv` | Career (top 10 + Other) |
| `intake_400mg_vs_caffeine_budget.csv` | Caffeine budget |
| `intake_400mg_vs_transport_metro.csv` | Metro vs No Metro (from transport multiselect) |
| `intake_400mg_vs_financial_support_gratuidad.csv` | Gratuidad vs No Gratuidad (from financial support multiselect) |
| `intake_400mg_demographics_chi2.csv` | Summary: χ², df, *p*, valid *n* per variable |

Demographics and threshold are configured under `intake_group_tests` in `config/describe.yaml`.

---

## Quick reference: CSV file → method

| Method | CSV files |
|--------|-----------|
| **1** Continuous descriptives | `age_summary`, `survey_duration`, `quiz_total`, all `intake_*_mg`, `sources_used` |
| **2** Single-select n (%) | `gender`, `year_of_study`, `caffeine_budget`, `self_informedness`, `quiz_confidence`, `self_perceived_intake`, `bedtime_within_6h`, `health_conditions`, `sleep_problems`, `anxiety_stress`, `withdrawal`, `seen_labels`, `attitude_QID13_*` (full), `consumption_typology`, `soda_variant_preference` |
| **3** Multi-select endorsement | `transport`, `financial_support`, `situations_*`, `motives_*`, `adverse_effects`, `energy_drink_brands`, `labels_recalled` |
| **4** Top-N + Other | `career` |
| **5** Gate prevalence | `gate_prevalence`, `counterfactual_would_consume_more` |
| **6** Exceedance proportions | `exceedance` |
| **7** Quiz scoring | `quiz_total`, `quiz_items`, `quiz_domains` |
| **8** Likert agreement | `attitude_QID13_*_agreement` |
| **9** Tertiles | Used inside Methods 10–12 |
| **10** Stratified summaries | `by_knowledge_tertile`, `by_intake_tertile`, `by_self_informedness`, `by_gender`, `by_year_of_study`, `by_caffeine_budget`, `by_financial_support_primary` |
| **11** Crosstabs | `perceived_vs_actual_intake`, `self_informedness_vs_quiz_tertile`, `perceived_vs_intake_tertile`, `knowledge_400mg_vs_exceedance` |
| **12** Conditional frequencies | `adverse_by_energy_drink_use`, `adverse_effects_by_energy_drink_use`, `sleep_anxiety_by_*` |
| **13** ED units/frequency | `energy_drink_frequency` |
| **14** Beverage units | `beverage_counts_among_consumers` |
| **15** Text parsing | `manual_intake_text_summary` |
| **16** Section completion | `section_completion` |
| **17** Sample size | `sample_size` |
| **18** Intake-group χ² | `intake_400mg_vs_*`, `intake_400mg_demographics_chi2` |

---

## Suggested methods-section wording

> Descriptive statistics were computed in Python (pandas) on the analytic sample (*N* from `sample_size.csv`). Categorical variables are reported as *n* (% of valid responses). Multi-select items are reported as endorsement percentages among valid respondents; options do not sum to 100%. Continuous variables are summarized with the sample mean, sample standard deviation (ddof = 1), median, quartiles (Q1, Q3), interquartile range, and range. Daily caffeine intake (mg/day) was estimated upstream from consumption frequencies and a standardized caffeine key (`estimate-intake`). Exceedance proportions used fixed thresholds (200, 400, and 500 mg/day). Knowledge quiz totals used Qualtrics automated scoring (maximum 16 points); per-item and domain statistics used a predefined answer key. Likert agreement was collapsed as “De acuerdo” plus “Totalmente de acuerdo”. Stratified tables used equal-sized tertiles (`qcut` on ranked scores). Associations between demographic variables and ≤400 vs >400 mg/day intake groups were tested with Pearson chi-square tests of independence (`scipy.stats.chi2_contingency`). Other inferential analyses (e.g. correlation) were not performed in this pipeline.

Adjust *N* and threshold values from the generated tables at analysis time.
