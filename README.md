# Ancient Scholars Network (MVP)

A relational prosopographical research platform for capturing, validating, and interactively visualizing ancient scholar networks (focusing on Origen of Alexandria, alongside Hypatia, Sosipatra, and Olympiodorus the Younger). Originally completed in **2025** as an international university group project between the **University of Zurich (UZH)** and the **Universidad Complutense de Madrid**, this repository is a **2026 portfolio replication** built as a clean Streamlit MVP.

## Features (MVP)
- **Relational Data Model:** Separate tables for `persons` (unique `PersonID`) and `relationships` (unique `RelationID` with foreign keys).
- **Fault-Tolerant ETL & Validation Pipeline:** Automated text normalization, duplicate detection, and foreign key checks with a traceable `error_log.csv`.
- **Unified Streamlit Dashboard:** Overview KPIs, interactive network graph (PyVis/NetworkX), Entity Explorer with detail views, Data Entry forms, and a Data Quality monitor.

## Quickstart
```bash
python -m pip install -r requirements.txt
python -m src.pipeline
python -m streamlit run app.py
```

## Project Structure
- `app.py` – Streamlit dashboard
- `config.py` – Schema definitions, normalization rules, and color mappings
- `src/` – `data_loader.py`, `validation.py`, `pipeline.py`
- `data/raw/` – Input files (`.csv` / `.xlsx`)
- `data/validated/` – Cleaned dataset used by the dashboard
- `data/rejected/` – Validation error and warning log (`error_log.csv`)

## Project Background
This project was originally completed in **2025** as part of a 6-person international university group project between the **University of Zurich (UZH)** and the **Universidad Complutense de Madrid** for the module *[Wissenträger und Bildungsnetzwerke in der Antike und im Frühen Mittelalter (06SE600-035a)](https://studentservices.uzh.ch/uzh/anonym/vvz/?sap-language=DE&sap-ui-language=DE#/details/2024/004/E/51259331)*. While the module required gathering prosopographical data, creating individual entries in *Geovistory*, and visualizing a combined network of ancient scholars (my focus: **Origen of Alexandria**; teammates: **Hypatia**, **Sosipatra**, and **Olympiodorus the Younger**), a custom software solution was not required.

Because collaborating remotely via Zoom across Zurich and Madrid using hand-drawn sketches proved inefficient—every new data point required redrawing the entire network—I took the initiative to build a digital **Python dashboard and relational data model**. This allowed the team to maintain a single shared dataset while enabling each member to adjust the visual layout independently.

This repository is a **2026 portfolio replication** of that original 2025 work, reproducing its relational data model, fault-tolerant validation pipeline, and interactive dashboard in a clean Streamlit MVP.