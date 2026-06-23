# Descriptive Statistics Report

**Generated:** 2026-06-23T03:55:53.014644+00:00
**Analytic N:** 422

## Sample

- Age (years): mean 20.62, SD 2.07, median 20.0 (n=421)

## Caffeine intake

- Daily average (mg): mean 254.3, median 192.0
- Additional delta on high-caffeine days (mg): mean 163.46, median 65.0
- High-day total (daily average + delta, mg): mean 417.77, median 308.0
- Daily average exceeds 400 mg/day: 19.43%
- Daily average exceeds 200 mg/day: 46.92%
- High-day total exceeds 400 mg/day: 39.34%
- High-day total exceeds 200 mg/day: 60.43%
- Any caffeine source: 96.92%

## Demographics by 400 mg intake

- Daily average groups: ≤400 mg/day (n=340) vs >400 mg/day (n=82)
- Pearson chi-square tests of independence:

| Variable | valid n | χ² | df | p |
|----------|---------|-----|----|----|
| gender | 421 | 0.5227 | 2 | 0.770 |
| year_of_study | 422 | 3.6357 | 6 | 0.726 |
| career | 421 | 13.4581 | 10 | 0.199 |
| caffeine_budget | 422 | 30.8147 | 4 | < 0.001 |
| transport_metro | 421 | 0.1961 | 1 | 0.658 |
| financial_support_gratuidad | 420 | 9.2747 | 1 | 0.002 |

- Significant at α = 0.05: caffeine_budget, financial_support_gratuidad. See `tables/intake_400mg_vs_<variable>.csv` for crosstabs.

## Knowledge

- Quiz score: mean 8.33 / 16 (52.09% correct)

## Tables

All tables are saved under `data/describe/tables/` as CSV files.

### Sample and demographics

- `tables/sample_size.csv`
- `tables/age_summary.csv`
- `tables/gender.csv`
- `tables/year_of_study.csv`
- `tables/career.csv`
- `tables/transport.csv`
- `tables/financial_support.csv`
- `tables/caffeine_budget.csv`
- `tables/section_completion.csv`
- `tables/survey_duration.csv`

### Intake group comparisons (≤400 vs >400 mg/day)

- `tables/intake_400mg_demographics_chi2.csv`
- `tables/intake_400mg_vs_caffeine_budget.csv`
- `tables/intake_400mg_vs_career.csv`
- `tables/intake_400mg_vs_financial_support_gratuidad.csv`
- `tables/intake_400mg_vs_gender.csv`
- `tables/intake_400mg_vs_transport_metro.csv`
- `tables/intake_400mg_vs_year_of_study.csv`

### Consumption

- `tables/gate_prevalence.csv`
- `tables/consumption_typology.csv`
- `tables/intake_additional_caffeine_mg.csv`
- `tables/intake_additional_coffee_mg.csv`
- `tables/intake_additional_energy_drink_mg.csv`
- `tables/intake_additional_other_mg.csv`
- `tables/intake_additional_soda_mg.csv`
- `tables/intake_additional_tea_mg.csv`
- `tables/intake_coffee_mg.csv`
- `tables/intake_daily_caffeine_mg.csv`
- `tables/intake_energy_drink_mg.csv`
- `tables/intake_high_day_caffeine_mg.csv`
- `tables/intake_other_mg.csv`
- `tables/intake_soda_mg.csv`
- `tables/intake_tea_mg.csv`
- `tables/exceedance.csv`
- `tables/sources_used.csv`
- `tables/energy_drink_brands.csv`
- `tables/energy_drink_frequency.csv`
- `tables/self_perceived_intake.csv`
- `tables/bedtime_within_6h.csv`
- `tables/situations_coffee_tea.csv`
- `tables/situations_energy_drinks.csv`
- `tables/motives_coffee_tea.csv`
- `tables/motives_energy_drinks.csv`
- `tables/perceived_vs_actual_intake.csv`
- `tables/perceived_vs_intake_tertile.csv`

### Knowledge

- `tables/quiz_confidence.csv`
- `tables/quiz_domains.csv`
- `tables/quiz_items.csv`
- `tables/quiz_total.csv`
- `tables/self_informedness.csv`
- `tables/self_informedness_vs_quiz_tertile.csv`
- `tables/attitude_QID13_5.csv`
- `tables/attitude_QID13_5_agreement.csv`
- `tables/attitude_QID13_6.csv`
- `tables/attitude_QID13_6_agreement.csv`
- `tables/attitude_QID13_7.csv`
- `tables/attitude_QID13_7_agreement.csv`
- `tables/seen_labels.csv`
- `tables/labels_recalled.csv`
- `tables/knowledge_400mg_vs_exceedance.csv`

### Health

- `tables/health_conditions.csv`
- `tables/sleep_anxiety_by_ed_use.csv`
- `tables/sleep_anxiety_by_intake_tertile.csv`
- `tables/sleep_problems.csv`
- `tables/anxiety_stress.csv`
- `tables/adverse_by_energy_drink_use.csv`
- `tables/adverse_effects.csv`
- `tables/adverse_effects_by_energy_drink_use.csv`
- `tables/withdrawal.csv`

### Stratified summaries

- `tables/by_caffeine_budget.csv`
- `tables/by_financial_support_primary.csv`
- `tables/by_gender.csv`
- `tables/by_intake_tertile.csv`
- `tables/by_knowledge_tertile.csv`
- `tables/by_self_informedness.csv`
- `tables/by_year_of_study.csv`

### Exploratory (Tier 2)

- `tables/beverage_counts_among_consumers.csv`
- `tables/soda_variant_preference.csv`
- `tables/counterfactual_would_consume_more.csv`
- `tables/manual_intake_text_summary.csv`
