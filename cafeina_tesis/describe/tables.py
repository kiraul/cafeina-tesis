from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from cafeina_tesis.cleaning.quality import (
    DEFAULT_CONSUMPTION_GATE_COLUMNS,
    DEFAULT_CONTEXT_COLUMNS,
    DEFAULT_DEMOGRAPHICS_COLUMNS,
    DEFAULT_KNOWLEDGE_COLUMNS,
    count_answered,
)
from cafeina_tesis.describe.stats import (
    multiselect_endorsements,
    n_pct_table,
    numeric_summary,
    tertile_labels,
    top_n_plus_other,
)
from cafeina_tesis.intake.compute import _is_yes

YES = "Sí"


def _gate_prevalence(df: pd.DataFrame, gates: dict[str, str]) -> pd.DataFrame:
    rows = []
    for name, column in gates.items():
        if column not in df.columns:
            continue
        valid = df[column].notna() & df[column].astype(str).str.strip().ne("")
        subset = df.loc[valid, column]
        n = len(subset)
        yes_n = int(subset.map(lambda v: _is_yes(v) or str(v).strip() == YES).sum())
        rows.append(
            {
                "source": name,
                "column": column,
                "valid_n": n,
                "yes_n": yes_n,
                "yes_pct": round(yes_n / n * 100, 2) if n else 0.0,
            }
        )
    return pd.DataFrame(rows)


def _composite_prevalence(df: pd.DataFrame, gates: dict[str, str]) -> pd.DataFrame:
    gate_cols = [c for c in gates.values() if c in df.columns]
    if not gate_cols:
        return pd.DataFrame()

    def any_yes(row: pd.Series) -> bool:
        return any(_is_yes(v) or str(v).strip() == YES for v in row if pd.notna(v) and str(v).strip())

    any_consumer = df[gate_cols].apply(any_yes, axis=1)
    ed = df[gates.get("energy_drinks", "QID39")].map(_is_yes) if "energy_drinks" in gates else False
    coffee = df[gates.get("coffee", "QID43")].map(_is_yes) if "coffee" in gates else False
    tea = df[gates.get("tea", "QID45")].map(_is_yes) if "tea" in gates else False

    patterns = []
    for idx in df.index:
        uses_ed = bool(ed.get(idx, False))
        uses_coffee_tea = bool(coffee.get(idx, False) or tea.get(idx, False))
        if not any_consumer.get(idx, False):
            patterns.append("No caffeine sources")
        elif uses_ed and not uses_coffee_tea:
            patterns.append("Energy drinks only")
        elif uses_coffee_tea and not uses_ed:
            patterns.append("Coffee/tea only (no energy drinks)")
        else:
            patterns.append("Mixed sources")
    pattern_series = pd.Series(patterns, index=df.index)
    return n_pct_table(pattern_series, "consumption_typology")


def build_demographics_table(df: pd.DataFrame, config: dict[str, Any]) -> dict[str, pd.DataFrame]:
    cols = config.get("columns", {})
    top_n = int(config.get("thresholds", {}).get("career_top_n", 10))
    tables: dict[str, pd.DataFrame] = {}

    age_col = cols.get("age", "QID3_TEXT")
    if age_col in df.columns:
        tables["age_summary"] = pd.DataFrame([numeric_summary(df[age_col], "age_years")])

    for key, label in [
        ("gender", "gender"),
        ("year_of_study", "year_of_study"),
        ("caffeine_budget", "caffeine_budget"),
    ]:
        column = cols.get(key)
        if column and column in df.columns:
            tables[label] = n_pct_table(df[column], label)

    career_col = cols.get("career")
    if career_col and career_col in df.columns:
        tables["career"] = top_n_plus_other(df[career_col], top_n, "career")

    transport_col = cols.get("transport")
    if transport_col and transport_col in df.columns:
        tables["transport"] = multiselect_endorsements(df[transport_col], "transport")

    support_col = cols.get("financial_support")
    if support_col and support_col in df.columns:
        tables["financial_support"] = multiselect_endorsements(df[support_col], "financial_support")

    duration_col = cols.get("duration", "duration")
    if duration_col in df.columns:
        tables["survey_duration"] = pd.DataFrame([numeric_summary(df[duration_col], "duration_seconds")])

    demo_n = count_answered(df, DEFAULT_DEMOGRAPHICS_COLUMNS)
    know_n = count_answered(df, DEFAULT_KNOWLEDGE_COLUMNS)
    cons_n = count_answered(df, DEFAULT_CONSUMPTION_GATE_COLUMNS)
    ctx_n = count_answered(df, DEFAULT_CONTEXT_COLUMNS)
    section_rows = [
        {"section": "demographics", "min_answers": 3, "mean_answered": round(float(demo_n.mean()), 2)},
        {"section": "knowledge", "min_answers": 7, "mean_answered": round(float(know_n.mean()), 2)},
        {"section": "consumption_gates", "min_answers": 2, "mean_answered": round(float(cons_n.mean()), 2)},
        {"section": "context", "min_answers": 3, "mean_answered": round(float(ctx_n.mean()), 2)},
    ]
    tables["section_completion"] = pd.DataFrame(section_rows)
    tables["sample_size"] = pd.DataFrame([{"n": len(df)}])
    return tables


