# estimate-intake — Daily caffeine intake (mg)

**Command:** `estimate-intake`  
**Configuration files:** `config/estimate_intake.yaml`, `config/caffeine_key.yaml`

## What this tool does

`estimate-intake` reads the cleaned analytic dataset (`responses.csv`) and calculates **estimated caffeine intake in milligrams** for each participant.

The survey has two consumption blocks:

1. **Normal-day counts** — how many units of each beverage/source the respondent consumes on a typical day.
2. **High-caffeine-day delta** — for respondents who would consume more on certain days, how many *additional* units they would add.

The tool produces **two intake measures**:

| Measure | Column | Meaning |
|---------|--------|---------|
| **Daily average** | `daily_caffeine_mg` | Typical-day intake from normal-day counts only |
| **High-day total** | `high_day_caffeine_mg` | Daily average plus the additional delta from the second block |

Both use the same mg-per-unit key from `config/caffeine_key.yaml`. The result is a new dataset with intake columns added — ready for descriptive statistics and hypothesis tests.

You do not need to calculate milligrams by hand in Excel.

## Why we do this

The thesis objectives require reporting **how much caffeine** students consume, not only whether they consume energy drinks. The survey asks for counts by beverage type and size; this tool converts those counts into mg estimates using documented assumptions from the *Clave para cantidades de cafeína*.

Separating **daily average** from **high-day total** matches the survey structure: baseline consumption and the extra intake respondents report for days when they consume more caffeine.

That makes intake **reproducible**: the same key and formula always produce the same mg estimates from the same responses.

## Before you start

You need:

