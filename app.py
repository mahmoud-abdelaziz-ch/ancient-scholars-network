import streamlit as st
import pandas as pd
import networkx as nx
from pyvis.network import Network
import streamlit.components.v1 as components

from config import (
    ALLOWED_CERTAINTY,
    ALLOWED_RELATIONS,
    ALLOWED_RELIGIONS,
    RAW_DIR,
    RELIGION_COLORS,
    RELATION_COLORS,
)
from src.pipeline import run_pipeline

st.set_page_config(
    page_title="Ancient Scholars Network (MVP)",
    layout="wide",
)


def load_data():
    """Führt die fehlertolerante Pipeline aus und gibt das Ergebnis zurück."""
    return run_pipeline(export=True)


def next_id(df: pd.DataFrame, col: str, prefix: str) -> str:
    """Erzeugt die nächste freie ID (z. B. P_078 oder R_135)."""
    nums = []
    for val in df[col].dropna().astype(str):
        parts = val.split("_")
        if len(parts) >= 2 and parts[-1].isdigit():
            nums.append(int(parts[-1]))
    nxt = max(nums, default=0) + 1
    return f"{prefix}_{nxt:03d}"


def build_network_html(
    persons_df: pd.DataFrame,
    rels_df: pd.DataFrame,
    focus_person_id: str | None = None,
    only_neighbors: bool = False,
) -> str:
    """Erzeugt den interaktiven PyVis-Graph als HTML-String."""
    G = nx.DiGraph()

    id_to_name = dict(zip(persons_df["PersonID"], persons_df["Name"]))

    # Wenn Fokus + Nachbarschaft gewählt: Teilgraph bestimmen
    allowed_ids = set(persons_df["PersonID"])
    if focus_person_id and only_neighbors:
        neighbors = {focus_person_id}
        for _, r in rels_df.iterrows():
            if r["SourcePersonID"] == focus_person_id:
                neighbors.add(r["TargetPersonID"])
            elif r["TargetPersonID"] == focus_person_id:
                neighbors.add(r["SourcePersonID"])
        allowed_ids = neighbors

    for _, p in persons_df.iterrows():
        pid = p["PersonID"]
        if pid not in allowed_ids:
            continue
        is_focus = pid == focus_person_id
        title = (
            f"{p['Name']} ({pid})\n"
            f"Born: {p['Born']} | Died: {p['Died']}\n"
            f"Birthplace: {p['Birthplace']}\n"
            f"Religion: {p['Religion']}"
        )
        G.add_node(
            pid,
            label=p["Name"],
            title=title,
            color=RELIGION_COLORS.get(p["Religion"], "#95A5A6"),
            size=40 if is_focus else 22,
            borderWidth=4 if is_focus else 1,
        )

    for _, r in rels_df.iterrows():
        src, tgt = r["SourcePersonID"], r["TargetPersonID"]
        if src in allowed_ids and tgt in allowed_ids:
            rtype = r["RelationType"]
            G.add_edge(
                src,
                tgt,
                title=f"{id_to_name.get(src, src)} --[{rtype}]--> {id_to_name.get(tgt, tgt)} ({r['Certainty']})",
                color=RELATION_COLORS.get(rtype, "#7F8C8D"),
                width=2,
            )

    net = Network(height="600px", width="100%", directed=True, bgcolor="#1e1e1e", font_color="white")
    net.from_nx(G)
    net.set_options("""
    {
      "physics": {
        "enabled": true,
        "barnesHut": { "gravitationalConstant": -4000, "springLength": 140 }
      },
      "interaction": { "dragNodes": true, "zoomView": true, "hover": true }
    }
    """)
    return net.generate_html()


# === Hauptprogramm ===
st.title("Ancient Scholars Network — MVP")
st.caption("Relationale prosopographische Forschungsplattform (Python · Pandas · NetworkX · Streamlit)")

result = load_data()
persons = result.persons_valid
rels = result.relationships_valid
errors = result.errors
m = result.metrics

tab_overview, tab_network, tab_entities, tab_entry, tab_quality = st.tabs([
    "Overview",
    "Network Explorer",
    "Entity Explorer",
    "Data Entry",
    "Data Quality",
])

