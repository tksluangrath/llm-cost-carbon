# llm-cost-carbon

An MCP server that tells you what LLM calls cost in dollars. It can read your actual usage through the [ccusage](https://github.com/ccusage/ccusage) CLI, or estimate cost from token counts you give it.

It runs as a local Python process over stdio. There is no proxy, no cloud service, and no paid API.

The name says "carbon", but this version only does cost. See [Why no carbon](#why-no-carbon).

## Tools

- `list_models`: the models it knows, with price, source, and the date the price was checked.
- `estimate`: cost for one model. Pass `host` (`claude`, `codex`, `opencode`, `pi`, or `amp`) to use your ccusage data, or pass `input_tokens` and `output_tokens` to estimate. `window` can be `today`, `all`, or a date like `2026-07-29`.
- `compare`: cost of the same token counts across several models, cheapest first.
- `ledger_summary`: total spend so far. `scope` is `session` or `project`.
- `export_ledger`: raw ledger rows as `json` or `csv`, with optional `since` and `until`.

Each result says whether the cost was `captured` (from ccusage) or `estimated`. Prices older than 90 days are marked `stale`.

## Requirements

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/)
- `npx`, only if you use `host` (ccusage runs through `npx`)

## Setup

```bash
uv sync --extra dev
```

Quick check:

```bash
uv run python -c "
from llm_cost_carbon.server import estimate
print(estimate(model='llama-3.1-8b', input_tokens=1000, output_tokens=1000))
"
```

## Use it from Claude Code

```bash
claude mcp add llm-cost-carbon -e PYTHONPATH=/path/to/llm-cost-carbon/src -- /path/to/llm-cost-carbon/.venv/bin/python3 -m llm_cost_carbon.server
```

Replace `/path/to/llm-cost-carbon` with the full path to your clone.

This calls the venv's Python directly instead of `uv run`. On macOS, uv's editable-install `.pth` file can be hidden, Python 3.13 skips it, and the server fails to start with "Connection closed".

The repo also has a `/llm-cost` skill in `.claude/skills/llm-cost/` that tells Claude to use these tools for cost questions.

## Tests

```bash
uv run pytest
```

GitHub Actions runs the tests on every push to `main` and every pull request.

Two live checks are in `scripts/`:

- `python scripts/smoke_ccusage.py` runs the pinned ccusage for each source and checks the output shape.
- `scripts/compare_test.sh` asks `claude -p` to call the tools. The server must be registered first.

## Project layout

```
src/llm_cost_carbon/
  server.py        MCP tools
  ledger.py        Local spend ledger
  adapters/        Reads ccusage output
  calc/            Pricing math and constants
  data/models.json Model prices and sources
tests/             pytest tests and ccusage fixtures
scripts/           Live checks
```

## Data and privacy

- Reads only ccusage's local session logs, through the pinned ccusage version.
- Every `estimate` and `compare` call adds one line to `~/.llm-cost-carbon/ledger.jsonl` (folder mode `0700`, file mode `0600`). It stores the model, cost, source, and time. Delete it with `rm -rf ~/.llm-cost-carbon/`.
- The only network call is `npx` looking up ccusage, and only when you pass `host`.
- No telemetry.

## Why no carbon

A carbon estimate needs the model's parameter count. Closed models like Claude and GPT don't publish theirs, and a guessed number would be misleading. So carbon is left out for now.

## License

MIT. ccusage is also MIT.