1. A completed **`clean-data`** run — specifically `data/clean/responses.csv`.
2. Python 3.9+ with project dependencies installed (see [Setup](../README.md#setup)).
3. To run commands from the **project root** folder.

## How to run it

### Step 1 — Activate the environment

```bash
source .venv/bin/activate
```

### Step 2 — Run the tool

```bash
estimate-intake
```

Example output:

```
Input:   data/clean/responses.csv
Output:  data/intake/responses_with_intake.csv
N:       475
Daily average (mg): mean 363.56, median 178.0
Additional delta (mg): mean 142.31, median 0.0
High-day total (mg): mean 505.87, median 228.0
Daily >400 mg: 19.58% | >200 mg: 44.42%
High-day >400 mg: 31.16% | >200 mg: 58.74%
Any source: 90.74%
```

### Step 3 — Open the output

The main file is **`data/intake/responses_with_intake.csv`**. It contains all original columns plus the new intake fields listed below.

## How intake is calculated

### Daily average (normal-day consumption)

For each participant:

```
daily_caffeine_mg = Σ (normal_day_count × mg_per_unit)
```

- **count** comes from the normal-day consumption grid (e.g. `QID41_1` = number of small Red Bulls per day).
- **mg_per_unit** comes from `config/caffeine_key.yaml`.

### Additional delta (high-caffeine days)

For each participant who answers **Sí** to a “would you consume more…” gate, the tool sums additional units from the follow-up grid:

```
additional_caffeine_mg = Σ (additional_count × mg_per_unit)
```

Additional columns mirror the normal-day grid (e.g. `QID1220291106_1` uses the same mg as `QID41_1`). If the respondent answers **No** to the gate, the delta for that source is zero.

### High-day total

```
high_day_caffeine_mg = daily_caffeine_mg + additional_caffeine_mg
```

This is **not** a replacement total — it is the daily average plus the reported extra intake on days when the respondent would consume more caffeine.

### Gate questions

If a participant answered **No** to “Do you drink energy drinks?” (`QID39`), their energy-drink counts are treated as zero for intake purposes. The same logic applies to coffee, tea, soda, protein bars, pills, and other forms — each group has a gate column in the caffeine key.

If they answered **Sí** but left a count blank, that count is treated as **0** (they consume that product but none that day).

The high-caffeine-day block uses its own gates (e.g. `QID1220291104` for additional energy drinks). The same blank-as-zero rule applies there.

### Caffeine key (mg per unit)

The authoritative values live in `config/caffeine_key.yaml`. Summary:

| Category | Examples | mg/unit |
|----------|----------|--------:|
| Energy drinks | Red Bull 250 ml | 80 |
| | Red Bull 355 ml | 114 |
| | Monster traditional | 140 |
| | Score Original / flavored (combined column) | 148 |
| | Score Mango | 195 |
| Coffee | Nescafé (1 tsp) | 65 |
| | Filter coffee (standard cup) | 100 |
| | Espresso (single) | 63 |
| | Decaf | 0 |
| Tea | Black tea | 48 |
| | Green tea | 30 |
| | Mate (per round) | 50 |
| Soda | Coke/Pepsi normal or zero, 350 ml can | 35 |
| | Coke/Pepsi light, 350 ml can | 43 |
| Other | Protein bar (Marley Coffee) | 65 |

**Special notes** (also documented in the config):

- **Score column `QID41_7`** groups several flavors; we use **148 mg** (average of Original 155 mg and flavored 142 mg) because the survey does not split them.
- **Mate** uses **50 mg** per round — marked as a rough estimate in the thesis key.
- **Decaf coffee** and **herbal tea** contribute **0 mg**.

### Pills and other forms

When a participant reports caffeine pills (`QID52`) or other forms (`QID54`) and provides free text, the tool looks for a number followed by “mg” in the text. If no mg value is found, that source contributes **0** to the automated total. The same parsing applies to the additional-delta block (`QID1220291117_TEXT`, `QID1220291118_1_TEXT`).

## New columns in the output

### Daily average (normal-day)

| Column | Meaning |
|--------|---------|
| `energy_drink_mg` | Daily mg from energy drinks only |
| `coffee_mg` | Daily mg from coffee |
| `tea_mg` | Daily mg from tea and mate |
| `soda_mg` | Daily mg from caffeinated soda |
| `other_mg` | Protein bars + parsed pills/other text |
| `daily_caffeine_mg` | **Total estimated daily average intake** |
| `exceeds_400mg` | True if daily average > 400 mg/day |
| `exceeds_200mg` | True if daily average > 200 mg/day |

### Additional delta (high-caffeine days)

| Column | Meaning |
|--------|---------|
| `additional_energy_drink_mg` | Additional mg from energy drinks |
| `additional_coffee_mg` | Additional mg from coffee |
| `additional_tea_mg` | Additional mg from tea and mate |
| `additional_soda_mg` | Additional mg from soda |
| `additional_other_mg` | Additional mg from bars, pills, other text |
| `additional_caffeine_mg` | **Total additional delta** |

### High-day total

| Column | Meaning |
|--------|---------|
| `high_day_caffeine_mg` | **Daily average + additional delta** |
| `high_day_exceeds_400mg` | True if high-day total > 400 mg/day |
| `high_day_exceeds_200mg` | True if high-day total > 200 mg/day |

### Other

| Column | Meaning |
|--------|---------|
| `any_caffeine_consumer` | True if any consumption gate = Sí |
| `caffeine_sources_used` | Number of distinct source types consumed (0–7) |

## Output files

| File | Use this for |
|------|--------------|
| **`responses_with_intake.csv`** | Main analytic dataset with mg columns (implausible-intake responses removed). Input for `describe-data` and future hypothesis tests. |
| `excluded.csv` | Responses removed for implausible daily caffeine intake or absurd unit counts, with `_exclusion_reasons`. |
| `intake_report.json` | Summary: N in/out, mean/median for daily average, additional delta, and high-day total; % exceeding 400 and 200 mg for both measures; exclusion counts; timestamp. |

## Implausible intake exclusions

After computing intake, the tool removes responses that likely reflect **misunderstanding of the consumption questions** rather than real behavior. Two rules apply (either can trigger exclusion):

| Rule | Default | Rationale |
|------|---------|-----------|
| `implausible_daily_caffeine_mg` | Daily average > **2,000 mg** | Far above any plausible daily intake (FDA guidance: 400 mg/day for most adults; acute lethal dose ≈ 10,000 mg). Totals above 2,000 mg indicate invalid counts. |
| `implausible_unit_count` | Any single beverage count > **50** | Catches typos such as entering `1000` mate rounds instead of a realistic daily quantity. |

Excluded rows are written to `data/intake/excluded.csv` with `_exclusion_reasons`. Summary statistics and `describe-data` use only the retained rows in `responses_with_intake.csv`.

To disable or adjust thresholds, edit `config/estimate_intake.yaml`:

```yaml
exclusion:
  enabled: true
  daily_column: daily_caffeine_mg
  max_daily_caffeine_mg: 2000
  max_units_per_item: 50
```

## Configuration

### Input and output (`config/estimate_intake.yaml`)

```yaml
input:
  path: data/clean/responses.csv

caffeine_key: config/caffeine_key.yaml

output:
  dir: data/intake
  responses_file: responses_with_intake.csv
  report_file: intake_report.json

thresholds:
  exceeds_400mg: 400
  exceeds_200mg: 200
```

### Changing mg values or additional column mappings

Edit `config/caffeine_key.yaml` — not the Python code. Normal-day units live under `units:`; the high-caffeine-day block mappings live under `additional:`. After changing the key, re-run `estimate-intake` and then `describe-data`.

## Writing the methods section

You can describe intake estimation like this (adapt numbers from `intake_report.json`):

> Daily caffeine intake (mg) was estimated from self-reported normal-day consumption counts by beverage type and serving size. Each count was multiplied by a fixed caffeine content (mg) based on a literature- and label-informed key developed for this study (see `config/caffeine_key.yaml`). Totals were summed across energy drinks, coffee, tea, caffeinated soda, protein bars, and free-text entries for pills or other sources when mg was stated. Participants who denied consuming a category were assigned zero for that category.
>
> A second measure captured days when respondents would consume more caffeine: for each source, additional unit counts were converted to mg using the same key and summed as a delta (`additional_caffeine_mg`). The high-day total (`high_day_caffeine_mg`) was defined as the daily average plus this delta. Intake exceeding 400 mg/day was flagged as a secondary descriptive outcome for both the daily average and the high-day total.
>
> Responses with implausible daily caffeine intake (>2,000 mg/day) or any single beverage count above 50 units were excluded as likely survey misunderstanding (see `data/intake/excluded.csv`).

Cite the caffeine key file or an appendix table derived from it for full mg-per-unit values.

## Common issues

| Problem | What to check |
|---------|----------------|
| “Input not found” | Run `clean-data` first; confirm `config/estimate_intake.yaml` points to `responses.csv`. |
| All intake values are 0 | Consumption gate columns may be empty for your sample; check `responses.csv` and partial-completion filters. |
| Totals seem too high/low | Review counts in raw columns (`QID41_*`, etc.) and mg values in `caffeine_key.yaml`. |
| Additional delta always 0 | Check that high-caffeine-day gate columns (`QID1220291104`, etc.) and count grids are present in `responses.csv`. |
| Fewer rows after intake than after cleaning | Review `data/intake/excluded.csv` for implausible daily intake or absurd unit counts. |
| Command not found | Activate the virtual environment and run `pip install -r requirements.txt`. |

## What this tool does *not* do

- It does not clean or filter responses for demographics or survey quality (use `clean-data` first).
- It does not run descriptive statistics or hypothesis tests (use `describe-data` next).
- It does not estimate how often high-caffeine days occur — it only quantifies the additional intake reported for those days.

## Next step

Run **`describe-data`** to produce tables for the Results section. See the [describe-data guide](describe-data.md).
