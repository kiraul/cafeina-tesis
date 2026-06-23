from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

SCHEMA_TYPES = (
    "frequency",
    "numeric_summary",
    "multiselect",
    "gate_prevalence",
    "exceedance",
    "intake_crosstab",
    "chi2_summary",
    "stratified",
    "crosstab",
    "generic",
)

COLUMN_LABELS_ES: dict[str, str] = {
    "variable": "Variable",
    "value": "Categoría",
    "option": "Opción",
    "category": "Categoría",
    "n": "n",
    "pct": "%",
    "pct_of_valid": "% (válidos)",
    "valid_n": "n válido",
    "mean": "Media",
    "sd": "DE",
    "median": "Mediana",
    "q1": "Q1",
    "q3": "Q3",
    "iqr": "RIC",
    "min": "Mín.",
    "max": "Máx.",
    "max_score": "Puntaje máx.",
    "pct_correct_mean": "% acierto medio",
    "source": "Fuente",
    "column": "Columna",
    "yes_n": "n (sí)",
    "yes_pct": "% (sí)",
    "measure": "Medida",
    "threshold_mg": "Umbral (mg)",
    "scope": "Ámbito",
    "exceeded_n": "n excedido",
    "under_400_n": "n ≤400 mg",
    "under_400_pct": "% ≤400 mg",
    "over_400_n": "n >400 mg",
    "over_400_pct": "% >400 mg",
    "total_n": "n total",
    "under_400_pct_row": "% fila ≤400",
    "over_400_pct_row": "% fila >400",
    "chi2": "χ²",
    "df": "gl",
    "p_value": "p",
    "expected_min": "mín. esperado",
    "stratifier": "Estratificador",
    "level": "Nivel",
    "item": "Ítem",
    "domain": "Dominio",
    "correct_answer": "Respuesta correcta",
    "correct_n": "n correcto",
    "correct_pct": "% correcto",
    "no_se_pct": "% «No sé»",
    "items": "Ítems",
    "mean_correct": "Media aciertos",
    "sd_correct": "DE aciertos",
    "agreement_n": "n acuerdo",
    "agreement_pct": "% acuerdo",
    "perceived": "Autopercepción",
    "intake_tertile": "Tercil ingesta",
    "pct_within_row": "% por fila",
    "pct_within_col": "% por columna",
    "pct_within_tertile": "% por tercil",
    "knows_400mg_limit": "Conoce límite 400 mg",
    "exceedance_measure": "Medida excedencia",
    "exceedance": "Excedencia",
    "pct_within_knowledge": "% por conocimiento",
    "health_variable": "Variable salud",
    "group": "Grupo",
    "endorsed_n": "n endosado",
    "metric": "Métrica",
    "mean_daily_caffeine_mg": "Media mg/día",
    "median_daily_caffeine_mg": "Mediana mg/día",
    "mean_high_day_caffeine_mg": "Media mg día alto",
    "median_high_day_caffeine_mg": "Mediana mg día alto",
    "mean_additional_caffeine_mg": "Media mg adicional",
    "pct_exceeds_200mg": "% >200 mg",
    "pct_exceeds_400mg": "% >400 mg",
    "pct_high_day_exceeds_400mg": "% día alto >400 mg",
    "pct_exceeds_500mg": "% >500 mg",
    "energy_drink_prevalence_pct": "% beb. energéticas",
    "mean_energy_drink_mg": "Media mg beb. energ.",
    "mean_quiz_score": "Media cuestionario",
    "mean_quiz_domain_caffeine_content": "Media dom. contenido",
    "mean_quiz_domain_comparative_potency": "Media dom. potencia",
    "mean_quiz_domain_safety_risk": "Media dom. seguridad",
    "mean_quiz_domain_ingredients_myths": "Media dom. mitos",
    "section": "Sección",
    "min_answers": "Mín. respuestas",
    "mean_answered": "Media respondidas",
    "mg_per_unit": "mg/unidad",
    "mean_units": "Media unidades",
    "sd_units": "DE unidades",
    "median_units": "Mediana unidades",
    "pct_gt_zero": "% >0",
    "consumer_n": "n consumidores",
    "would_increase_n": "n aumentaría",
    "would_increase_pct": "% aumentaría",
    "non_empty_n": "n no vacío",
    "label": "Etiqueta",
}

TABLE_CAPTIONS_ES: dict[str, str] = {
    "sample_size": "Tamaño de la muestra analítica",
    "age_summary": "Edad de los participantes (años)",
    "gender": "Distribución por sexo",
    "year_of_study": "Distribución por año de estudio",
    "career": "Distribución por carrera (top 10 + Otro)",
    "transport": "Modos de transporte (multi-selección)",
    "financial_support": "Tipos de apoyo financiero (multi-selección)",
    "caffeine_budget": "Presupuesto personal para bebidas con cafeína",
    "section_completion": "Completitud por sección del cuestionario",
    "survey_duration": "Duración de la encuesta (segundos)",
    "gate_prevalence": "Prevalencia de consumo por fuente de cafeína",
    "consumption_typology": "Tipología de consumo de cafeína",
    "exceedance": "Proporción que excede umbrales de ingesta (mg/día)",
    "sources_used": "Número de fuentes de cafeína utilizadas",
    "quiz_total": "Puntaje total del cuestionario de conocimientos",
    "quiz_items": "Aciertos por ítem del cuestionario",
    "quiz_domains": "Aciertos por dominio del cuestionario",
    "quiz_confidence": "Confianza en las respuestas del cuestionario",
    "self_informedness": "Autopercepción de conocimiento sobre cafeína",
    "health_conditions": "Condiciones de salud autorreportadas",
    "sleep_problems": "Problemas de sueño",
    "anxiety_stress": "Ansiedad, estrés o ataques de pánico",
    "adverse_effects": "Efectos adversos endosados (multi-selección)",
    "withdrawal": "Síntomas de abstinencia al omitir cafeína",
    "intake_400mg_demographics_chi2": "Pruebas χ²: demografía por grupo de ingesta (≤400 vs >400 mg/día)",
}

