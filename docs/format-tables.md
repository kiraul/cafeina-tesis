# format-tables — Publication-ready table figures

**Command:** `format-tables`  
**Configuration file:** `config/format_tables.yaml`

## What this tool does

`format-tables` reads the CSV tables produced by `describe-data` and renders **publication-ready PNG figures** with monochromatic scientific styling. Each figure includes:

- A Spanish caption (e.g. *Tabla 1. Distribución por sexo*)
- Column headers translated to readable labels
- Grayscale header band, zebra striping, and bold total rows
- A footnote with analytic *N* and the statistical method

The output is designed to be **embedded directly in Word** for the thesis results section.

This tool does **not** recompute statistics — it only formats existing CSV outputs from `describe-data`.

## Why we do this

Raw CSV files are correct for analysis but awkward for a thesis manuscript. Consistent table styling (fonts, alignment, grayscale palette) improves readability in print and keeps all tables visually uniform without manual reformatting in Word.

## Before you start

You need:

1. **`data/describe/tables/*.csv`** — from `describe-data`.
2. Python 3.9+ with project dependencies (see [Setup](../README.md#setup)).
3. To run from the **project root**.

If the tables folder is missing, run `describe-data` first.

## How to run it

### Step 1 — Activate the environment

```bash
source .venv/bin/activate
```

### Step 2 — Run the interactive tool

```bash
format-tables
```

Use the arrow keys to navigate the menu. Changes are saved to `config/format_tables.yaml` automatically.

### Menu options

| Option | What it does |
|--------|--------------|
| **Run table export** | Renders selected tables to PNG |
| **Change describe folder** | Point at the folder containing `tables/` and `summary.json` |
| **Change output folder** | Where PNG files are written (default: `data/formatted_tables/`) |
| **Select tables** | Export all tables, by report section, or pick individual tables |
| **Style settings** | DPI (default 300), font size, sequential table numbering |

### Step 3 — Review outputs

Open `data/formatted_tables/` (or your configured output folder). Each CSV becomes a matching PNG file, plus a `manifest.json` listing what was exported.

Example output:

```
Exported: 79 PNG file(s)
Files saved to: data/formatted_tables
```

## Output files

| File | Use this for |
|------|--------------|
| `*.png` | Embed in Word (Insert → Pictures) |
| `manifest.json` | Traceability: source CSV, caption, schema type |

## Embedding in Word

1. In Word, place the cursor where the table should appear.
2. **Insert → Pictures → Picture from File** and select the PNG.
3. Resize if needed; 300 DPI figures should print clearly at column width.
4. The caption is already part of the image. If your faculty requires separate Word captions, disable numbering in the menu (*Style settings → Number tables: no*) and add captions manually.

## Style principles

The formatter follows academic **booktabs** conventions (similar to APA/social-science journals):

- **Monochromatic** — black text on white background; print-safe
- **No vertical lines** — horizontal rules only (top, below header, bottom)
- **No cell shading** — clean whitespace instead of gridlines
- **Spanning group headers** — intake crosstabs show a grouped header over ≤400 / >400 mg columns
- **Inferential stats on first row** — χ², gl, and P appear on the first category row of intake crosstabs; NS for non-significant results
- **Legend footer** — significance notation and abbreviations below the table
- **300 DPI default** — suitable for print thesis submission

Colors and fonts can be adjusted in `config/format_tables.yaml` under `style:`.

## Table selection

By default, all tables in `data/describe/tables/` are exported. To limit output:

- **By section** — groups match the describe report (demographics, consumption, knowledge, health, etc.)
- **Individual tables** — pick specific CSVs (e.g. only `gender.csv` and `intake_daily_caffeine_mg.csv`)

## Configuration reference

```yaml
input:
  describe_dir: data/describe      # folder with tables/ and summary.json
  tables_dir: tables
  summary_file: summary.json

output:
  dir: data/formatted_tables
  dpi: 300

style:
  font_size: 9
  number_tables: true              # Tabla 1, Tabla 2, …
  language: es

selection:
  mode: all                        # all | sections | tables
```

## Related guides

- [describe-data overview](describe-data.md) — produces the source CSV tables
- [statistical methods reference](describe-statistics.md) — how each statistic is calculated
- [Documentation index](README.md) — full workflow
