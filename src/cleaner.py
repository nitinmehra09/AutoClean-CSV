"""
src/cleaner.py
--------------
Provides the CSVCleaner class -- the main OOP entry-point for the pipeline.

Cleaning steps (executed in order by .run()):
  1. Imputation   -- numeric nulls -> mean; object/categorical nulls -> mode.
  2. Outlier removal -- 3-sigma rule per numeric column.
  3. Duplicate removal -- exact duplicate rows dropped (keep first).
"""

from __future__ import annotations

import logging
from typing import Optional

import numpy as np
import pandas as pd

from .profiler import CSVProfiler

logger = logging.getLogger(__name__)


class CSVCleaner:
    """
    Automated data-cleaning pipeline for pandas DataFrames.

    The cleaner embeds a :class:`~src.profiler.CSVProfiler` to capture
    BEFORE / AFTER snapshots and produce a full audit report.

    Parameters
    ----------
    sigma_threshold : float
        Number of standard deviations that defines the outlier boundary.
        Defaults to ``3.0`` (classic 3-sigma rule).

    Examples
    --------
    >>> from src.cleaner import CSVCleaner
    >>> cleaner = CSVCleaner()
    >>> cleaner.load(messy_df)
    >>> clean_df = cleaner.run()
    >>> print(cleaner.profiler.generate_report())
    """

    def __init__(self, sigma_threshold: float = 3.0) -> None:
        self.sigma_threshold: float = sigma_threshold
        self.profiler: CSVProfiler = CSVProfiler()
        self._df: Optional[pd.DataFrame] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def load(self, df: pd.DataFrame) -> "CSVCleaner":
        """
        Ingest a DataFrame and capture the initial ``BEFORE`` snapshot.

        A deep copy is stored so the caller's original is never mutated.

        Parameters
        ----------
        df : pd.DataFrame
        Returns
        -------
        CSVCleaner  (self -- supports method chaining)
        Raises
        ------
        TypeError   if *df* is not a DataFrame.
        ValueError  if *df* is completely empty.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected pd.DataFrame, got {type(df).__name__!r}.")
        if df.empty and df.columns.empty:
            raise ValueError("Cannot load a completely empty DataFrame.")

        self.profiler.clear()
        self._df = df.copy(deep=True)
        self.profiler.capture(self._df, label="BEFORE")
        logger.info("Loaded: %d rows x %d columns.", *self._df.shape)
        return self

    def run(self) -> pd.DataFrame:
        """
        Execute the full cleaning pipeline and return the cleaned DataFrame.

        Steps: impute -> remove outliers -> drop duplicates -> capture AFTER.

        Returns
        -------
        pd.DataFrame  (deep copy of the cleaned internal frame)
        Raises
        ------
        RuntimeError  if :meth:`load` has not been called.
        """
        if self._df is None:
            raise RuntimeError("Call .load(df) before .run().")

        logger.info("Pipeline started ...")
        self._impute_nulls()
        self._remove_outliers()
        self._drop_duplicates()

        self.profiler.capture(self._df, label="AFTER")
        logger.info("Done. Final shape: %d rows x %d columns.", *self._df.shape)
        return self._df.copy(deep=True)

    # ------------------------------------------------------------------
    # Pipeline steps
    # ------------------------------------------------------------------

    def _impute_nulls(self) -> None:
        """
        Fill missing values column-by-column.

        - Numeric  -> column mean (skipped with warning if entirely null).
        - Object   -> first mode  (skipped with warning if entirely null).
        """
        assert self._df is not None

        for col in self._df.columns:
            null_count = int(self._df[col].isnull().sum())
            if null_count == 0:
                continue

            series = self._df[col]

            if pd.api.types.is_numeric_dtype(series):
                if series.notna().any():
                    fill_val = series.mean()
                    self._df[col] = series.fillna(fill_val)
                    logger.debug(
                        "Imputed %d null(s) in %r with mean=%.4f.",
                        null_count, col, fill_val,
                    )
                else:
                    logger.warning("Column %r is entirely null (numeric). Skipped.", col)
            else:
                modes = series.mode(dropna=True)
                if not modes.empty:
                    fill_val = modes.iloc[0]
                    self._df[col] = series.fillna(fill_val)
                    logger.debug(
                        "Imputed %d null(s) in %r with mode=%r.",
                        null_count, col, fill_val,
                    )
                else:
                    logger.warning("Column %r is entirely null (categorical). Skipped.", col)

    def _remove_outliers(self) -> None:
        """
        Drop rows that breach the +/-sigma_thresholdxsigma boundary in any
        numeric column.  Zero-variance columns are skipped.
        """
        assert self._df is not None

        numeric_cols = self._df.select_dtypes(include="number").columns.tolist()
        if not numeric_cols:
            logger.info("No numeric columns -- outlier step skipped.")
            return

        rows_before = len(self._df)
        keep_mask = pd.Series(True, index=self._df.index)

        for col in numeric_cols:
            series = self._df[col]
            std = series.std()
            if std == 0 or np.isnan(std):
                logger.debug("Column %r: zero/NaN std -- skipped.", col)
                continue

            mean  = series.mean()
            lower = mean - self.sigma_threshold * std
            upper = mean + self.sigma_threshold * std
            col_mask = series.between(lower, upper)

            n_out = int((~col_mask).sum())
            if n_out:
                logger.debug(
                    "Column %r: %d outlier(s) outside [%.3f, %.3f].",
                    col, n_out, lower, upper,
                )
            keep_mask &= col_mask

        self._df = self._df[keep_mask].reset_index(drop=True)
        logger.info("Outlier removal: %d row(s) dropped.", rows_before - len(self._df))

    def _drop_duplicates(self) -> None:
        """Remove exact duplicate rows, keeping the first occurrence."""
        assert self._df is not None

        before = len(self._df)
        self._df = self._df.drop_duplicates().reset_index(drop=True)
        logger.info("Duplicate removal: %d row(s) dropped.", before - len(self._df))
