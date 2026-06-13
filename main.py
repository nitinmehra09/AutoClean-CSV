"""
main.py
-------
End-to-end demonstration of the AutoClean-CSV toolkit.

Usage
-----
Run from the project root:
    python main.py                               # uses built-in demo data
    python main.py --csv data/sample_messy.csv   # loads from CSV file
    python main.py --csv input.csv --out results/clean.csv  # custom output path

The script:
  1. Builds (or loads) a messy DataFrame with nulls, outliers, and duplicates.
  2. Passes it through CSVCleaner.
  3. Saves the cleaned result as a CSV file.
  4. Prints the full before-vs-after audit report.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys

import pandas as pd

# ---------------------------------------------------------------------------
# Project-local import
# ---------------------------------------------------------------------------
try:
    from src.cleaner import CSVCleaner
except ModuleNotFoundError:
    from cleaner import CSVCleaner  # type: ignore

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)-8s | %(message)s",
    stream=sys.stdout,
)


# ---------------------------------------------------------------------------
# Demo DataFrame builder
# ---------------------------------------------------------------------------

def build_messy_dataframe() -> pd.DataFrame:
    """
    Return a representative messy DataFrame with intentional problems:

    * age          -- 2 NaN values; extreme outlier 999
    * salary       -- 3 NaN values; extreme outlier -50000
    * score        -- 1 NaN value;  extreme outlier 1000
    * department   -- 3 NaN values  (categorical)
    * city         -- 1 NaN value   (categorical)
    * ghost_column -- entirely NaN  (edge-case: no valid data at all)
    * rows 17-18   -- exact duplicates of rows 1-2
    """
    NaN = float("nan")

    return pd.DataFrame({
        "age": [
            25, 32, NaN, 41, 28, 35, NaN, 29, 38, 52,
            45, 31, 27, 999, 36, 48,
            25, 32,   # <- duplicates
        ],
        "salary": [
            50_000, 62_000, 75_000, NaN, 48_000,
            NaN, 91_000, 55_000, -50_000, 83_000,
            70_000, NaN, 60_000, 67_000,
            52_000, 88_000,
            50_000, 62_000,   # <- duplicates
        ],
        "score": [
            78, 85, 90, 72, NaN, 88, 95, 81, 76, 1_000,
            84, 79, 92, 86, 73, 91,
            78, 85,   # <- duplicates
        ],
        "department": [
            "Engineering", "Marketing", NaN, "HR", "Engineering",
            "Finance", "Marketing", NaN, "HR", "Engineering",
            NaN, "Finance", "Marketing", "Engineering",
            "HR", "Finance",
            "Engineering", "Marketing",   # <- duplicates
        ],
        "city": [
            "Mumbai", "Delhi", "Mumbai", "Bangalore", "Delhi",
            "Mumbai", NaN, "Hyderabad", "Delhi", "Mumbai",
            "Bangalore", "Mumbai", "Delhi", "Mumbai",
            "Hyderabad", "Bangalore",
            "Mumbai", "Delhi",   # <- duplicates
        ],
        "ghost_column": [NaN] * 18,  # edge-case: entirely null
    })


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(csv_path: str | None = None, output_path: str | None = None) -> None:
    """Run the full cleaning demo pipeline and save the cleaned CSV."""

    banner = "=" * 68
    print(f"\n{banner}")
    print(" AUTOCLEAN-CSV -- END-TO-END DEMO".center(68))
    print(f"{banner}\n")

    # 1. Load data
    if csv_path:
        print(f">> Input  : {csv_path}")
        df = pd.read_csv(csv_path)
    else:
        print(">> Input  : built-in messy DataFrame")
        df = build_messy_dataframe()

    # Resolve output path
    if output_path is None:
        if csv_path:
            base = os.path.splitext(csv_path)[0]
            output_path = f"./output/{base}_cleaned.csv"
        else:
            output_path = "./outputcleaned_output.csv"

    print(f">> Output : {output_path}\n")

    print(f"Raw data ({len(df)} rows x {len(df.columns)} columns) -- first 10 rows:")
    print(df.head(10).to_string())
    print(f"\n   ... {max(0, len(df) - 10)} more row(s) not shown.\n")

    # 2. Initialise and run the cleaner
    cleaner = CSVCleaner(sigma_threshold=3.0)
    cleaner.load(df)
    clean_df = cleaner.run()

    # 3. Save cleaned CSV
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    clean_df.to_csv(output_path, index=False)
    print(f"\n[SAVED] Cleaned CSV -> {os.path.abspath(output_path)}")
    print(f"        {len(clean_df)} rows x {len(clean_df.columns)} columns\n")

    # 4. Show cleaned data preview
    print(">> Cleaned DataFrame preview:")
    print(clean_df.head(10).to_string())
    if len(clean_df) > 10:
        print(f"   ... {len(clean_df) - 10} more row(s) in the saved file.\n")

    # 5. Print audit report
    print("\n")
    print(cleaner.profiler.generate_report())


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="AutoClean-CSV: automated data cleaning and profiling."
    )
    parser.add_argument(
        "--csv",
        metavar="PATH",
        default=None,
        help="Path to input CSV file (default: use built-in demo data).",
    )
    parser.add_argument(
        "--out",
        metavar="PATH",
        default=None,
        help=(
            "Path for the cleaned output CSV "
            "(default: <input>_cleaned.csv, or data/output/cleaned_output.csv for demo)."
        ),
    )
    args = parser.parse_args()
    main(csv_path=args.csv, output_path=args.out)
