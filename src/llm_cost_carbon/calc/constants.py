"""Pinned dependency version and pricing-data freshness threshold."""

CCUSAGE_VERSION = "20.0.19"  # pinned exactly, not @latest

STALENESS_THRESHOLD_DAYS = 90  # older pricing rows are flagged stale: true
