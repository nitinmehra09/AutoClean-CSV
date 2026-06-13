# AutoClean-CSV 🧹

A modular, production-ready **Automated CSV Data Cleaner & Profiler** built with Python, Pandas, and NumPy.

---

## Project Structure

```
/AutoClean-CSV
├── data/
│   └── sample_messy.csv      # Sample dataset with nulls, outliers & duplicates
├── src/
│   ├── __init__.py            # Package exports
│   ├── cleaner.py             # Main OOP Class (CSVCleaner)
│   └── profiler.py            # Reporting logic (CSVProfiler)
├── main.py                    # Example usage script
├── requirements.txt           # pandas, numpy
└── README.md                  # This file
```

---

## Features

| Feature | Detail |
|---|---|
| **Null Imputation** | Numeric columns → column mean; Object/Categorical → column mode |
| **Outlier Removal** | 3-sigma (standard deviation) rule via NumPy; rows outside `μ ± 3σ` are dropped |
| **Duplicate Handling** | Exact duplicate rows removed (first occurrence kept) |
| **Audit Report** | Before vs. After snapshot with shape, null counts, duplicate counts, and numeric stats |
| **Edge-case safe** | Entirely-null columns, DataFrames with no numeric data, zero-variance columns |
| **Method chaining** | `cleaner.load(df).run()` |
| **CLI support** | `python main.py --csv path/to/file.csv` |

---

## Quickstart

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the demo (inline messy DataFrame)

```bash
python main.py
```

### 3. Run on your own CSV

```bash
python main.py --csv data/sample_messy.csv
```

---

## Usage as a Library

```python
import pandas as pd
from src.cleaner import CSVCleaner

df = pd.read_csv("data/sample_messy.csv")

cleaner = CSVCleaner(sigma_threshold=3.0)   # default: 3-sigma rule
cleaner.load(df)
clean_df = cleaner.run()

# Print the full before-vs-after audit report
print(cleaner.profiler.generate_report())
```

---

## Architecture

### `src/profiler.py` — Pure statistics, no side effects

- **`DatasetSnapshot`** — a `@dataclass(frozen=True)` immutable value object capturing shape, null counts, duplicate count, and numeric describe stats at a point in time.
- **`CSVProfiler`** — stores an ordered list of snapshots, renders a formatted plain-text audit report. When exactly two snapshots exist, a **Delta** section is auto-appended.

### `src/cleaner.py` — Composition over inheritance

- **`CSVCleaner`** embeds a `CSVProfiler` (has-a, not is-a).
- `load(df)` deep-copies the input so the original DataFrame is **never mutated**.
- `run()` executes: `_impute_nulls()` → `_remove_outliers()` → `_drop_duplicates()`.
- All three steps are protected methods (`_`-prefixed) so they are individually unit-testable.

### `main.py` — End-to-end demo with CLI

- Accepts `--csv PATH` argument or falls back to a built-in messy DataFrame.
- The built-in demo data covers every edge case: numeric nulls, categorical nulls, extreme outliers in multiple columns, exact duplicate rows, and an entirely-null column.

---

## Sample Audit Report Output

```
====================================================================
         CSV DATA CLEANER & PROFILER — AUDIT REPORT
====================================================================

  [BEFORE]
--------------------------------------------------------------------
  Shape                          18 rows × 6 columns
  Duplicate rows                 2
  Total null values              28
  ...

  [AFTER]
--------------------------------------------------------------------
  Shape                          13 rows × 6 columns
  Duplicate rows                 0
  Total null values              13
  ...

  [DELTA — BEFORE → AFTER]
--------------------------------------------------------------------
  Rows changed                   -5 rows
  Nulls resolved                 28 → 13 (-15)
  Duplicates resolved            2 → 0 (-2)
====================================================================
```

---

## Requirements

- Python ≥ 3.10
- pandas ≥ 2.0.0
- numpy ≥ 1.24.0
