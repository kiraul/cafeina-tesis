# Cafeína Tesis - Analysis Workspace

Analysis workspace for the thesis **¿Consumo informado? Evaluación de los
conocimientos de cafeína y la prevalencia de su consumo en estudiantes
universitarios de la Región Metropolitana.**

## Research question

Is there an **inverse correlation** between Chilean undergraduates' knowledge
of caffeine / energy drinks and their daily consumption volume? The hypothesis
is that **lower knowledge** (labeling, risks, side effects, dosing) is
associated with **higher intake**.

Objectives: (1) describe consumption frequency/quantity/timing, (2) evaluate
knowledge, (3) compare consumption between high- vs. low-knowledge groups.
See [`docs/propuesta-resumen.md`](docs/propuesta-resumen.md).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The reusable code lives in `src/cafeina_tesis/`. Notebooks add `src/` to the
path automatically; if importing elsewhere, set `PYTHONPATH=src`.

## Cleaning-first workflow

Data cleaning is the **first major analysis component**. Nothing downstream runs
until an audited, cleaned dataset exists.

1. **`notebooks/01_data_inventory.ipynb`** - audit the raw export (no changes).
2. **`notebooks/02_cleaning.ipynb`** - run the 5-stage exclusion pipeline, review
   the funnel + quarantine + sensitivity, and write artifacts:
   - `data/processed/responses_clean.parquet` (analysis input)
   - `outputs/reports/exclusion_log.csv` (one row per excluded response + reason)
   - `outputs/reports/cleaning_summary.md` (funnel + counts)
   - `data/quarantine/*.csv` (excluded rows by stage)
   - `data/processed/exclusion_criteria_used.yaml` (frozen rules)
3. Review `exclusion_log.csv`, adjust thresholds in
   `config/exclusion_criteria.yaml` if needed, and re-run notebook 02.
4. Then proceed to **03 → 04 → 05 → 06**.

Quick headless run:

```bash
python -c "from cafeina_tesis import cleaning; r=cleaning.run_pipeline(); r.summary(); r.write_artifacts()"
```

Current export (`cafeina_tesis_2026-06-21.csv`): 434 raw responses →
**300** after cleaning. Details in [`docs/cleaning-protocol.md`](docs/cleaning-protocol.md).

## Pipeline overview

```
raw CSV ──> 01 inventory ──> 02 cleaning ──> responses_clean.parquet
                                              ├─> 03 descriptive  (Objective 1)
                                              ├─> 04 knowledge    (Objective 2)
                                              ├─> 05 hypothesis   (Objective 3)
                                              └─> 06 exploratory
```

## Project layout

```
config/     exclusion_criteria, analysis_params, column_map, caffeine_content (YAML)
data/       raw/ (gitignored)  external/  processed/  quarantine/ (gitignored)
docs/       propuesta-resumen, data-dictionary, cleaning-protocol
notebooks/  01..06 analysis pipeline
src/cafeina_tesis/  io, cleaning, validation, scoring, analysis, viz, config
outputs/    figures/  tables/  reports/
```

## Raw data & refreshing from a new export

- Place the Qualtrics CSV in `data/raw/` (gitignored; never committed).
- The loader picks the most recent `data/raw/*.csv` by name. Use dated names
  like `cafeina_tesis_YYYY-MM-DD.csv`.
- The loader handles the 3-row Qualtrics header and the duplicate-code
  "would you drink more?" block by renaming on **ImportId**
  (see `config/column_map.yaml`).

## Configuration

| File | Controls |
|---|---|
| `config/exclusion_criteria.yaml` | cleaning thresholds (Stages 1-5) |
| `config/analysis_params.yaml` | knowledge tiers, alpha, test choices, covariates |
| `config/column_map.yaml` | ImportId → semantic names + beverage groups |
| `config/caffeine_content.yaml` | mg per serving (INITIAL estimates - verify) |

## Mapping to the thesis

| Thesis section | Artifact |
|---|---|
| Methods - data cleaning | `docs/cleaning-protocol.md`, `02_cleaning.ipynb`, `exclusion_log.csv` |
| Results 1 - consumption | `03_descriptive_consumption.ipynb` |
| Results 2 - knowledge | `04_knowledge_scoring.ipynb` |
| Results 3 - hypothesis | `05_hypothesis_testing.ipynb` |
| Emergent patterns | `06_exploratory_patterns.ipynb` |

## Caveats / deferred work

- **Caffeine mg values** in `caffeine_content.yaml` are initial estimates
  (`needs_verification: true`); verify against Chilean-market labels before
  reporting final totals.
- Descriptive/knowledge/hypothesis notebooks (03-06) are working templates with
  starter analyses and `TODO` markers for full build-out.
- Qualitative coding of free-text fields is deferred.