def build_consumption_tables(df: pd.DataFrame, config: dict[str, Any]) -> dict[str, pd.DataFrame]:
    cols = config.get("columns", {})
    gates = cols.get("consumption_gates", {})
    intake = cols.get("intake", {})
    tables: dict[str, pd.DataFrame] = {}

    tables["gate_prevalence"] = _gate_prevalence(df, gates)
    tables["consumption_typology"] = _composite_prevalence(df, gates)

    for key, label in [
        ("total", "daily_caffeine_mg"),
        ("additional_total", "additional_caffeine_mg"),
        ("high_day_total", "high_day_caffeine_mg"),
        ("energy_drinks", "energy_drink_mg"),
        ("coffee", "coffee_mg"),
        ("tea", "tea_mg"),
        ("soda", "soda_mg"),
        ("other", "other_mg"),
        ("additional_energy_drinks", "additional_energy_drink_mg"),
        ("additional_coffee", "additional_coffee_mg"),
        ("additional_tea", "additional_tea_mg"),
        ("additional_soda", "additional_soda_mg"),
        ("additional_other", "additional_other_mg"),
    ]:
        column = intake.get(key)
        if column and column in df.columns:
            tables[f"intake_{label}"] = pd.DataFrame([numeric_summary(df[column], label)])

    consumer_mask = df["any_caffeine_consumer"] if "any_caffeine_consumer" in df.columns else None
    exceed_rows = []
    exceed_specs = [
        ("exceeds_400mg", 400, "daily_average"),
        ("exceeds_200mg", 200, "daily_average"),
        ("high_day_exceeds_400mg", 400, "high_day_total"),
        ("high_day_exceeds_200mg", 200, "high_day_total"),
    ]
    for key, label, measure in exceed_specs:
        column = intake.get(key)
        if column not in df.columns:
            continue
        for scope, mask in [("full_sample", pd.Series(True, index=df.index)), ("consumers_only", consumer_mask)]:
            if scope == "consumers_only" and consumer_mask is None:
                continue
            subset = df.loc[mask.fillna(False) if scope == "consumers_only" else mask, column]
            n = len(subset.dropna())
            exceeded = int(subset.fillna(False).astype(bool).sum())
            exceed_rows.append(
                {
                    "measure": measure,
                    "threshold_mg": label,
                    "scope": scope,
                    "n": n,
                    "exceeded_n": exceeded,
                    "pct": round(exceeded / n * 100, 2) if n else 0.0,
                }
            )
    if exceed_rows:
        tables["exceedance"] = pd.DataFrame(exceed_rows)

    sources_col = intake.get("sources_used", "caffeine_sources_used")
    if sources_col in df.columns:
        tables["sources_used"] = pd.DataFrame([numeric_summary(df[sources_col], "caffeine_sources_used")])

    brand_col = cols.get("energy_drink_brands")
    if brand_col and brand_col in df.columns:
        ed_users = df[gates.get("energy_drinks", "QID39")].map(_is_yes) if gates.get("energy_drinks") in df.columns else pd.Series(True, index=df.index)
        tables["energy_drink_brands"] = multiselect_endorsements(df.loc[ed_users, brand_col], "energy_drink_brands")

    for timing_key, label in [
        ("bedtime_within_6h", "bedtime_within_6h"),
        ("situations_energy_drinks", "situations_energy_drinks"),
        ("situations_coffee_tea", "situations_coffee_tea"),
        ("motives_energy_drinks", "motives_energy_drinks"),
        ("motives_coffee_tea", "motives_coffee_tea"),
    ]:
        column = cols.get(timing_key)
        if not column or column not in df.columns:
            continue
        if timing_key == "bedtime_within_6h":
            tables[label] = n_pct_table(df[column], label)
        else:
            tables[label] = multiselect_endorsements(df[column], label)

    perceived_col = cols.get("self_perceived_intake")
    total_col = intake.get("total", "daily_caffeine_mg")
    if perceived_col in df.columns and total_col in df.columns:
        tertiles = tertile_labels(df[total_col])
        cross = (
            pd.DataFrame({"perceived": df[perceived_col], "intake_tertile": tertiles})
            .dropna()
            .groupby(["perceived", "intake_tertile"], observed=True)
            .size()
            .reset_index(name="n")
        )
        if not cross.empty:
            total = cross.groupby("perceived")["n"].transform("sum")
            cross["pct_within_perceived"] = (cross["n"] / total * 100).round(2)
            tables["perceived_vs_intake_tertile"] = cross

    return tables


