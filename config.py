from pathlib import Path

# === Pfade ===
BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"
VALIDATED_DIR = BASE_DIR / "data" / "validated"
REJECTED_DIR = BASE_DIR / "data" / "rejected"

# === Schema-Definitionen (MVP) ===
PERSON_COLUMNS = [
    "PersonID", "Name", "Aliases", "ID_PLRE", "Born", "Died",
    "Birthplace", "Religion", "Major_Works", "Philosophy", "Notes",
]

RELATIONSHIP_COLUMNS = [
    "RelationID", "SourcePersonID", "TargetPersonID",
    "RelationType", "Certainty", "Source_Ref", "Notes",
]

# === Erlaubte Werte (nach Normalisierung) ===
ALLOWED_RELIGIONS = {"Pagan", "Christian", "Hybrid", "Jew"}

ALLOWED_CERTAINTY = {"Confirmed", "Probable", "Uncertain"}

ALLOWED_RELATIONS = {
    "teacher of",
    "influenced",
    "colleague of",
    "friend of",
    "supporter of",
    "opponent of",
    "successor of",
    "blood relative of",
    "married to",
    "son of",
    "historian of",
    "biographer of",
    "advocate for",
    "possible identical with",
}

# === Normalisierungs-Mappings (bekannte Tippfehler / Varianten) ===
RELIGION_NORMALIZATION = {
    "pagan": "Pagan",
    "christian": "Christian",
    "chrstian": "Christian",
    "hybrid": "Hybrid",
    "jew": "Jew",
}

RELATION_NORMALIZATION = {
    "succesor of": "successor of",
    "supporter": "supporter of",
    "influenced of": "influenced",
    "historian of": "historian of",
    "historian of (opponent in narrative)": "historian of",
    "colleague of, influenced by": "colleague of",
}

PLACEHOLDER_VALUES = {"-", "placeholder", "n/a", "none", "null"}

# === Visualisierungsfarben (aus v2.0 übernommen) ===
RELIGION_COLORS = {
    "Pagan": "#E07A5F",
    "Christian": "#81B29A",
    "Hybrid": "#B0967C",
    "Jew": "#DDA15E",
}

RELATION_COLORS = {
    "teacher of": "#5E4FA2",
    "influenced": "#3288BD",
    "colleague of": "#66C2A5",
    "friend of": "#FFD92F",
    "supporter of": "#E78AC3",
    "opponent of": "#D53E4F",
    "successor of": "#A6D854",
    "blood relative of": "#FC8D62",
}
