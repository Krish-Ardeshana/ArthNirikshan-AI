"""Export a real 220-feature sample record from test_final.parquet to JSON for testing."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def export_sample(row_index: int = 0) -> Path:
    test_path = REPO_ROOT / "ml-project" / "data" / "processed" / "test_final.parquet"
    feat_path = REPO_ROOT / "ml-project" / "models" / "best_model" / "feature_names.json"
    out_path = REPO_ROOT / "ml-project" / "reports" / "sample_220_features.json"

    features = json.loads(feat_path.read_text(encoding="utf-8"))["input_features"]
    df = pd.read_parquet(test_path, engine="pyarrow")
    row = df.iloc[row_index][features]

    clean_dict = {}
    for k, v in row.items():
        if pd.isna(v):
            clean_dict[k] = None
        elif isinstance(v, (np.integer,)):
            clean_dict[k] = int(v)
        elif isinstance(v, (np.floating,)):
            clean_dict[k] = round(float(v), 6)
        else:
            clean_dict[k] = str(v)

    out_path.write_text(json.dumps(clean_dict, indent=2), encoding="utf-8")
    print(f"Exported {len(clean_dict)} features (row {row_index}) to {out_path}")
    return out_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--row", type=int, default=0)
    args = parser.parse_args()
    export_sample(args.row)
