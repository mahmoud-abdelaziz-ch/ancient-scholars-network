import re
from difflib import SequenceMatcher
import pandas as pd

from config import (
    ALLOWED_CERTAINTY,
    ALLOWED_RELATIONS,
    ALLOWED_RELIGIONS,
    PLACEHOLDER_VALUES,
    RELATION_NORMALIZATION,
    RELIGION_NORMALIZATION,
)


def _clean_text(value: str) -> str:
    """Entfernt führende/nachfolgende Leerzeichen und fasst Doppelleerzeichen zusammen."""
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def _log_error(
    errors: list[dict],
    severity: str,
    code: str,
    entity: str,
    record_id: str,
    row: pd.Series,
    message: str,
) -> None:
    errors.append({
        "Severity": severity,
        "Code": code,
        "Entity": entity,
        "ID": record_id,
        "File": row.get("_source_file", ""),
        "Row": row.get("_source_row", ""),
        "Message": message,
    })


def normalize_persons(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in df.columns:
        if not col.startswith("_"):
            df[col] = df[col].apply(_clean_text)

    def norm_religion(val: str) -> str:
        if not val:
            return ""
        return RELIGION_NORMALIZATION.get(val.lower(), val)

    def norm_plre(val: str) -> str:
        if val.lower() in PLACEHOLDER_VALUES:
            return ""
        return val

    df["Religion"] = df["Religion"].apply(norm_religion)
    df["ID_PLRE"] = df["ID_PLRE"].apply(norm_plre)
    return df


def normalize_relationships(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in df.columns:
        if not col.startswith("_"):
            df[col] = df[col].apply(_clean_text)

    def norm_relation(val: str) -> str:
        low = val.lower()
        return RELATION_NORMALIZATION.get(low, low)

    def norm_certainty(val: str) -> str:
        if not val:
            return "Confirmed"
        return val.capitalize()

    df["RelationType"] = df["RelationType"].apply(norm_relation)
    df["Certainty"] = df["Certainty"].apply(norm_certainty)
    return df


def validate_persons(df: pd.DataFrame, errors: list[dict]) -> pd.DataFrame:
    valid_rows = []
    seen_ids = set()

    for _, row in df.iterrows():
        pid = row["PersonID"]
        name = row["Name"]
        religion = row["Religion"]

        if not pid:
            _log_error(errors, "ERROR", "E_MISSING_PK", "persons", "", row, "PersonID fehlt.")
            continue
        if pid in seen_ids:
            _log_error(errors, "ERROR", "E_DUP_PK", "persons", pid, row, f"Doppelte PersonID '{pid}'.")
            continue
        if not name:
            _log_error(errors, "ERROR", "E_MISSING_REQ", "persons", pid, row, "Pflichtfeld 'Name' fehlt.")
            continue
        if religion and religion not in ALLOWED_RELIGIONS:
            _log_error(
                errors, "ERROR", "E_INVALID_VAL", "persons", pid, row,
                f"Ungültige Religion '{religion}'. Erlaubt: {sorted(ALLOWED_RELIGIONS)}",
            )
            continue

        seen_ids.add(pid)
        valid_rows.append(row)

    valid_df = pd.DataFrame(valid_rows) if valid_rows else pd.DataFrame(columns=df.columns)

    # Fuzzy-Check auf ähnliche Namen (nur Warnung, Datensatz bleibt geladen)
    names = valid_df[["PersonID", "Name", "_source_file", "_source_row"]].to_dict("records")
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            ratio = SequenceMatcher(None, a["Name"].lower(), b["Name"].lower()).ratio()
            if ratio >= 0.85:
                _log_error(
                    errors, "WARNING", "W_FUZZY_DUP", "persons", f"{a['PersonID']}/{b['PersonID']}",
                    pd.Series({"_source_file": b["_source_file"], "_source_row": b["_source_row"]}),
                    f"Mögliche Dublette: '{a['Name']}' vs. '{b['Name']}' (Ähnlichkeit {ratio:.2f}).",
                )

    return valid_df.reset_index(drop=True)


def validate_relationships(df: pd.DataFrame, valid_person_ids: set[str], errors: list[dict]) -> pd.DataFrame:
    valid_rows = []
    seen_ids = set()
    seen_triples = set()

    for _, row in df.iterrows():
        rid = row["RelationID"]
        src = row["SourcePersonID"]
        tgt = row["TargetPersonID"]
        rtype = row["RelationType"]
        cert = row["Certainty"]

        if not rid:
            _log_error(errors, "ERROR", "E_MISSING_PK", "relationships", "", row, "RelationID fehlt.")
            continue
        if rid in seen_ids:
            _log_error(errors, "ERROR", "E_DUP_PK", "relationships", rid, row, f"Doppelte RelationID '{rid}'.")
            continue
        if not rtype:
            _log_error(errors, "ERROR", "E_MISSING_REQ", "relationships", rid, row, "Pflichtfeld 'RelationType' fehlt.")
            continue
        if rtype not in ALLOWED_RELATIONS:
            _log_error(
                errors, "ERROR", "E_INVALID_VAL", "relationships", rid, row,
                f"Ungültiger RelationType '{rtype}'.",
            )
            continue
        if cert not in ALLOWED_CERTAINTY:
            _log_error(
                errors, "ERROR", "E_INVALID_VAL", "relationships", rid, row,
                f"Ungültiger Certainty-Wert '{cert}'. Erlaubt: {sorted(ALLOWED_CERTAINTY)}",
            )
            continue
        if not src or src not in valid_person_ids:
            _log_error(
                errors, "ERROR", "E_INVALID_FK", "relationships", rid, row,
                f"SourcePersonID '{src}' fehlt oder existiert nicht in persons.",
            )
            continue
        if not tgt or tgt not in valid_person_ids:
            _log_error(
                errors, "ERROR", "E_INVALID_FK", "relationships", rid, row,
                f"TargetPersonID '{tgt}' fehlt oder existiert nicht in persons.",
            )
            continue

        triple = (src, tgt, rtype)
        if triple in seen_triples:
            _log_error(
                errors, "ERROR", "E_DUP_REL", "relationships", rid, row,
                f"Doppelte Beziehung: ({src} -> {tgt}, '{rtype}').",
            )
            continue

        seen_ids.add(rid)
        seen_triples.add(triple)
        valid_rows.append(row)

    valid_df = pd.DataFrame(valid_rows) if valid_rows else pd.DataFrame(columns=df.columns)
    return valid_df.reset_index(drop=True)
