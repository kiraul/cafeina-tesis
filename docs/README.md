# Documentation for researchers

This folder explains each analysis tool in plain language — what it does, why it matters for the thesis, and how to use it without reading the code.

The tools are part of the study *¿Consumo informado? Evaluación de los conocimientos de cafeína y la prevalencia de su consumo en estudiantes universitarios de la Región Metropolitana*.

## Available tools

| Tool | What it does | Guide |
|------|--------------|-------|
| **clean-data** | Prepares the Qualtrics export for analysis: applies inclusion rules, removes identifying data, and writes clean files. | [clean-data guide →](clean-data.md) |
| **estimate-intake** | Estimates caffeine intake (mg): daily average from normal-day counts, plus additional delta and high-day total from the high-caffeine-day block. | [estimate-intake guide →](estimate-intake.md) |
| **describe-data** | Produces descriptive statistics tables for demographics, consumption, knowledge, and health outcomes. | [describe-data guide →](describe-data.md) · [statistics methods →](describe-statistics.md) |
| **format-tables** | Renders describe-data CSV tables as publication-ready PNG figures for Word. | [format-tables guide →](format-tables.md) |

## Typical workflow

1. Export survey responses from Qualtrics as a CSV file.
2. Place the CSV in the project folder (or note its path).
3. Run **clean-data** → `data/clean/responses.csv`
4. Run **estimate-intake** → `data/intake/responses_with_intake.csv`
5. Run **describe-data** → `data/describe/tables/` and `describe_report.md`
6. Run **format-tables** → `data/formatted_tables/*.png` (embed in Word)
7. Use `codebook.csv` to interpret column names when writing the methods section.

```
Qualtrics export (CSV)
        │
        ▼
   clean-data  ──►  responses.csv
        │
        ▼
 estimate-intake ──► responses_with_intake.csv  (+ daily_caffeine_mg, additional_caffeine_mg, high_day_caffeine_mg, etc.)
        │
        ▼
  describe-data  ──►  tables/*.csv, describe_report.md, summary.json
        │
        ▼
  format-tables  ──►  formatted_tables/*.png (for Word)
        │
        ▼
   (planned: hypothesis tests, charts)
```

**Shortcut:** If you run `describe-data` without an intake file, it runs `estimate-intake` for you automatically (which still requires a prior `clean-data` run).

## Planned tools

These will be documented here when they are added:

- Correlation / regression analyses
- Charts and plots (bar charts, etc.)

## Who should read what?

- **Researchers writing the methods section** — start with the guide for each tool you used; the “Why we do this” and “Output files” sections are written for that purpose.
- **Someone running the tools for the first time** — follow the step-by-step instructions in each guide; technical setup (Python, virtual environment) is in the [project README](../README.md).
- **Developers** — see the `cafeina_tesis/` package and `config/` files; these guides focus on research decisions, not code internals.

## Getting help

If results look wrong:

1. **Cleaning** — open `excluded.csv` and `cleaning_report.json`; compare filters with `config/clean.yaml`.
2. **Intake** — check mg values in `config/caffeine_key.yaml` and consumption counts in `responses.csv`.
3. **Descriptives** — check `valid_n` in each table; partial survey completion is normal.

For installation and error messages, see [Troubleshooting](../README.md#troubleshooting) in the main README.
