from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class QualtricsExport:
    responses: pd.DataFrame
    codebook: pd.DataFrame


def _parse_import_id(cell: object) -> str:
    if cell is None or (isinstance(cell, float) and pd.isna(cell)):
        return ""
    text = str(cell).strip()
    if not text or text == "Prueba":
        return text
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return text
    return str(payload.get("ImportId", text))


def load_qualtrics_export(path: Path, encoding: str = "utf-8-sig") -> QualtricsExport:
    raw = pd.read_csv(path, header=0, dtype=str, encoding=encoding, keep_default_na=False)

    if len(raw) < 3:
        raise ValueError(f"Expected Qualtrics metadata rows in {path}, found {len(raw)} data rows.")

    variable_names = raw.columns.tolist()
    question_text = raw.iloc[0].tolist()
    import_ids = [_parse_import_id(value) for value in raw.iloc[1].tolist()]
    responses = raw.iloc[2:].copy().reset_index(drop=True)

    if len(set(import_ids)) != len(import_ids):
        duplicates = sorted({name for name in import_ids if import_ids.count(name) > 1})
        raise ValueError(f"Duplicate ImportId values found: {duplicates}")

    responses.columns = import_ids
    codebook = pd.DataFrame(
        {
            "import_id": import_ids,
            "qualtrics_name": variable_names,
            "question_text": question_text,
        }
    )
    return QualtricsExport(responses=responses, codebook=codebook)
