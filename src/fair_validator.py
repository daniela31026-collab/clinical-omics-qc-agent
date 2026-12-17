"""
FAIR & GxP-style metadata validation module for MetaboLights (ISA-Tab) studies.
Returns a structured validation report suitable for downstream JSON export and AI triage.
"""

from pathlib import Path
from typing import Any, Dict, List
import json
import pandas as pd

from ingest import load_mtbls_study

def validate_fair_metadata(
    sample_df: pd.DataFrame,
    assay_df: pd.DataFrame,
    maf_df: pd.DataFrame,
) -> Dict[str, Any]:
    """Run deterministic FAIR compliance and cross-table integrity checks."""
    checks: List[Dict[str, Any]] = []

    # 1. Unique & non-null Sample Names (Findable)
    if "Sample Name" not in sample_df.columns:
        checks.append({
            "check": "unique_sample_ids",
            "fair_principle": "Findable",
            "status": "FAIL",
            "details": "Required column 'Sample Name' is missing from sample metadata.",
        })
        sample_ids = set()
    else:
        raw_ids = sample_df["Sample Name"].dropna().str.strip()
        n_missing = int(sample_df["Sample Name"].isna().sum())
        n_dupes = int(raw_ids.duplicated().sum())
        sample_ids = set(raw_ids)
        status = "PASS" if (n_missing == 0 and n_dupes == 0) else "FAIL"
        checks.append({
            "check": "unique_sample_ids",
            "fair_principle": "Findable",
            "status": status,
            "details": f"Missing IDs: {n_missing}, Duplicate IDs: {n_dupes}, Unique IDs: {len(sample_ids)}.",    
        })

    #2. Required Ontology / Characteristics Fields (Interoperable)
    required_cols = [
        "Characteristics[Organism]",
        "Term Source REF",
        "Term Accession Number",
        "Characteristics[Organism part]",
    ]
    missing_cols = [c for c in required_cols if c not in sample_df.columns]
    empty_counts = {
        c: int(sample_df[c].isna().sum() + (sample_df[c].astype(str).str.strip() == "").sum())
        for c in required_cols
        if c in sample_df.columns
    }
    total_empty = sum(empty_counts.values())
    status = "PASS" if (not missing_cols and total_empty == 0) else "FAIL"
    checks.append({
        "check": "ontology_completeness",
        "fair_principle": "Interoperable",
        "status": status,
        "details": {
            "missing_columns": missing_cols,
            "empty_cell_counts": empty_counts,
        },
    })

    # 3. Experimental Factor / Clinical Group Labels (Reusable)
    factor_cols = [c for c in sample_df.columns if c.startswith("Factor Value[")]
    if not factor_cols:
        checks.append({
            "check": "clinical_factor_labels",
            "fair_principle": "Reusable",
            "status": "FAIL",
            "details": "No 'Factor Value[...]' column found in sample metadata.",
        })
    else:
        factor_missing = {c: int(sample_df[c].isna().sum()) for c in factor_cols}
        status = "PASS" if sum(factor_missing.values()) == 0 else "FAIL"
        checks.append({
            "check": "clinical_factor_labels",
            "fair_principle": "Reusable",
            "status": status,
            "details": {"factor_columns": factor_cols, "missing_values": factor_missing},
        })

    # 4. Cross-Table Sample ID Alignment (Integrity)
    assay_ids = set(assay_df["Sample Name"].dropna().str.strip()) if "Sample Name" in assay_df.columns else set()
    maf_cols  = set(maf_df.columns.str.strip())

    missing_in_assay = sorted(sample_ids - assay_ids)
    missing_in_maf = sorted(sample_ids - maf_cols)
    orphan_in_assay = sorted(assay_ids - sample_ids)

    status = "PASS" if (not missing_in_assay and not missing_in_maf and not orphan_in_assay) else "FAIL"
    checks.append({
        "check": "cross_table_id_alignment",
        "fair_principle": "Interoperable",
        "status": status,
        "details": {
            "missing_in_assay_count": len(missing_in_assay),
            "missing_in_maf_count": len(missing_in_maf),
            "orphan_in_assay_count": len(orphan_in_assay),
            "missing_in_assay_examples": missing_in_assay[:5],
            "missing_in_maf_examples": missing_in_maf[:5],
        },
    })

    # 5. Metabolite Annotation Coverage (Reusable)
    n_features = len(maf_df)
    has_db_id = int(maf_df["database_identifier"].notna().sum()) if "database_identifier" in maf_df.columns else 0
    has_name = int(maf_df["metabolite_identification"].notna().sum()) if "metabolite_identification" in maf_df.columns else 0
    pct_annotated = round((has_name / n_features) * 100, 1) if n_features > 0 else 0
    status = "PASS" if pct_annotated >= 80.0 else "WARN"
    checks.append({
        "check": "metabolite_annotation_coverage",
        "fair_principle": "Reusable",
        "status": status,
        "details": {
            "total_features": n_features,
            "with_database_id": has_name,
            "with_metabolite_name": has_name,
            "pct_named": pct_annotated,
        },
    })

    # Overall summary
    n_fail = sum(1 for c in checks if c["status"] == "FAIL")
    n_warn = sum(1 for c in checks if c["status"] == "WARN")
    overall = "FAIL" if n_fail > 0 else ("WARN" if n_warn > 0 else "PASS")

    return {
        "overall_fair_status": overall,
        "n_checks": len(checks),
        "n_failed": n_fail,
        "n_warnings": n_warn,
        "checks": checks,
    }

if __name__ == "__main__":
    sample_df, assay_df, maf_df, _ = load_mtbls_study(Path("data/raw"))
    report = validate_fair_metadata(sample_df, assay_df, maf_df)
    print(json.dumps(report, indent=2))