"""Staged response-cleaning pipeline (Phase 1 core).

Implements the four-stage exclusion pipeline described in the plan:

    Stage 1  Hard exclusion (eligibility & completion)
    Stage 2  Response quality flags (speeders, missing score, progress)
    Stage 3  Sensible value bounds (counts, age)
    Stage 4  Outlier pruning (caffeine mg, energy-drink volume)

Design principles:
    * Config-driven via ``config/exclusion_criteria.yaml``.
    * Every excluded row is logged with its first-failing stage + rule and is
      retained in ``data/quarantine/`` (never silently dropped).
    * Flags and recodes are applied to surviving rows and logged separately.
    * A funnel (raw -> after each stage -> final N) is produced for notebook 02.

Usage (see notebooks/02_cleaning.ipynb):

    from cafeina_tesis import cleaning
    result = cleaning.run_pipeline()          # loads latest raw CSV
    result.summary()                          # prints funnel
    result.write_artifacts()                  # parquet + logs + summary md
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

from . import config
from . import io as data_io
from . import validation as val

ID_COL = "response_id"


@dataclass
class CleaningResult:
    """Outcome of a pipeline run."""

    clean: pd.DataFrame
    excluded: pd.DataFrame
    log: pd.DataFrame                       # response_id, stage, rule, action, detail
    funnel: list[tuple[str, int]]           # [(stage_name, rows_remaining), ...]
    criteria: dict
    qd: data_io.QualtricsData

    # ---- reporting -----------------------------------------------------------
    def summary(self) -> str:
        lines = ["Cleaning funnel (rows remaining after each stage):"]
        for stage, n in self.funnel:
            lines.append(f"  {stage:<32} {n:>5}")
        lines.append("")
        lines.append(f"Final analysis N: {len(self.clean)}")
        lines.append(f"Excluded total : {len(self.excluded)}")
        if not self.log.empty:
            lines.append("")
            lines.append("Exclusions by rule:")
            counts = (
                self.log[self.log["action"] == "exclude"]["rule"]
                .value_counts()
                .to_dict()
            )
            for rule, n in counts.items():
                lines.append(f"  {rule:<36} {n:>5}")
        text = "\n".join(lines)
        print(text)
        return text

    # ---- persistence ---------------------------------------------------------
    def write_artifacts(self) -> None:
        config.ensure_dirs()

        # Clean dataset
        self.clean.to_parquet(config.CLEAN_DATASET, index=False)

        # Exclusion log
        self.log.to_csv(config.EXCLUSION_LOG, index=False)

        # Quarantine bundles, split by first-failing stage
        if not self.excluded.empty:
            excl_log = self.log[self.log["action"] == "exclude"]
            merged = self.excluded.merge(
                excl_log[[ID_COL, "stage", "rule"]], on=ID_COL, how="left"
            )
            for stage, grp in merged.groupby("stage"):
                safe = str(stage).lower().replace(" ", "_")
                grp.to_csv(config.QUARANTINE_DIR / f"{safe}.csv", index=False)

        # Frozen criteria snapshot
        import yaml

        with open(config.CRITERIA_SNAPSHOT, "w", encoding="utf-8") as fh:
            yaml.safe_dump(self.criteria, fh, allow_unicode=True, sort_keys=False)

        # Human-readable summary report
        self._write_summary_md()

    def _write_summary_md(self) -> None:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M")
        lines = [
            "# Cleaning summary",
            "",
            f"Generated: {ts}",
            "",
            "## Funnel",
            "",
            "| Stage | Rows remaining | Removed at stage |",
            "|---|---|---|",
        ]
        prev = self.funnel[0][1] if self.funnel else 0
        for i, (stage, n) in enumerate(self.funnel):
            removed = 0 if i == 0 else prev - n
            lines.append(f"| {stage} | {n} | {removed} |")
            prev = n
        lines += [
            "",
            f"**Final analysis N: {len(self.clean)}**",
            "",
            "## Exclusions by rule",
            "",
            "| Rule | Count |",
            "|---|---|",
        ]
        excl = self.log[self.log["action"] == "exclude"]["rule"].value_counts()
        for rule, n in excl.items():
            lines.append(f"| {rule} | {n} |")

        flags = self.log[self.log["action"] == "flag"]["rule"].value_counts()
        if not flags.empty:
            lines += ["", "## Flags (kept, for manual review)", "", "| Flag | Count |", "|---|---|"]
            for rule, n in flags.items():
                lines.append(f"| {rule} | {n} |")

        recodes = self.log[self.log["action"] == "recode"]["rule"].value_counts()
        if not recodes.empty:
            lines += ["", "## Recodes applied", "", "| Recode | Count |", "|---|---|"]
            for rule, n in recodes.items():
                lines.append(f"| {rule} | {n} |")

        with open(config.CLEANING_SUMMARY, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")


class _LogBuilder:
    """Accumulates exclusion/flag/recode log entries."""

    def __init__(self) -> None:
        self.rows: list[dict] = []

    def add(self, ids, stage: str, rule: str, action: str, detail: str = "") -> None:
        for rid in ids:
            self.rows.append(
                {ID_COL: rid, "stage": stage, "rule": rule, "action": action, "detail": detail}
            )

    def frame(self) -> pd.DataFrame:
        cols = [ID_COL, "stage", "rule", "action", "detail"]
        if not self.rows:
            return pd.DataFrame(columns=cols)
        return pd.DataFrame(self.rows)[cols]


def _ids(df: pd.DataFrame) -> list:
    if ID_COL in df.columns:
        return df[ID_COL].tolist()
    return df.index.tolist()


def run_pipeline(
    qd: data_io.QualtricsData | None = None,
    criteria: dict | None = None,
) -> CleaningResult:
    """Run the full staged cleaning pipeline.

    Args:
        qd: pre-loaded data. If None, loads the latest raw CSV.
        criteria: exclusion criteria dict. If None, loads the YAML config.
    """
    qd = qd or data_io.load_qualtrics_csv()
    criteria = criteria or config.exclusion_criteria()
    cmap = config.column_map()

    work = qd.df.copy()
    if ID_COL not in work.columns:
        work[ID_COL] = [f"row_{i}" for i in range(len(work))]

    log = _LogBuilder()
    funnel: list[tuple[str, int]] = [("raw", len(work))]
    excluded_frames: list[pd.DataFrame] = []

    count_cols = data_io.all_count_columns(cmap)
    be_cols = cmap["groups"].get("energy_drink_counts", [])

    def drop(mask: pd.Series, stage: str, rule: str, detail: str = "") -> None:
        nonlocal work
        mask = mask.reindex(work.index, fill_value=False)
        hit = work[mask]
        if len(hit):
            log.add(_ids(hit), stage, rule, "exclude", detail)
            excluded_frames.append(hit)
            work = work[~mask]

    # ------------------------------------------------------------------ Stage 1
    he = criteria.get("hard_exclusion", {})
    comp = he.get("completion")
    if comp:
        for rule, mask in val.insufficient_completion_masks(work, comp).items():
            detail = {
                "progress_below_min": f"progress < {comp.get('min_progress')}",
                "missing_core_field": "required field blank",
                "no_consumption_gate": "no consumption gate answered",
            }.get(rule, "")
            drop(mask, "stage1_hard", rule, detail)
    elif he.get("require_finished", False):
        drop(~work.get("finished", pd.Series("", index=work.index)).astype(str).eq("True"),
             "stage1_hard", "not_finished")
    if he.get("require_chilean", True) and "es_chileno" in work:
        drop(work["es_chileno"].fillna("").str.strip().str.lower().eq("no"),
             "stage1_hard", "not_chilean")
    if he.get("require_undergrad", True) and "es_pregrado" in work:
        ug = work["es_pregrado"].fillna("").str.strip().str.lower()
        drop(~ug.isin({"sí", "si"}), "stage1_hard", "not_undergrad",
             "No or blank on pregrado")
    if he.get("exclude_duplicate", True) and "dup_flag" in work:
        drop(work["dup_flag"].fillna("").str.strip().str.lower().eq("true"),
             "stage1_hard", "duplicate_respondent")
    if he.get("exclude_ballot_stuffing", True) and "ballot_stuffing_flag" in work:
        drop(work["ballot_stuffing_flag"].fillna("").str.strip().str.lower().eq("true"),
             "stage1_hard", "ballot_box_stuffing")
    funnel.append(("after_stage1_hard", len(work)))

    # ------------------------------------------------------------------ Stage 2
    q = criteria.get("quality", {})
    if "duration_seconds" in work:
        dur = pd.to_numeric(work["duration_seconds"], errors="coerce")
        drop(dur < q.get("min_duration_seconds", 180), "stage2_quality", "speeder",
             f"< {q.get('min_duration_seconds', 180)}s")
    if q.get("require_knowledge_score", True) and "conocimiento_score" in work:
        score = pd.to_numeric(work["conocimiento_score"], errors="coerce")
        drop(score.isna(), "stage2_quality", "missing_knowledge_score")
    if q.get("require_progress_complete", True) and "progress" in work:
        prog = pd.to_numeric(work["progress"], errors="coerce")
        drop(prog != 100, "stage2_quality", "progress_incomplete")
    funnel.append(("after_stage2_quality", len(work)))

    # ------------------------------------------------------------------ Stage 3
    b = criteria.get("bounds", {})
    work = val.coerce_counts(work, count_cols)
    drop(val.negative_count_mask(work, count_cols), "stage3_bounds", "negative_counts")
    # Per-item ceiling: cap (default) or exclude
    per_item_ceiling = b.get("max_drinks_per_item", 10)
    if b.get("per_item_action", "cap") == "exclude":
        drop(val.per_item_over_mask(work, count_cols, per_item_ceiling),
             "stage3_bounds", "per_item_over_ceiling")
    else:
        capped = val.per_item_over_mask(work, count_cols, per_item_ceiling)
        if capped.any():
            log.add(_ids(work[capped]), "stage3_bounds", "per_item_capped", "cap",
                    f"capped to {per_item_ceiling}/item")
            work = val.cap_per_item(work, count_cols, per_item_ceiling)
    # Total drinks ceiling: exclude
    drop(val.total_drinks_over_mask(work, count_cols, b.get("max_total_drinks_per_day", 30)),
         "stage3_bounds", "total_drinks_over_ceiling")
    funnel.append(("after_stage3_bounds", len(work)))

    # ------------------------------------------------------------------ Stage 4
    o = criteria.get("outliers", {})
    from .scoring import compute_caffeine_mg

    work["cafeina_mg_dia"] = compute_caffeine_mg(work, cmap, config.caffeine_content())
    drop(val.over_threshold_mask(work["cafeina_mg_dia"], o.get("max_caffeine_mg_per_day", 2000)),
         "stage4_outliers", "caffeine_over_max_mg")
    # Energy-drink volume ceiling
    be_total = val.total_drinks(work, be_cols)
    if o.get("energy_drink_action", "exclude") == "exclude":
        drop(be_total > o.get("max_energy_drinks_per_day", 15),
             "stage4_outliers", "energy_drinks_over_max")
    # IQR flag (kept for manual review)
    iqr_mask = val.iqr_outlier_mask(work["cafeina_mg_dia"], o.get("iqr_multiplier", 3.0))
    iqr_mask = iqr_mask.reindex(work.index, fill_value=False)
    if iqr_mask.any():
        log.add(_ids(work[iqr_mask]), "stage4_outliers", "caffeine_iqr_outlier", "flag",
                "above Q3 + k*IQR; review")
        work["caffeine_iqr_flag"] = iqr_mask
    funnel.append(("after_stage4_outliers", len(work)))

    if excluded_frames:
        # Align columns across stage slices (later stages add derived columns)
        all_cols = qd.df.columns.tolist()
        for extra in ("cafeina_mg_dia", "caffeine_iqr_flag"):
            if extra not in all_cols:
                all_cols.append(extra)
        excluded = pd.concat(
            [f.reindex(columns=all_cols) for f in excluded_frames], ignore_index=True
        )
    else:
        excluded = pd.DataFrame()

    return CleaningResult(
        clean=work.reset_index(drop=True),
        excluded=excluded,
        log=log.frame(),
        funnel=funnel,
        criteria=criteria,
        qd=qd,
    )
