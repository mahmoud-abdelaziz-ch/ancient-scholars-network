from dataclasses import dataclass
from pathlib import Path
import pandas as pd

from config import PERSON_COLUMNS, RAW_DIR, REJECTED_DIR, RELATIONSHIP_COLUMNS, VALIDATED_DIR
from src.data_loader import load_raw_data
from src.validation import (
    normalize_persons,
    normalize_relationships,
    validate_persons,
    validate_relationships,
)


@dataclass
class PipelineResult:
    persons_valid: pd.DataFrame
    relationships_valid: pd.DataFrame
    errors: pd.DataFrame
    metrics: dict


def run_pipeline(
    raw_dir: Path = RAW_DIR,
    validated_dir: Path = VALIDATED_DIR,
    rejected_dir: Path = REJECTED_DIR,
    export: bool = True,
) -> PipelineResult:
    """Führt Extract -> Normalize -> Validate -> Export fehlertolerant aus."""
    errors: list[dict] = []

    raw_persons, raw_rels = load_raw_data(raw_dir)
    norm_persons = normalize_persons(raw_persons)
    norm_rels = normalize_relationships(raw_rels)

    valid_persons = validate_persons(norm_persons, errors)
    valid_person_ids = set(valid_persons["PersonID"])
    valid_rels = validate_relationships(norm_rels, valid_person_ids, errors)

    error_df = (
        pd.DataFrame(errors)
        if errors
        else pd.DataFrame(columns=["Severity", "Code", "Entity", "ID", "File", "Row", "Message"])
    )

    total_imported = len(raw_persons) + len(raw_rels)
    valid_count = len(valid_persons) + len(valid_rels)
    error_count = int((error_df["Severity"] == "ERROR").sum()) if not error_df.empty else 0
    warning_count = int((error_df["Severity"] == "WARNING").sum()) if not error_df.empty else 0

    metrics = {
        "persons_imported": len(raw_persons),
        "persons_valid": len(valid_persons),
        "relationships_imported": len(raw_rels),
        "relationships_valid": len(valid_rels),
        "total_imported": total_imported,
        "valid_count": valid_count,
        "rejected_count": total_imported - valid_count,
        "error_count": error_count,
        "warning_count": warning_count,
        "valid_rate_pct": round((valid_count / total_imported) * 100, 1) if total_imported else 0.0,
    }

    if export:
        validated_dir.mkdir(parents=True, exist_ok=True)
        rejected_dir.mkdir(parents=True, exist_ok=True)

        valid_persons[PERSON_COLUMNS].to_csv(validated_dir / "persons.csv", index=False, encoding="utf-8")
        valid_rels[RELATIONSHIP_COLUMNS].to_csv(validated_dir / "relationships.csv", index=False, encoding="utf-8")
        error_df.to_csv(rejected_dir / "error_log.csv", index=False, encoding="utf-8")

    return PipelineResult(
        persons_valid=valid_persons[PERSON_COLUMNS].copy(),
        relationships_valid=valid_rels[RELATIONSHIP_COLUMNS].copy(),
        errors=error_df,
        metrics=metrics,
    )


if __name__ == "__main__":
    result = run_pipeline()
    m = result.metrics
    print("✔ Pipeline abgeschlossen:")
    print(f"  - Personen:      {m['persons_valid']} / {m['persons_imported']} gültig")
    print(f"  - Beziehungen:   {m['relationships_valid']} / {m['relationships_imported']} gültig")
    print(f"  - Gesamtquote:   {m['valid_rate_pct']}% gültig ({m['rejected_count']} abgelehnt, {m['warning_count']} Warnungen)")
    print(f"  - Export:        data/validated/ & data/rejected/error_log.csv")
