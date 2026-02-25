# AGENTS Guide

This document defines how coding agents should operate in this repository.

## Project Snapshot

CodeCat is a streaming-first Python application that exports selected files from a local folder or GitHub repository into a single Markdown output.

Core goals:
- Keep memory usage low (no full repo/file buffering)
- Support CLI and TUI workflows
- Keep business logic in core modules, isolated from interface layers
- Keep docs/specs aligned with the implemented architecture

## Runtime and Dependencies

- Python: `>=3.13`
- Package/environment manager: `uv` (required)
- Do not use `pip` commands in this repository.
- Main dependencies:
  - `pathspec` (parse `.gitignore`)
  - `pydantic`, `pydantic-settings` (configuration)
  - `tiktoken` (token counting)
  - `textual` (TUI)
  - `typer` (CLI)
- Dev dependencies:
  - `pytest`, `pytest-asyncio`
  - `ruff`
  - `taskipy`

## Intended Architecture

Current package layout:

```text
codecat/
├── src/
│   ├── core/
│   │   ├── contracts.py
│   │   ├── types.py
│   │   ├── path_selection.py
│   │   ├── ignore.py
│   │   ├── tokenizer.py
│   │   ├── utils.py
│   │   ├── engine.py
│   │   └── config.py
│   ├── providers/
│   │   ├── local.py
│   │   └── github.py
│   ├── formatters/
│   │   └── markdown.py
│   ├── cli/
│   │   └── app.py
│   └── tui/
│       ├── app.py
│       ├── state.py
│       ├── screens/
│       ├── services/
│       └── widgets/
└── tests/
```

Layer boundaries:
- `src/core/`: pure logic and contracts, no Textual/Typer imports
- `src/providers/`: source resolution only (local/GitHub)
- `src/formatters/`: output formatting only
- `src/cli/`: Typer-only interface concerns
- `src/tui/`: Textual-only interface concerns
- Providers/formatters are injected into engine contracts

Configuration notes:
- `Config` is loaded via `pydantic-settings` in `src/core/config.py`
- tokenizer cache default is `~/.codecat/tiktoken`
- `TIKTOKEN_CACHE_DIR` overrides the default cache path when provided

## Python Conventions

- Follow PEP 8 and keep lines within Ruff limit (`120`).
- Prefer explicit, descriptive names (avoid one-letter names).
- Keep functions focused and side effects localized.
- Use dataclasses for plain domain objects.
- Use ABCs only where multiple implementations/test injection are expected.
- Add type hints for public APIs and non-trivial internals.
- Raise clear exceptions at boundaries; skip recoverable file-level errors with logging where applicable.

## Formatting, Linting, and Tests

Environment setup:

```bash
uv sync
```

Task runner commands:

```bash
uv run task lint
uv run task format
uv run task test
uv run task typecheck
```

Direct commands:

```bash
uv run ruff check
uv run ruff check --fix
uv run ruff format
uv run pytest -svv
```

Pytest notes:
- `pythonpath = "."`
- `asyncio_mode = "auto"`
- warnings plugin disabled via `-p no:warnings`

## Testing Expectations

- Prefer integration tests for the end-to-end pipeline.
- Use `tmp_path` fixtures for realistic filesystem scenarios.
- Cover: ignore rules, selection expansion, size limits, binary skip behavior, and generation flow.
- Add unit tests only for isolated logic with meaningful branching.

## Agent Workflow

When making changes:
1. Keep scope focused on the user request.
2. Preserve architecture boundaries (do not leak UI concerns into core).
3. Update tests/docs when behavior changes.
4. Before handoff, always run and pass validation commands for implementation tasks:
   - `uv run task test`
   - `uv run task lint`
   - `uv run task typecheck`

Avoid:
- Large refactors unrelated to the requested task
- Introducing new dependencies without clear need
- Silent behavior changes without corresponding test updates
- Using `pip`; always use `uv` for dependency and command execution