def build_knowledge_tables(df: pd.DataFrame, config: dict[str, Any]) -> dict[str, pd.DataFrame]:
    cols = config.get("columns", {})
    answer_key: dict[str, str] = config.get("quiz_answer_key", {})
    domains: dict[str, list[str]] = config.get("quiz_domains", {})
    agreement_values = set(config.get("likert_agreement_values", []))
    tables: dict[str, pd.DataFrame] = {}

    score_col = cols.get("quiz_score", "SC_3Jkll3AwFeoEZJc")
    if score_col in df.columns:
        score = pd.to_numeric(df[score_col], errors="coerce")
        max_score = int(config.get("columns", {}).get("quiz_score_max", 16))
        summary = numeric_summary(score, "quiz_score")
        summary["max_score"] = max_score
        summary["pct_correct_mean"] = round(summary.get("mean", 0) / max_score * 100, 2) if max_score else 0.0
        tables["quiz_total"] = pd.DataFrame([summary])

    item_rows = []
    for item, correct in answer_key.items():
        if item not in df.columns:
            continue
        valid = df[item].notna() & df[item].astype(str).str.strip().ne("")
        n = int(valid.sum())
        is_correct = df.loc[valid, item] == correct
        no_se = df.loc[valid, item].astype(str).str.strip().eq("No sé")
        item_rows.append(
            {
                "item": item,
                "correct_answer": correct,
                "valid_n": n,
                "correct_n": int(is_correct.sum()),
                "correct_pct": round(is_correct.sum() / n * 100, 2) if n else 0.0,
                "no_se_pct": round(no_se.sum() / n * 100, 2) if n else 0.0,
            }
        )
    if item_rows:
        tables["quiz_items"] = pd.DataFrame(item_rows)

    domain_rows = []
    for domain, items in domains.items():
        present = [item for item in items if item in df.columns]
        if not present:
            continue
        correct_count = sum((df[item] == answer_key[item]).astype(int) for item in present if item in answer_key)
        domain_rows.append(
            {
                "domain": domain,
                "items": len(present),
                "mean_correct": round(float(correct_count.mean()), 2),
                "sd_correct": round(float(correct_count.std(ddof=1)), 2) if len(df) > 1 else 0.0,
            }
        )
    if domain_rows:
        tables["quiz_domains"] = pd.DataFrame(domain_rows)

    for key, label in [("self_informedness", "self_informedness"), ("quiz_confidence", "quiz_confidence")]:
        column = cols.get(key)
        if column and column in df.columns:
            tables[label] = n_pct_table(df[column], label)

    for item in cols.get("attitudes", []):
        if item not in df.columns:
            continue
        tables[f"attitude_{item}"] = n_pct_table(df[item], item)
        valid = df[item].notna() & df[item].astype(str).str.strip().ne("")
        n = int(valid.sum())
        agree = int(df.loc[valid, item].isin(agreement_values).sum())
        tables[f"attitude_{item}_agreement"] = pd.DataFrame(
            [{"item": item, "valid_n": n, "agreement_n": agree, "agreement_pct": round(agree / n * 100, 2) if n else 0.0}]
        )

    seen_col = cols.get("seen_labels")
    if seen_col and seen_col in df.columns:
        tables["seen_labels"] = n_pct_table(df[seen_col], "seen_labels")
        recalled_col = cols.get("labels_recalled")
        if recalled_col and recalled_col in df.columns:
            seen_mask = df[seen_col].astype(str).str.strip().eq("Sí")
            tables["labels_recalled"] = multiselect_endorsements(df.loc[seen_mask, recalled_col], "labels_recalled")

    return tables


