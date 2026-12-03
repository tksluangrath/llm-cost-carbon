#!/usr/bin/env python3
"""Live check: run the pinned ccusage for each source and check the JSON shape.
Zero rows is a pass."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from llm_cost_carbon.adapters.parser import fetch_daily  # noqa: E402
from llm_cost_carbon.calc.constants import CCUSAGE_VERSION  # noqa: E402

SOURCES = ["claude", "codex", "opencode", "pi", "amp"]
EXPECTED_TOP_LEVEL_KEYS = {"daily", "totals"}


def check_source(source: str) -> None:
    data = fetch_daily(source)
    missing = EXPECTED_TOP_LEVEL_KEYS - data.keys()
    if missing:
        raise SystemExit(f"{source}: missing expected top-level keys {missing}, got {list(data.keys())}")
    print(f"{source}: OK ({len(data.get('daily') or [])} day rows)")


def main() -> None:
    for source in SOURCES:
        check_source(source)
    print(f"All {len(SOURCES)} sources OK against ccusage@{CCUSAGE_VERSION}.")


if __name__ == "__main__":
    main()
