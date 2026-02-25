# CodeCat

CodeCat is a streaming-first tool that exports selected files into one Markdown document.

See CodeCat in action (TUI):

![CodeCat TUI demo](docs/assets/codecat-demo.gif)

It supports:
- Local directories and GitHub repositories
- Interactive selection (TUI) and scriptable usage (CLI)
- Incremental generation and token counting

## Project Structure

```text
codecat/
├── src/
│   ├── cli/
│   │   └── app.py
│   ├── core/
│   │   ├── config.py
│   │   ├── contracts.py
│   │   ├── engine.py
│   │   ├── ignore.py
│   │   ├── path_selection.py
│   │   ├── tokenizer.py
│   │   ├── types.py
│   │   └── utils.py
│   ├── formatters/
│   │   └── markdown.py
│   ├── providers/
│   │   ├── github.py
│   │   └── local.py
│   └── tui/
│       ├── app.py
│       ├── app.tcss
│       ├── state.py
│       ├── screens/
│       ├── services/
│       └── widgets/
├── tests/
│   ├── core/
│   ├── formatters/
│   └── tui/
└── docs/
    ├── assets/
```

## Requirements

- Python 3.13+
- `uv`

## Quick Start

Run the TUI directly from GitHub (no clone required):

```bash
uvx --from git+https://github.com/diegomattozo/codecat.git codecat
```

Install locally for development:

```bash
uv sync
```

Run the TUI from your local checkout:

```bash
uvx --from . codecat
```

### Tokenizer Cache

Note: the first TUI run can be slower because `tiktoken` downloads tokenizer encoding files and warms its local cache.

By default, CodeCat stores that tokenizer cache at `~/.codecat/tiktoken`.

To change it, set `TIKTOKEN_CACHE_DIR` before running CodeCat (this overrides the default):

```bash
export TIKTOKEN_CACHE_DIR="$HOME/.my-custom-cache/tiktoken"
uvx --from . codecat
```

Run the CLI from your local checkout:

```bash
uvx --from . codecat-cli <path-or-url> [paths...] -o output.md
```

## Main Commands

Run lint:

```bash
uv run task lint
```

Run formatter:

```bash
uv run task format
```

Run tests:

```bash
uv run task test
```

Direct equivalents:

```bash
uv run ruff check
uv run ruff format
uv run pytest -svv
```
