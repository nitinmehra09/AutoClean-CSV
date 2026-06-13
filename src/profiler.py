"""
src/profiler.py
---------------
Provides the CSVProfiler class, which captures a statistical snapshot of a
pandas DataFrame and renders a formatted, human-readable audit report.
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass
from typing import Optional

import pandas as pd


# ---------------------------------------------------------------------------
# Data-carrier: one immutable snapshot per profiling pass
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DatasetSnapshot:
    """
    Immutable record of key statistics for a single DataFrame state.

    Attributes
    ----------
    label : str
        Human-readable tag, e.g. ``"BEFORE"`` or ``"AFTER"``.
    shape : tuple[int, int]
        ``(rows, columns)`` of the DataFrame at capture time.
    null_counts : dict[str, int]
        Per-column count of missing values.
    duplicate_count : int
        Number of fully-duplicated rows detected.
    numeric_stats : pd.DataFrame | None
        Output of ``DataFrame.describe()`` restricted to numeric columns,
        or ``None`` when no numeric columns exist.
    """

    label: str
    shape: tuple[int, int]
    null_counts: dict[str, int]
    duplicate_count: int
    numeric_stats: Optional[pd.DataFrame]


# ---------------------------------------------------------------------------
# Profiler
# ---------------------------------------------------------------------------

class CSVProfiler:
    """
    Captures and reports statistical profiles of a pandas DataFrame.

    The profiler stores an ordered sequence of :class:`DatasetSnapshot`
    objects so that callers can record the state of a dataset at multiple
    points (e.g. *before* and *after* cleaning) and render a single
    before-vs-after audit report.

    Examples
    --------
    >>> profiler = CSVProfiler()
    >>> profiler.capture(df, label="BEFORE")
    >>> profiler.capture(df_clean, label="AFTER")
    >>> print(profiler.generate_report())
    """

    _REPORT_WIDTH: int = 68

    def __init__(self) -> None:
        """Initialise an empty profiler with no snapshots."""
        self._snapshots: list[DatasetSnapshot] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def capture(self, df: pd.DataFrame, label: str = "SNAPSHOT") -> DatasetSnapshot:
        """
        Record a statistical snapshot of *df* and append it internally.

        Parameters
        ----------
        df : pd.DataFrame
            The DataFrame to profile.
        label : str
            A short descriptive tag (default ``"SNAPSHOT"``).

        Returns
        -------
        DatasetSnapshot
            The newly created snapshot.
        """
        numeric_cols = df.select_dtypes(include="number")
        numeric_stats: Optional[pd.DataFrame] = (
            numeric_cols.describe() if not numeric_cols.empty else None
        )

        snapshot = DatasetSnapshot(
            label=label,
            shape=df.shape,
            null_counts=df.isnull().sum().to_dict(),
            duplicate_count=int(df.duplicated().sum()),
            numeric_stats=numeric_stats,
        )
        self._snapshots.append(snapshot)
        return snapshot

    @property
    def snapshots(self) -> list[DatasetSnapshot]:
        """Return a shallow copy of all recorded snapshots."""
        return list(self._snapshots)

    def clear(self) -> None:
        """Remove all stored snapshots, resetting the profiler."""
        self._snapshots.clear()

    def generate_report(self) -> str:
        """
        Render all captured snapshots as a formatted plain-text audit report.

        When exactly two snapshots exist an additional *Delta* section is
        appended showing row/column/null/duplicate changes.

        Returns
        -------
        str
            The complete multi-line report string.

        Raises
        ------
        ValueError
            If no snapshots have been captured yet.
        """
        if not self._snapshots:
            raise ValueError(
                "No snapshots captured. Call .capture() at least once."
            )

        lines: list[str] = []
        sep  = "=" * self._REPORT_WIDTH
        thin = "-" * self._REPORT_WIDTH

        lines.append(sep)
        lines.append(" CSV DATA CLEANER & PROFILER -- AUDIT REPORT".center(self._REPORT_WIDTH))
        lines.append(sep)

        for snap in self._snapshots:
            lines += self._render_snapshot(snap, thin)

        if len(self._snapshots) == 2:
            lines += self._render_delta(
                self._snapshots[0], self._snapshots[1], thin
            )

        lines.append(sep)
        lines.append(" END OF REPORT".center(self._REPORT_WIDTH))
        lines.append(sep)

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _render_snapshot(self, snap: DatasetSnapshot, thin: str) -> list[str]:
        """Return formatted lines for a single snapshot section."""
        lines: list[str] = []
        lines.append(f"\n  [{snap.label}]")
        lines.append(thin)

        rows, cols = snap.shape
        lines.append(f"  {'Shape':<30} {rows} rows x {cols} columns")
        lines.append(f"  {'Duplicate rows':<30} {snap.duplicate_count}")

        total_nulls = sum(snap.null_counts.values())
        lines.append(f"  {'Total null values':<30} {total_nulls}")

        null_cols = {c: n for c, n in snap.null_counts.items() if n > 0}
        if null_cols:
            lines.append("\n  Null counts per column:")
            for col, count in null_cols.items():
                lines.append(f"    * {col:<28} {count}")
        else:
            lines.append("  No null values detected.")

        if snap.numeric_stats is not None:
            lines.append("\n  Numeric column summary:")
            lines.append(
                textwrap.indent(snap.numeric_stats.round(3).to_string(), "    ")
            )
        else:
            lines.append("\n  No numeric columns -- skipping numeric summary.")

        lines.append("")
        return lines

    @staticmethod
    def _render_delta(
        before: DatasetSnapshot,
        after: DatasetSnapshot,
        thin: str,
    ) -> list[str]:
        """Return formatted lines for the before-vs-after delta section."""
        lines: list[str] = []
        lines.append(f"\n  [DELTA -- {before.label} -> {after.label}]")
        lines.append(thin)

        def _fmt(n: int) -> str:
            return f"+{n}" if n > 0 else str(n)

        row_diff = after.shape[0] - before.shape[0]
        col_diff = after.shape[1] - before.shape[1]
        null_before = sum(before.null_counts.values())
        null_after  = sum(after.null_counts.values())
        dup_before  = before.duplicate_count
        dup_after   = after.duplicate_count

        lines.append(f"  {'Rows changed':<30} {_fmt(row_diff)} rows")
        lines.append(f"  {'Columns changed':<30} {_fmt(col_diff)} columns")
        lines.append(
            f"  {'Nulls resolved':<30} {null_before} -> {null_after} "
            f"({_fmt(null_after - null_before)})"
        )
        lines.append(
            f"  {'Duplicates resolved':<30} {dup_before} -> {dup_after} "
            f"({_fmt(dup_after - dup_before)})"
        )
        lines.append("")
        return lines