# --- TAB 1: OVERVIEW ---
with tab_overview:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Gültige Personen", f"{m['persons_valid']} / {m['persons_imported']}")
    c2.metric("Gültige Beziehungen", f"{m['relationships_valid']} / {m['relationships_imported']}")
    c3.metric("Datenqualität", f"{m['valid_rate_pct']}%")
    c4.metric("Fehler / Warnungen", f"{m['error_count']} / {m['warning_count']}")

    col_left, col_right = st.columns(2)
    with col_left:
        st.subheader("Verteilung nach Religion")
        rel_counts = persons["Religion"].replace("", "Unbekannt").value_counts()
        st.bar_chart(rel_counts)
    with col_right:
        st.subheader("Verteilung nach Beziehungstyp")
        type_counts = rels["RelationType"].value_counts()
        st.bar_chart(type_counts)

# --- TAB 2: NETWORK EXPLORER ---
with tab_network:
    f1, f2, f3 = st.columns([2, 2, 1])
    with f1:
        selected_religions = st.multiselect(
            "Religion filtern",
            options=sorted(persons["Religion"].replace("", "Unbekannt").unique()),
            default=sorted(persons["Religion"].replace("", "Unbekannt").unique()),
        )
    with f2:
        selected_reltypes = st.multiselect(
            "Beziehungstyp filtern",
            options=sorted(rels["RelationType"].unique()),
            default=sorted(rels["RelationType"].unique()),
        )
    with f3:
        only_neighbors = st.checkbox("Nur Nachbarschaft", value=False)

    person_options = {"(Keine Fokus-Person)": None}
    for _, p in persons.sort_values("Name").iterrows():
        person_options[f"{p['Name']} ({p['PersonID']})"] = p["PersonID"]

    focus_label = st.selectbox("Fokus-Person hervorheben", options=list(person_options.keys()))
    focus_pid = person_options[focus_label]

    filtered_persons = persons[
        persons["Religion"].replace("", "Unbekannt").isin(selected_religions)
    ]
    valid_ids = set(filtered_persons["PersonID"])
    filtered_rels = rels[
        rels["RelationType"].isin(selected_reltypes)
        & rels["SourcePersonID"].isin(valid_ids)
        & rels["TargetPersonID"].isin(valid_ids)
    ]

    if not filtered_persons.empty:
        html = build_network_html(filtered_persons, filtered_rels, focus_pid, only_neighbors)
        components.html(html, height=620, scrolling=False)
    else:
        st.info("Keine Personen entsprechen den aktuellen Filtern.")

# --- TAB 3: ENTITY EXPLORER ---
with tab_entities:
    search = st.text_input("Person suchen (Name oder ID)")
    view_persons = persons.copy()
    if search:
        s = search.lower()
        view_persons = view_persons[
            view_persons["Name"].str.lower().str.contains(s)
            | view_persons["PersonID"].str.lower().str.contains(s)
        ]

    st.dataframe(view_persons, use_container_width=True, hide_index=True)

    st.subheader("Detailansicht")
    if not view_persons.empty:
        detail_map = {f"{r['Name']} ({r['PersonID']})": r["PersonID"] for _, r in view_persons.iterrows()}
        chosen_label = st.selectbox("Person auswählen", options=list(detail_map.keys()))
        chosen_id = detail_map[chosen_label]
        row = persons[persons["PersonID"] == chosen_id].iloc[0]

        st.markdown(f"**{row['Name']}** (`{row['PersonID']}`)")
        st.write(f"**Born:** {row['Born'] or '—'} | **Died:** {row['Died'] or '—'} | **Birthplace:** {row['Birthplace'] or '—'}")
        st.write(f"**Religion:** {row['Religion'] or '—'} | **ID_PLRE:** {row['ID_PLRE'] or '—'}")
        if row["Major_Works"]:
            st.write(f"**Major Works:** {row['Major_Works']}")
        if row["Philosophy"]:
            st.write(f"**Philosophy:** {row['Philosophy']}")

        id_to_name = dict(zip(persons["PersonID"], persons["Name"]))
        outgoing = rels[rels["SourcePersonID"] == chosen_id].copy()
        incoming = rels[rels["TargetPersonID"] == chosen_id].copy()
        outgoing["TargetName"] = outgoing["TargetPersonID"].map(id_to_name)
        incoming["SourceName"] = incoming["SourcePersonID"].map(id_to_name)

        d1, d2 = st.columns(2)
        with d1:
            st.write(f"**Ausgehende Beziehungen ({len(outgoing)})**")
            st.dataframe(outgoing[["RelationID", "RelationType", "TargetName", "Certainty"]], hide_index=True, use_container_width=True)
        with d2:
            st.write(f"**Eingehende Beziehungen ({len(incoming)})**")
            st.dataframe(incoming[["RelationID", "SourceName", "RelationType", "Certainty"]], hide_index=True, use_container_width=True)