SCHEMA_OVERRIDES: dict[str, str] = {
    "intake_400mg_demographics_chi2": "chi2_summary",
}


@dataclass
class TableMeta:
    key: str
    caption: str
    schema: str
    footnote: str
    display_columns: list[str]
    column_labels: dict[str, str]


def _humanize_key(key: str) -> str:
    return key.replace("_", " ").capitalize()


def _caption_for_key(table_key: str) -> str:
    if table_key in TABLE_CAPTIONS_ES:
        return TABLE_CAPTIONS_ES[table_key]
    prefix = "intake_400mg_vs_"
    if table_key.startswith(prefix):
        variable = table_key[len(prefix) :].replace("_", " ")
        return f"Comparación por grupo de ingesta: {variable}"
    return _humanize_key(table_key)


def detect_schema(df: pd.DataFrame, table_key: str) -> str:
    if table_key in SCHEMA_OVERRIDES:
        return SCHEMA_OVERRIDES[table_key]
    cols = set(df.columns)
    if {"under_400_n", "over_400_n"}.issubset(cols):
        return "intake_crosstab"
    if {"chi2", "p_value"}.issubset(cols):
        return "chi2_summary"
    if {"stratifier", "level"}.issubset(cols) and len(cols) > 5:
        return "stratified"
    if {"pct_within_row", "pct_within_col"}.intersection(cols):
        return "crosstab"
    if {"yes_n", "yes_pct"}.issubset(cols):
        return "gate_prevalence"
    if {"threshold_mg", "exceeded_n"}.issubset(cols):
        return "exceedance"
    if {"option", "pct_of_valid"}.issubset(cols):
        return "multiselect"
    if {"value", "n", "pct"}.issubset(cols):
        return "frequency"
    if {"mean", "sd", "median"}.issubset(cols):
        return "numeric_summary"
    return "generic"


def _default_footnote(schema: str, analytic_n: int | None) -> str:
    parts: list[str] = []
    if analytic_n is not None:
        parts.append(f"N analítico = {analytic_n}.")
    if schema == "frequency":
        parts.append("Porcentajes respecto al total de respuestas válidas.")
    elif schema == "multiselect":
        parts.append("Porcentajes respecto a participantes con respuesta válida (multi-selección).")
    elif schema == "numeric_summary":
        parts.append("Estadísticos descriptivos de la muestra.")
    elif schema == "intake_crosstab":
        parts.append("Porcentajes por columna dentro de cada grupo de ingesta (mg/día).")
    elif schema == "chi2_summary":
        parts.append("Prueba χ² de Pearson de independencia.")
    elif schema == "stratified":
        parts.append("Resumen estratificado por variable de agrupación.")
    elif schema == "gate_prevalence":
        parts.append("Prevalencia de consumo (respuesta «sí» al filtro de fuente).")
    elif schema == "exceedance":
        parts.append("Proporción que supera el umbral indicado (mg/día).")
    elif schema == "crosstab":
        parts.append("Tabla cruzada con porcentajes por fila y/o columna.")
    else:
        parts.append("Estadísticos descriptivos.")
    return " ".join(parts)


def _columns_for_schema(df: pd.DataFrame, schema: str) -> list[str]:
    drop_internal = {"variable", "column"}
    if schema == "frequency":
        return [c for c in ["value", "n", "pct"] if c in df.columns]
    if schema == "multiselect":
        return [c for c in ["option", "n", "pct_of_valid"] if c in df.columns]
    if schema == "numeric_summary":
        return [c for c in df.columns if c != "variable"]
    if schema == "intake_crosstab":
        return [
            c
            for c in [
                "category",
                "under_400_n",
                "under_400_pct",
                "over_400_n",
                "over_400_pct",
                "total_n",
            ]
            if c in df.columns
        ]
    if schema == "chi2_summary":
        return [c for c in ["variable", "valid_n", "under_400_n", "over_400_n", "chi2", "df", "p_value"] if c in df.columns]
    if schema == "stratified":
        return [c for c in df.columns if c not in drop_internal]
    return list(df.columns)


def get_table_meta(
    table_key: str,
    df: pd.DataFrame,
    analytic_n: int | None = None,
    language: str = "es",
) -> TableMeta:
    schema = detect_schema(df, table_key)
    caption = _caption_for_key(table_key)
    if language != "es":
        caption = _humanize_key(table_key)
    display_columns = _columns_for_schema(df, schema)
    labels = {col: COLUMN_LABELS_ES.get(col, col.replace("_", " ").capitalize()) for col in display_columns}
    footnote = _default_footnote(schema, analytic_n)
    return TableMeta(
        key=table_key,
        caption=caption,
        schema=schema,
        footnote=footnote,
        display_columns=display_columns,
        column_labels=labels,
    )
