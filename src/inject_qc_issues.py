"""
Generates a reproducible 'dirty' copy of MTBLS1 in data/dirty_sample/ with realistic multi-center clinical metadata and analytical QC issues.
Original files in data/raw/ are never modified.
"""

from pathlib import Path
import shutil
import numpy as np
import pandas as pd

from ingest import load_mtbls_study

def inject_issues(
        raw_dir: Path = Path("data/raw"),
        dirty_dir: Path = Path("data/dirty_sample"),
        seed: int = 42,
) -> None:
    """Create a corrupted copy of study for pipeline validation and demos."""
    rng = np.random.default_rng(seed)
    dirty_dir.mkdir(parents=True, exist_ok=True)

    sample_df, assay_df, maf_df, files = load_mtbls_study(raw_dir)

    # Copy investigation file unchanged
    shutil.copy2(files["investigation"], dirty_dir / files["investigation"].name)

    # Work on copies
    s_dirty = sample_df.copy()
    a_dirty = assay_df.copy()
    m_dirty = maf_df.copy()

    # --- A. Fair & Metadata Issues ---
    # 1. Duplicate Sample Name (Findable FAIL)
    dup_id = s_dirty.loc[0, "Sample Name"]
    s_dirty.loc[1, "Sample Name"] = dup_id

    # 2. Missing Ontology Term Acession Numbers (Interoperable FAIL)
    if "Term Accession Number" in s_dirty.columns:
        s_dirty.loc[2:4, "Term Accession Number"] = np.nan

    # 3. Missing Clinical Group Labels (Reusable FAIL)
    factor_col = "Factor Value[Metabolic syndrome]"
    if factor_col in s_dirty.columns:
        s_dirty.loc[5:8, factor_col] = np.nan

    # 4. Cross-Table ID Mismatches (Interoperable FAIL)
    # Drop one sample from assay table and one sample column from MAF
    sample_ids = list(sample_df["Sample Name"].dropna().str.strip())
    dropped_assay_id = sample_ids[10]
    a_dirty = a_dirty[a_dirty["Sample Name"].str.strip() != dropped_assay_id]

    dropped_maf_id = sample_ids[11]
    if dropped_maf_id in m_dirty.columns:
        m_dirty = m_dirty.drop(columns=[dropped_maf_id])

    # --- B. Analytical / Statistical QC Issues (for qc_engine.py) ---
    maf_sample_cols = [c for c in m_dirty.columns if c in set(sample_ids)]

    # 5. High missingness (~50% NaNs) in 5 metabolite features
    for row_idx in range(5):
        na_cols = rng.choice(maf_sample_cols, size=len(maf_sample_cols) // 2, replace=False)
        m_dirty.loc[row_idx, na_cols] = np.nan

    # 6. Simulated batch/instrument drift (10x spike) in 3 outlier samples
    outlier_samples = maf_sample_cols[-3:]
    for col in outlier_samples:
        numeric_vals = pd.to_numeric(m_dirty[col], errors="coerce")
        m_dirty[col] = numeric_vals * 10.0

    # Save dirty tables
    s_dirty.to_csv(dirty_dir / files["sample"].name, sep="\t", index=False)
    a_dirty.to_csv(dirty_dir / files["assay"].name, sep="\t", index=False)
    m_dirty.to_csv(dirty_dir / files["maf"].name, sep="\t", index=False)

    print(f"=== Dirty Dataset Created in {dirty_dir} ===")
    print(f"  - Injected 1 duplicate Sample Name: {dup_id}")
    print("  - Cleared 3 Term Accession Number entries")
    print(f"  - Cleared 4 clinical labels in '{factor_col}'")
    print(f"  - Dropped 1 sample from assay table: {dropped_assay_id}")
    print(f"  - Dropped 1 sample column from MAF: {dropped_maf_id}")
    print("  - Injected ~50% missingness into 5 metabolite features")
    print(f"  - Injected 10x intensity drift into 3 outlier samples: {outlier_samples}")

if __name__ == "__main__":
    inject_issues()