# --- TAB 4: DATA ENTRY ---
with tab_entry:
    st.subheader("Neue Person hinzufügen")
    with st.form("add_person_form"):
        new_name = st.text_input("Name *")
        c_a, c_b, c_c = st.columns(3)
        new_born = c_a.text_input("Born")
        new_died = c_b.text_input("Died")
        new_birthplace = c_c.text_input("Birthplace")
        new_religion = st.selectbox("Religion", options=[""] + sorted(ALLOWED_RELIGIONS))
        new_notes = st.text_input("Notes (optional)")
        submit_person = st.form_submit_button("Person speichern")

        if submit_person:
            if not new_name.strip():
                st.error("Bitte einen Namen eingeben.")
            else:
                raw_p_path = RAW_DIR / "persons.csv"
                raw_p = pd.read_csv(raw_p_path, dtype=str, keep_default_na=False)
                new_id = next_id(raw_p, "PersonID", "P")
                new_row = {
                    "PersonID": new_id,
                    "Name": new_name.strip(),
                    "Aliases": "",
                    "ID_PLRE": "",
                    "Born": new_born.strip(),
                    "Died": new_died.strip(),
                    "Birthplace": new_birthplace.strip(),
                    "Religion": new_religion,
                    "Major_Works": "",
                    "Philosophy": "",
                    "Notes": new_notes.strip(),
                }
                pd.concat([raw_p, pd.DataFrame([new_row])], ignore_index=True).to_csv(
                    raw_p_path, index=False, encoding="utf-8"
                )
                st.success(f"Person '{new_name}' als {new_id} gespeichert! Seite wird aktualisiert.")
                st.rerun()

    st.divider()
    st.subheader("Neue Beziehung hinzufügen")
    with st.form("add_rel_form"):
        name_map = {f"{r['Name']} ({r['PersonID']})": r["PersonID"] for _, r in persons.sort_values("Name").iterrows()}
        r_c1, r_c2 = st.columns(2)
        src_label = r_c1.selectbox("Source Person *", options=list(name_map.keys()))
        tgt_label = r_c2.selectbox("Target Person *", options=list(name_map.keys()))
        r_c3, r_c4 = st.columns(2)
        new_rtype = r_c3.selectbox("RelationType *", options=sorted(ALLOWED_RELATIONS))
        new_cert = r_c4.selectbox("Certainty", options=sorted(ALLOWED_CERTAINTY))
        new_src_ref = st.text_input("Source_Ref (optional)")
        submit_rel = st.form_submit_button("Beziehung speichern")

        if submit_rel:
            raw_r_path = RAW_DIR / "relationships.csv"
            raw_r = pd.read_csv(raw_r_path, dtype=str, keep_default_na=False)
            new_rid = next_id(raw_r, "RelationID", "R")
            new_r_row = {
                "RelationID": new_rid,
                "SourcePersonID": name_map[src_label],
                "TargetPersonID": name_map[tgt_label],
                "RelationType": new_rtype,
                "Certainty": new_cert,
                "Source_Ref": new_src_ref.strip(),
                "Notes": "",
            }
            pd.concat([raw_r, pd.DataFrame([new_r_row])], ignore_index=True).to_csv(
                raw_r_path, index=False, encoding="utf-8"
            )
            st.success(f"Beziehung {new_rid} gespeichert! Seite wird aktualisiert.")
            st.rerun()

# --- TAB 5: DATA QUALITY ---
with tab_quality:
    st.subheader("Validierungs- & Fehlerprotokoll")
    if errors.empty:
        st.success("Keine Fehler oder Warnungen gefunden!")
    else:
        st.dataframe(errors, use_container_width=True, hide_index=True)
        st.download_button(
            "Fehlerprotokoll als CSV herunterladen",
            data=errors.to_csv(index=False).encode("utf-8"),
            file_name="error_log.csv",
            mime="text/csv",
        )