def build_health_tables(df: pd.DataFrame, config: dict[str, Any]) -> dict[str, pd.DataFrame]:
    cols = config.get("columns", {}).get("health", {})
    tables: dict[str, pd.DataFrame] = {}

    for key, label in [
        ("conditions", "health_conditions"),
        ("sleep_problems", "sleep_problems"),
        ("anxiety_stress", "anxiety_stress"),
        ("withdrawal", "withdrawal"),
    ]:
        column = cols.get(key)
        if column and column in df.columns:
            if key == "conditions":
                tables[label] = n_pct_table(df[column], label)
            else:
                tables[label] = n_pct_table(df[column], label)

    adverse_col = cols.get("adverse_effects")
    if adverse_col and adverse_col in df.columns:
        tables["adverse_effects"] = multiselect_endorsements(df[adverse_col], "adverse_effects")

    if "QID39" in df.columns and adverse_col in df.columns:
        ed_users = df["QID39"].map(_is_yes)
        any_adverse = df[adverse_col].notna() & df[adverse_col].astype(str).str.strip().ne("")
        rows = []
        for group, mask in [("energy_drink_users", ed_users), ("non_energy_drink_users", ~ed_users)]:
            subset = any_adverse & mask
            n = int(mask.sum())
            with_adverse = int((subset).sum())
            rows.append(
                {
                    "group": group,
                    "n": n,
                    "with_adverse_effects_n": with_adverse,
                    "pct": round(with_adverse / n * 100, 2) if n else 0.0,
                }
            )
        tables["adverse_by_energy_drink_use"] = pd.DataFrame(rows)

    return tables


