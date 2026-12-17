""" 
Data ingesting module for MetaboLights (ISA-Tab) clinical metabolomics studies. Loads sample metadata (s_*.txt), assay metadata (a_*.txt), 
and the metabolite assignment/abundace table (m_*_maf.tsv), and checks basic ID alignment.
"""

from pathlib import Path
from typing import Dict, Tuple
import pandas as pd 

def find_study_files(data_dir: Path) -> Dict[str, Path]:
    """Locate the ISA-Tab metadata and MAF files in a study directory."""
    paterns = {
        "investigation": "i_*.txt",
        "sample": "s_*.txt",
        "assay": "a_*.txt",
        "maf": "m_*_maf.tsv",
    }
    found = {}
    for key, pattern in paterns.items():
        matches = list(data_dir.glob(pattern))
        if not matches:
            raise FileNotFoundError(f"Missing required {key} file matching '{pattern}' in {data_dir}")
        found[key] = matches[0]
    return found


def load_mtbls_study(data_dir: str | Path) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, Dict[str, Path]]:
    """
    Load samples metadata, assay metadata, and metabolite abundance table (MAF).
    Returns:
        sample_df: Clinical/sample metadata (s_*.txt)
        assay_df: Assay-level metada (a_*.txt)
        maf_df: Metabolite annotation + sample abundance table (m_*_maf.tsv)
        files: Dictionary of resolved file paths
    """
    data_path = Path(data_dir)
    files = find_study_files(data_path)

    sample_df = pd.read_csv(files["sample"], sep="\t", dtype=str)
    assay_df = pd.read_csv(files["assay"], sep="\t", dtype=str)
    maf_df = pd.read_csv(files["maf"], sep="\t")

    return sample_df, assay_df, maf_df, files

def summarize_ingestion(sample_df: pd.DataFrame, assay_df: pd.DataFrame, maf_df: pd.DataFrame ) -> Dict:
    """Inspect shapes, key_columns, and sample ID overlap across tables."""
    sample_ids = set(sample_df["Sample Name"].dropna().str.strip()) if "Sample Name" in sample_df.columns else set()
    assay_sample_ids = set(assay_df["Sample Name"].dropna().str.strip()) if "Sample Name" in assay_df.columns else set()

    # Sample Columns in MAF are the ones that match Sample Name IDs
    maf_cols = set(maf_df.columns.str.strip())
    matched_in_maf = sample_ids.intersection(maf_cols)

    return {
        "n_samples_metadata": len(sample_df),
        "n_unique_sample_ids": len(sample_ids),
        "n_assay_rows": len(assay_df),
        "n_metabolite_features": len(maf_df),
        "n_maf_total_columns": len(maf_df.columns),
        "n_sample_ids_in_assay": len(sample_ids.intersection(assay_sample_ids)),
        "n_sample_ids_in_maf": len(matched_in_maf),
        "sample_columns_preview": list(sample_df.columns[:8]),
        "maf_annotation_columns_preview": list(maf_df.columns[:8]),
    }


if __name__ == "__main__":
    raw_dir = Path("data/raw")
    sample_df, assay_df, maf_df, files = load_mtbls_study(raw_dir)
    summary = summarize_ingestion(sample_df, assay_df, maf_df)

    print("=== MTBLS1 Ingestion Summary ===")
    for k, v in summary.items():
        print(f" {k}: {v}")