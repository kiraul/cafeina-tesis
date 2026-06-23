from __future__ import annotations

TABLE_SECTION_PREFIXES: list[tuple[str, str]] = [
    ("Sample and demographics", "tables/sample_size"),
    ("Sample and demographics", "tables/age_summary"),
    ("Sample and demographics", "tables/gender"),
    ("Sample and demographics", "tables/year_of_study"),
    ("Sample and demographics", "tables/career"),
    ("Sample and demographics", "tables/transport"),
    ("Sample and demographics", "tables/financial_support"),
    ("Sample and demographics", "tables/caffeine_budget"),
    ("Sample and demographics", "tables/section_completion"),
    ("Sample and demographics", "tables/survey_duration"),
    ("Intake group comparisons (≤400 vs >400 mg/day)", "tables/intake_400mg"),
    ("Consumption", "tables/gate_prevalence"),
    ("Consumption", "tables/consumption_typology"),
    ("Consumption", "tables/intake_"),
    ("Consumption", "tables/exceedance"),
    ("Consumption", "tables/sources_used"),
    ("Consumption", "tables/energy_drink"),
    ("Consumption", "tables/self_perceived_intake"),
    ("Consumption", "tables/bedtime_within_6h"),
    ("Consumption", "tables/situations_"),
    ("Consumption", "tables/motives_"),
    ("Consumption", "tables/perceived_vs_"),
    ("Knowledge", "tables/quiz_"),
    ("Knowledge", "tables/self_informedness"),
    ("Knowledge", "tables/attitude_"),
    ("Knowledge", "tables/seen_labels"),
    ("Knowledge", "tables/labels_recalled"),
    ("Knowledge", "tables/knowledge_400mg"),
    ("Health", "tables/health_"),
    ("Health", "tables/sleep_"),
    ("Health", "tables/anxiety_"),
    ("Health", "tables/adverse_"),
    ("Health", "tables/withdrawal"),
    ("Stratified summaries", "tables/by_"),
    ("Exploratory (Tier 2)", "tables/beverage_counts"),
    ("Exploratory (Tier 2)", "tables/soda_variant"),
    ("Exploratory (Tier 2)", "tables/counterfactual_"),
    ("Exploratory (Tier 2)", "tables/manual_intake"),
]


def group_table_files(table_files: list[str]) -> list[tuple[str, list[str]]]:
    """Group table paths into report sections (order preserved within groups)."""
    assigned: set[str] = set()
    sections: list[tuple[str, list[str]]] = []
    for section_name, prefix in TABLE_SECTION_PREFIXES:
        matches = [path for path in table_files if path.startswith(prefix) and path not in assigned]
        if not matches:
            continue
        if sections and sections[-1][0] == section_name:
            sections[-1][1].extend(matches)
        else:
            sections.append((section_name, matches))
        assigned.update(matches)

    other = [path for path in table_files if path not in assigned]
    if other:
        sections.append(("Other", other))
    return sections


def group_table_keys(table_keys: list[str]) -> list[tuple[str, list[str]]]:
    """Group bare table keys (no tables/ prefix) into sections."""
    prefixed = [f"tables/{key}" for key in table_keys]
    grouped = group_table_files(prefixed)
    return [(name, [path.removeprefix("tables/") for path in paths]) for name, paths in grouped]