def build_stratified_tables(df: pd.DataFrame, config: dict[str, Any]) -> dict[str, pd.DataFrame]:
    stratifiers = config.get("stratifiers", {})
    intake_cols = config.get("columns", {}).get("intake", {})
    gates = config.get("columns", {}).get("consumption_gates", {})
    score_col = config.get("columns", {}).get("quiz_score", "SC_3Jkll3AwFeoEZJc")
    tables: dict[str, pd.DataFrame] = {}

    def _stratify(stratifier_name: str, stratifier_col: str, *, is_tertile: bool = False) -> pd.DataFrame:
        if stratifier_col not in df.columns:
            return pd.DataFrame()
        groups = tertile_labels(df[stratifier_col]) if is_tertile else df[stratifier_col]
        rows = []
        for level in sorted(groups.dropna().unique(), key=str):
            mask = groups == level
            subset = df.loc[mask]
            row: dict[str, Any] = {
                "stratifier": stratifier_name,
                "level": str(level),
                "n": int(mask.sum()),
            }
            total_col = intake_cols.get("total", "daily_caffeine_mg")
            if total_col in df.columns:
                row["mean_daily_caffeine_mg"] = round(float(subset[total_col].mean()), 2)
            high_day_col = intake_cols.get("high_day_total", "high_day_caffeine_mg")
            if high_day_col in df.columns:
                row["mean_high_day_caffeine_mg"] = round(float(subset[high_day_col].mean()), 2)
            additional_col = intake_cols.get("additional_total", "additional_caffeine_mg")
            if additional_col in df.columns:
                row["mean_additional_caffeine_mg"] = round(float(subset[additional_col].mean()), 2)
            ed_gate = gates.get("energy_drinks", "QID39")
            if ed_gate in df.columns:
                row["energy_drink_prevalence_pct"] = round(
                    float(subset[ed_gate].map(_is_yes).mean() * 100), 2
                )
            ed_mg = intake_cols.get("energy_drinks", "energy_drink_mg")
            if ed_mg in df.columns:
                row["mean_energy_drink_mg"] = round(float(subset[ed_mg].mean()), 2)
            if score_col in df.columns:
                row["mean_quiz_score"] = round(float(pd.to_numeric(subset[score_col], errors="coerce").mean()), 2)
            rows.append(row)
        return pd.DataFrame(rows)

    if "knowledge_tertiles" in stratifiers:
        tables["by_knowledge_tertile"] = _stratify(
            "knowledge_tertile", stratifiers["knowledge_tertiles"], is_tertile=True
        )
    for name in ["self_informedness", "gender", "year_of_study", "caffeine_budget"]:
        if name in stratifiers:
            tables[f"by_{name}"] = _stratify(name, stratifiers[name])

    return tables


def build_tier2_tables(df: pd.DataFrame, config: dict[str, Any]) -> dict[str, pd.DataFrame]:
    from cafeina_tesis.config import load_config

    key_path = Path(config.get("caffeine_key", "config/caffeine_key.yaml"))
    tables: dict[str, pd.DataFrame] = {}
    try:
        key_config = load_config(key_path)
        units = key_config.get("units", {})
        gates = key_config.get("gates", {})
        count_rows = []
        for group_name, group in gates.items():
            gate_col = group.get("gate")
            gate_series = df[gate_col].map(_is_yes) if gate_col in df.columns else pd.Series(True, index=df.index)
            for column in group.get("columns", []):
                if column not in df.columns:
                    continue
                consumers = df.loc[gate_series]
                counts = pd.to_numeric(consumers[column], errors="coerce").fillna(0)
                n = len(counts)
                count_rows.append(
                    {
                        "group": group_name,
                        "column": column,
                        "mg_per_unit": units.get(column, 0),
                        "mean_units": round(float(counts.mean()), 2),
                        "sd_units": round(float(counts.std(ddof=1)), 2) if n > 1 else 0.0,
                        "median_units": round(float(counts.median()), 2),
                        "pct_gt_zero": round(float((counts > 0).mean() * 100), 2),
                        "consumer_n": n,
                    }
                )
        if count_rows:
            tables["beverage_counts_among_consumers"] = pd.DataFrame(count_rows)
    except Exception:
        pass

    counterfactual = config.get("counterfactual_gates", {})
    cf_rows = []
    for name, column in counterfactual.items():
        if column not in df.columns:
            continue
        valid = df[column].notna() & df[column].astype(str).str.strip().ne("")
        n = int(valid.sum())
        yes_n = int(df.loc[valid, column].map(_is_yes).sum())
        cf_rows.append(
            {
                "category": name,
                "column": column,
                "valid_n": n,
                "would_increase_n": yes_n,
                "would_increase_pct": round(yes_n / n * 100, 2) if n else 0.0,
            }
        )
    if cf_rows:
        tables["counterfactual_would_consume_more"] = pd.DataFrame(cf_rows)

    soda_variant_col = "QID48"
    if soda_variant_col in df.columns:
        soda_gate = config.get("columns", {}).get("consumption_gates", {}).get("soda", "QID47")
        if soda_gate in df.columns:
            soda_users = df[soda_gate].map(_is_yes)
            tables["soda_variant_preference"] = n_pct_table(
                df.loc[soda_users, soda_variant_col], "soda_variant"
            )

    return tables
