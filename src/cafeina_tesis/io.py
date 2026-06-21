"""Load the Qualtrics CSV export and apply the semantic column map.

Qualtrics exports have THREE header rows:
    row 0: question codes      (Q1, Q2, ... ) - NOT unique (two blocks collide)
    row 1: human-readable labels (Spanish text)
    row 2: ImportId JSON       ({"ImportId": "QID1"}) - unique per column

Because the code row reuses ``Q2``/``Q3``/``Q4_*`` for the hypothetical
"would you drink more?" block, we rename columns using the ImportId row, which
is unique, then apply ``config/column_map.yaml`` (keyed by ImportId).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from . import config


@dataclass
class QualtricsData:
    """Container for a loaded Qualtrics export.

    Attributes:
        df: the response data with semantic (renamed) columns.
        codes: original question code per import_id.
        labels: human-readable Spanish label per import_id.
        import_ids: ordered list of import ids (column order preserved).
        semantic_by_import_id: import_id -> semantic name mapping actually used.
    """

    df: pd.DataFrame
    codes: dict[str, str] = field(default_factory=dict)
    labels: dict[str, str] = field(default_factory=dict)
    import_ids: list[str] = field(default_factory=list)
    semantic_by_import_id: dict[str, str] = field(default_factory=dict)


def _parse_import_id(raw: str) -> str:
    """Extract the ImportId value from the row-2 JSON cell.

    Falls back to the raw string if it is not valid JSON.
    """
    raw = (raw or "").strip()
    if not raw:
        return ""
    try:
        obj = json.loads(raw)
        return str(obj.get("ImportId", raw))
    except (json.JSONDecodeError, AttributeError):
        return raw


def _flatten_column_map(cmap: dict) -> dict[str, str]:
    """Build a flat {import_id: semantic_name} dict from column_map.yaml.

    Walks every nested section except ``key`` and ``groups`` (which hold
    metadata and convenience lists, not import-id mappings).
    """
    skip_keys = {"key", "groups"}
    flat: dict[str, str] = {}

    def walk(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if isinstance(v, (dict, list)):
                    walk(v)
                elif isinstance(v, str):
                    # k is an import id, v is the semantic name
                    flat[k] = v
        # lists hold semantic names only (groups) -> ignored here

    for section, content in cmap.items():
        if section in skip_keys:
            continue
        walk(content)
    return flat


def load_qualtrics_csv(path: str | Path | None = None) -> QualtricsData:
    """Load the raw Qualtrics CSV and return a :class:`QualtricsData`.

    Args:
        path: CSV path. Defaults to the most recent file in ``data/raw/``.
    """
    csv_path = Path(path) if path is not None else config.latest_raw_csv()

    # Read the three header rows explicitly to preserve the ambiguous codes.
    #   row 0 = question codes, row 1 = labels, row 2 = ImportId JSON
    header = pd.read_csv(csv_path, nrows=3, header=None, dtype=str, keep_default_na=False)
    codes_row = header.iloc[0].tolist()      # row 0 = codes
    labels_row = header.iloc[1].tolist()     # row 1 = labels
    importid_row = header.iloc[2].tolist()   # row 2 = import ids

    import_ids = [_parse_import_id(x) for x in importid_row]

    # Read the actual data (skip the 3 header rows), assign unique import ids.
    df = pd.read_csv(csv_path, skiprows=3, header=None, dtype=str, keep_default_na=True)
    df.columns = import_ids

    codes = dict(zip(import_ids, codes_row))
    labels = dict(zip(import_ids, labels_row))

    # Apply semantic rename via column_map (import-id keyed).
    cmap = config.column_map()
    flat = _flatten_column_map(cmap)
    semantic_by_import_id = {iid: flat[iid] for iid in import_ids if iid in flat}

    df = df.rename(columns=semantic_by_import_id)

    return QualtricsData(
        df=df,
        codes=codes,
        labels=labels,
        import_ids=import_ids,
        semantic_by_import_id=semantic_by_import_id,
    )


def beverage_count_columns(cmap: dict | None = None) -> dict[str, list[str]]:
    """Return semantic count-column lists grouped by beverage family.

    Reads the ``groups`` section of column_map.yaml.
    """
    cmap = cmap or config.column_map()
    return cmap.get("groups", {})


def all_count_columns(cmap: dict | None = None) -> list[str]:
    """Flat list of every actual-consumption beverage count column."""
    groups = beverage_count_columns(cmap)
    cols: list[str] = []
    for key in ("energy_drink_counts", "coffee_counts", "tea_counts", "soda_counts", "bar_counts"):
        cols.extend(groups.get(key, []))
    return cols
