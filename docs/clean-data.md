# clean-data — Survey data cleaning

**Command:** `clean-data`  
**Configuration file:** `config/clean.yaml`

## What this tool does

`clean-data` takes the raw file exported from Qualtrics and produces a **clean analytic dataset** ready for statistical analysis.

In one run it:

1. Reads the Qualtrics CSV (including the special header rows Qualtrics adds).
2. Gives each question a stable column name so duplicate codes like `Q2` do not collide.
3. Applies **inclusion rules** aligned with the thesis proposal (who counts as a valid participant).
4. Removes **identifying information** (IP address, email, GPS coordinates, etc.).
5. Saves the results and a short **report** you can cite in your methods section.

You do not need to edit the CSV by hand in Excel before running this tool.

## Why we do this

Survey exports from Qualtrics contain:

- Extra metadata rows that are not real participants.
- Column names that repeat across sections of the survey.
- Personal data that should not appear in an analytic file.
- Responses that do not meet the study’s target population or quality standards.

Cleaning once, with documented rules, keeps the analysis **reproducible**: anyone can see exactly which responses were kept, which were excluded, and why.

## Before you start

You need:

1. A **Qualtrics CSV export** of your survey responses.
2. **Python 3.9+** installed, with the project dependencies (see [Setup](../README.md#setup) in the main README).
3. To run commands from the **project root** folder (the folder that contains `config/` and `README.md`).

Place your CSV in the project folder, for example `data.csv`, or remember its full path.

## How to run it

### Step 1 — Activate the environment

```bash
source .venv/bin/activate
```

(On Windows: `.venv\Scripts\activate`)

### Step 2 — Start the interactive tool

```bash
clean-data
```

A menu appears in the terminal. Use the **arrow keys** to move and **Enter** to select.

### Step 3 — Review settings

The screen shows:

- Which **input file** will be read.
- Which **output folder** will receive the results.
- Which **inclusion filters** are currently on or off.

If something is wrong, change it from the menu before running. Every change is saved automatically to `config/clean.yaml`.

### Step 4 — Run cleaning

Choose **Run cleaning**, confirm when prompted, and wait for the summary.

Example summary:

```
Raw responses:  434
Kept:           355
Excluded:       79

Exclusions by rule:
  • too_short: 38
  • incomplete_demographics: 9
  • no_core_content: 8
  • not_chilean: 19
  • not_puc_undergrad: 39
```

### Step 5 — Open the output files

By default, files are written to `data/clean/`. The file you need for analysis is **`responses.csv`**.

## Interactive menu options

| Option | What it does |
|--------|--------------|
| **Run cleaning** | Applies the current settings and writes output files. |
| **Change input file** | Pick a CSV from the project folder or type a custom path. |
| **Change output folder** | Choose where cleaned files are saved. |
| **Edit inclusion filters** | Turn rules on or off; set age range when the age filter is enabled. |
| **Quit** | Exit without running. |

## Inclusion rules (what gets excluded)

Rules can be turned on or off in the menu or in `config/clean.yaml`. When a response fails any active rule, it goes to `excluded.csv` — not to `responses.csv`.

### Response quality (content-based)

When **“Drop empty or unusable responses”** is on (recommended), the tool checks whether someone actually answered the survey — not only Qualtrics “Finished” flags.

| Rule name in report | Meaning |
|---------------------|---------|
| `too_short` | Survey took less than 45 seconds (or duration is missing). Likely a click-through. |
| `incomplete_demographics` | Too few demographic questions answered after passing the screeners. |
| `no_core_content` | No usable block of answers: not enough knowledge questions, consumption gate questions, or late-section context. |

**Partial completion is allowed.** For example, a participant who answered the knowledge section but skipped consumption can still be kept if they meet the other thresholds.

To use Qualtrics metadata instead (`finished = True`, `progress = 100`), turn off content-based filtering in the config (see [Configuration](#configuration) below).

### Target population (thesis proposal)

| Rule name in report | Meaning |
|---------------------|---------|
| `not_chilean` | Respondent did not confirm Chilean nationality (`QID1` ≠ “Sí”). |
| `not_puc_undergrad` | Respondent is not a PUC undergraduate (`QID2` ≠ “Sí”). |
| `age_outside_range` | Age is outside the configured range (default 18–25) or missing. Only applies when the age filter is on. |

### Qualtrics fraud flags

| Rule name in report | Meaning |
|---------------------|---------|
| `duplicate_respondent` | Qualtrics flagged a duplicate submission. |
| `ballot_box_stuffing` | Qualtrics flagged suspicious ballot-box stuffing. |

These are optional and off by default in the current configuration.

### Important note on exclusion counts

Counts in the report and console **can overlap**. One person may fail several rules at once (for example, not Chilean and too short). For the full picture per person, always read `_exclusion_reasons` in `excluded.csv`.

## Output files

| File | Use this for |
|------|--------------|
| **`responses.csv`** | **Main analytic dataset.** One row per included participant. Use this in R, SPSS, Excel, or Python for statistics. |
| `excluded.csv` | Everyone who was removed, with `_exclusion_reasons` explaining why. |
| `codebook.csv` | Dictionary: links each column name to the Qualtrics variable and the Spanish question text. |
| `cleaning_report.json` | Machine-readable summary: counts, exclusion breakdown, list of dropped metadata columns, timestamp. |

### Key columns in `responses.csv`

Look up full wording in `codebook.csv`. Commonly used columns:

| Column | Meaning |
|--------|---------|
| `_recordId` | Qualtrics response ID (not personal data, but unique per submission) |
| `QID1` | Chilean nationality (Sí / No) |
| `QID2` | PUC undergraduate (Sí / No) |
| `QID3_TEXT` | Age in years |
| `SC_3Jkll3AwFeoEZJc` | Knowledge quiz score (Qualtrics scoring) |
| `finished` | Whether Qualtrics marked the survey complete |
| `progress` | Completion percentage |

Identifying columns (IP, email, GPS, etc.) are removed from both kept and excluded files.

## Configuration

All defaults live in `config/clean.yaml`. The interactive menu edits this file for you; you can also open it in a text editor.

### Input and output

```yaml
input:
  path: data.csv          # your Qualtrics export
  encoding: utf-8-sig

output:
  dir: data/clean         # folder for output files
```

### Example — widen age range to 18–30

```yaml
filters:
  apply_age_range: true
  age_min: 18
  age_max: 30
```

### Example — disable age filter

```yaml
filters:
  apply_age_range: false
```

### Example — use Qualtrics “Finished” instead of content checks

```yaml
filters:
  require_usable_response: false
  require_finished: true
  require_full_progress: true
```

### Response quality thresholds

When content-based filtering is on, these values in `config/clean.yaml` control how strict the tool is:

| Setting | Default | Meaning |
|---------|---------|---------|
| `min_duration_seconds` | 45 | Minimum time on survey |
| `min_demographics_answers` | 3 | Minimum demographic questions answered |
| `min_knowledge_answers` | 7 | Minimum knowledge questions answered |
| `min_consumption_gate_answers` | 2 | Minimum “do you consume X?” gate answers |
| `min_context_answers` | 3 | Minimum late-section context answers |

## Writing the methods section

You can describe the cleaning process like this (adapt numbers from your `cleaning_report.json`):

> Responses were exported from Qualtrics and processed with a documented cleaning pipeline. Inclusion criteria required [Chilean nationality / PUC undergraduate status / age range, as configured]. Responses with insufficient engagement (duration under 45 seconds or fewer than the required answered items per section) were excluded. Identifying metadata was removed. Of *N* raw submissions, *K* were retained for analysis; exclusions are tabulated in `excluded.csv` with rule-level reasons.

Point readers to `codebook.csv` for variable definitions and to `cleaning_report.json` for exact counts at the time of analysis.

## Common issues

| Problem | What to check |
|---------|----------------|
| `responses.csv` has very few rows | Open `excluded.csv` and `cleaning_report.json`. Filters may be stricter than expected. |
| “Input file not found” | Set the correct path in the menu or in `config/clean.yaml`. Use quotes if the filename has spaces. |
| Duplicate column warnings in raw CSV | Normal for Qualtrics exports; the tool resolves names via ImportId. Use `codebook.csv` to interpret columns. |
| Command `clean-data` not found | Activate the virtual environment and run `pip install -r requirements.txt` (see main README). |

## What this tool does *not* do

- It does not run statistical tests or draw charts.
- It does not estimate daily caffeine intake in milligrams — use [estimate-intake](estimate-intake.md) next.
- It does not modify your original Qualtrics export — only reads it and writes new files.

## Next step

Run **[estimate-intake](estimate-intake.md)** to add daily caffeine (mg) columns, then **[describe-data](describe-data.md)** for results tables. See the [docs index](README.md) for the full workflow.
