# Clinical Omics QC & FAIR-Validation Pipeline + AI Triage Agent

An automated, modular Python pipeline for quality control (QC), cross-table ID harmonization, and FAIR metadata validation of clinical metabolomics datasets (built on EMBL-EBI MetaboLights **MTBLS1**), extended with a guarded AI triage agent for stakeholder-ready QC reporting.

## Architecture & Development Roadmap
- [x] **Module 1 — Ingestion (`src/ingest.py`):** Automated discovery and loading of ISA-Tab metadata (`i_*.txt`, `s_*.txt`, `a_*.txt`) and Metabolite Assignment Files (`m_*_maf.tsv`), with cross-table sample ID alignment.
- [x] **Module 2 — FAIR Validator (`src/fair_validator.py`):** Deterministic checks for ontology completeness, unique IDs, clinical factor labels, and annotation coverage.
- [ ] **Module 3 — Statistical QC & Plots (`src/qc_engine.py`, `src/visualizer.py`):** Missingness filtering, PCA/IQR outlier detection, batch-drift metrics, and `pytest` unit test suite.
- [ ] **Module 4 — Agentic AI Triage (`src/triage_agent.py`):** Tool-calling LLM assistant that consumes `qc_summary.json` and drafts a decision-ready Markdown QC report with strict no-hallucination guardrails.

## Quickstart
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src/ingest.py
