"""Turns ccusage `daily --json` output into one UsageRecord per (date, model)."""
import json
import subprocess
from dataclasses import dataclass
from datetime import date as _date, timedelta
from functools import partial

from llm_cost_carbon.calc.constants import CCUSAGE_VERSION


class AmbiguousCostAttributionError(ValueError):
    """A day has several models but only a day-level cost, so we refuse to guess a split."""


@dataclass
class UsageRecord:
    model: str
    input_tokens: int
    output_tokens: int
    cache_creation_tokens: int | None  # None = not reported by this source
    cache_read_tokens: int | None      # 0 = reported and genuinely zero
    usd_cost: float
    source: str
    window_start: str  # ISO-8601 UTC, inclusive
    window_end: str    # ISO-8601 UTC, exclusive


def _window(date_str: str) -> tuple[str, str]:
    """[start, end) UTC range for a bare date like "2026-07-29"."""
    d = _date.fromisoformat(date_str)
    return f"{d.isoformat()}T00:00:00Z", f"{(d + timedelta(days=1)).isoformat()}T00:00:00Z"


def parse_claude_daily(data: dict) -> list[UsageRecord]:
    """claude: modelBreakdowns is a list with per-model cost and cache fields."""
    records = []
    for day in data.get("daily", []):
        start, end = _window(day["date"])
        for mb in day["modelBreakdowns"]:
            records.append(UsageRecord(
                model=mb["modelName"],
                input_tokens=mb["inputTokens"],
                output_tokens=mb["outputTokens"],
                cache_creation_tokens=mb["cacheCreationTokens"],
                cache_read_tokens=mb["cacheReadTokens"],
                usd_cost=mb["cost"],
                source="claude",
                window_start=start,
                window_end=end,
            ))
    return records


def _parse_dict_shaped_daily(data: dict, source: str) -> list[UsageRecord]:
    """codex: `models` is a dict and cost is only per day, so multi-model days raise.

    opencode/pi/amp are assumed to share this shape (not yet seen with real data).
    """
    records = []
    for day in data.get("daily", []):
        start, end = _window(day["date"])
        models = day["models"]
        if len(models) > 1:
            raise AmbiguousCostAttributionError(
                f"{source} {day['date']}: {len(models)} models "
                f"({sorted(models)}) but cost is only reported at the day "
                "level -- cannot attribute per-model cost without guessing"
            )
        day_cost = day["costUSD"]
        for model_name, m in models.items():
            records.append(UsageRecord(
                model=model_name,
                input_tokens=m["inputTokens"],
                output_tokens=m["outputTokens"],
                cache_creation_tokens=m.get("cacheCreationTokens"),
                cache_read_tokens=m.get("cacheReadTokens"),
                usd_cost=day_cost,
                source=source,
                window_start=start,
                window_end=end,
            ))
    return records


parse_codex_daily = partial(_parse_dict_shaped_daily, source="codex")
parse_opencode_daily = partial(_parse_dict_shaped_daily, source="opencode")
parse_pi_daily = partial(_parse_dict_shaped_daily, source="pi")
parse_amp_daily = partial(_parse_dict_shaped_daily, source="amp")


def fetch_daily(source: str, version: str = CCUSAGE_VERSION, timeout: int = 60) -> dict:
    """Run pinned `ccusage <source> daily --json`. Errors propagate to the caller."""
    result = subprocess.run(
        ["npx", "--yes", f"ccusage@{version}", source, "daily", "--json"],
        shell=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise subprocess.CalledProcessError(result.returncode, result.args, result.stdout, result.stderr)
    return json.loads(result.stdout)


def _select_window(records: list[UsageRecord], model: str, host: str, window: str) -> UsageRecord:
    """Sum usage for one model in the window. No matches gives a zero-cost record, not None."""
    matches = [r for r in records if r.model == model]
    if window != "all":
        target_date = _date.today().isoformat() if window == "today" else window
        matches = [r for r in matches if r.window_start.startswith(target_date)]

    if not matches:
        today = f"{_date.today().isoformat()}T00:00:00Z"
        return UsageRecord(model=model, input_tokens=0, output_tokens=0,
                            cache_creation_tokens=None, cache_read_tokens=None,
                            usd_cost=0.0, source=host,
                            window_start=today, window_end=today)
    return UsageRecord(
        model=model,
        input_tokens=sum(r.input_tokens for r in matches),
        output_tokens=sum(r.output_tokens for r in matches),
        cache_creation_tokens=None, cache_read_tokens=None,
        usd_cost=sum(r.usd_cost for r in matches),
        source=host,
        window_start=min(r.window_start for r in matches),
        window_end=max(r.window_end for r in matches),
    )
