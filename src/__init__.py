"""
AutoClean-CSV
=============
A modular, production-ready CSV data cleaning and profiling toolkit.

Modules
-------
profiler  : CSVProfiler -- snapshot capture and audit-report generation.
cleaner   : CSVCleaner  -- imputation, outlier removal, duplicate handling.
"""

from .profiler import CSVProfiler, DatasetSnapshot
from .cleaner import CSVCleaner

__all__ = ["CSVProfiler", "DatasetSnapshot", "CSVCleaner"]
__version__ = "1.0.0"
