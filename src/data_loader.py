from pathlib import Path
import pandas as pd

from config import PERSON_COLUMNS, RELATIONSHIP_COLUMNS


def _ensure_columns(df: pd.DataFrame, expected: list[str]) -> pd.DataFrame:
    """Ergänzt fehlende optionale Spalten leer und sortiert konsistent."""
    for col in expected:
        if col not in df.columns:
            df[col] = ""
    return df[expected].copy()


def _tag_source(df: pd.DataFrame, file_name: str) -> pd.DataFrame:
    """Speichert Dateiname und Excel-/CSV-Zeilennummer (inkl. Header = Zeile 1)."""
    df["_source_file"] = file_name
    df["_source_row"] = range(2, len(df) + 2)
    return df


def load_raw_data(raw_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Lädt und kombiniert alle persons/relationships aus CSV- und Excel-Dateien."""
    person_frames = []
    rel_frames = []

    if not raw_dir.exists():
        raise FileNotFoundError(f"Eingabeordner nicht gefunden: {raw_dir}")

    for path in sorted(raw_dir.iterdir()):
        if path.suffix.lower() == ".csv":
            name_lower = path.name.lower()
            df = pd.read_csv(path, dtype=str, keep_default_na=False)
            if "person" in name_lower:
                df = _ensure_columns(df, PERSON_COLUMNS)
                person_frames.append(_tag_source(df, path.name))
            elif "relationship" in name_lower or "relation" in name_lower:
                df = _ensure_columns(df, RELATIONSHIP_COLUMNS)
                rel_frames.append(_tag_source(df, path.name))

        elif path.suffix.lower() == ".xlsx":
            xls = pd.ExcelFile(path)
            sheets_lower = {s.lower(): s for s in xls.sheet_names}
            if "persons" in sheets_lower:
                df = pd.read_excel(xls, sheet_name=sheets_lower["persons"], dtype=str, keep_default_na=False)
                df = _ensure_columns(df, PERSON_COLUMNS)
                person_frames.append(_tag_source(df, f"{path.name}::{sheets_lower['persons']}"))
            if "relationships" in sheets_lower:
                df = pd.read_excel(xls, sheet_name=sheets_lower["relationships"], dtype=str, keep_default_na=False)
                df = _ensure_columns(df, RELATIONSHIP_COLUMNS)
                rel_frames.append(_tag_source(df, f"{path.name}::{sheets_lower['relationships']}"))

    persons_df = (
        pd.concat(person_frames, ignore_index=True)
        if person_frames
        else pd.DataFrame(columns=PERSON_COLUMNS + ["_source_file", "_source_row"])
    )
    rels_df = (
        pd.concat(rel_frames, ignore_index=True)
        if rel_frames
        else pd.DataFrame(columns=RELATIONSHIP_COLUMNS + ["_source_file", "_source_row"])
    )

    return persons_df, rels_df
