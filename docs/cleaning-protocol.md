# Cleaning protocol

Human-readable companion to [`config/exclusion_criteria.yaml`](../config/exclusion_criteria.yaml)
and the implementation in [`src/cafeina_tesis/cleaning.py`](../src/cafeina_tesis/cleaning.py).
Use this section as the basis for the thesis Methods subsection on data cleaning.

## Principles

- **Config-driven:** every threshold lives in `exclusion_criteria.yaml`; the
  pipeline writes a frozen snapshot to
  `data/processed/exclusion_criteria_used.yaml` at run time.
- **Auditable:** every excluded row is logged with its first-failing stage and
  rule (`outputs/reports/exclusion_log.csv`) and retained in `data/quarantine/`.
  Nothing is silently dropped.
- **Exclude vs. flag vs. recode vs. cap:** hard contradictions are excluded;
  borderline rows are flagged but kept; unambiguous fixes are recoded; extreme
  single values may be capped.

## Stages

### Stage 1 - Hard exclusion (eligibility & completion)
- `progress_below_min`: `Progress < 50` (early abandonment).
- `missing_core_field`: blank `edad` or `conocimiento_score`.
- `no_consumption_gate`: all consumption gates blank (`toma_be`, `toma_cafe`,
  `toma_te`, `toma_gaseosa`).
- `not_chilean`: `Q1 == "No"`.
- `not_undergrad`: `Q2 == "No"` or blank.

Qualtrics duplicate flags (`Q_DuplicateRespondent`, `Q_BallotBoxStuffing`) are
mapped to `dup_flag` and `ballot_stuffing_flag` but are **not** used as
exclusion criteria (shared-device false positives; flags remain in the export
for descriptive reporting).

### Stage 2 - Response quality
- `speeder`: duration < 180 s (configurable; sensitivity at 120/180/300).
- `missing_knowledge_score`: `SC0` is null (safety check; also enforced in Stage 1).

### Stage 3 - Sensible bounds (after numeric coercion of counts)
- `negative_counts`: any beverage count < 0.
- `per_item_capped`: single item > 10/day capped to 10 (default action = cap).
- `total_drinks_over_ceiling`: sum of all counts > 30/day.

### Stage 4 - Outlier pruning (uses preliminary `cafeina_mg_dia`)
- `caffeine_over_max_mg`: > 2000 mg/day.
- `energy_drinks_over_max`: BE count sum > 15/day.
- Flag (kept): `caffeine_iqr_outlier` above Q3 + 3*IQR.

## Observed funnel (export: cafeina_tesis_2026-06-21.csv)

| Stage | Rows remaining | Removed |
|---|---|---|
| raw | 434 | - |
| after Stage 1 (hard) | 374 | 60 |
| after Stage 2 (quality) | 374 | 0* |
| after Stage 3 (bounds) | 374 | 0 |
| after Stage 4 (outliers) | **373** | 1 |

\* Stage 2 removed 0 because speeders and missing-score rows were already
excluded by Stage 1 completion checks or other Stage 1 rules.

**Exclusions by rule:** missing_core_field (39), progress_below_min (21),
caffeine_over_max_mg (1).

**Recovered partial completions:** 3 rows with `Finished != True` but valid
core blocks (progress 56–94%) are now kept.

**Flags kept for review:** caffeine_iqr_outlier (6).

## Sensitivity analysis

`02_cleaning.ipynb` reports final N across duration cutoffs (120/180/300 s).
Report this grid in the Methods section to justify the chosen threshold.

## Reproducing

```bash
# from repo root, with the venv active
python -c "from cafeina_tesis import cleaning; r = cleaning.run_pipeline(); r.summary(); r.write_artifacts()"
# or run notebooks/02_cleaning.ipynb top to bottom
```
