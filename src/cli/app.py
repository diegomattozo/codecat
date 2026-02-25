import re

import typer

from core.config import Config
from core.engine import Engine, EngineCancelledError
from core.types import FileEntry
from formatters.markdown import MarkdownFormatter
from providers.github import GitHubProvider
from providers.local import LocalProvider

GITHUB_RE = re.compile(r"^(https://github\.com/|git@github\.com:)")

app = typer.Typer(add_completion=False)


@app.command()
def main(  # noqa: PLR0913, PLR0917
    source: str = typer.Argument(..., help="Local path or GitHub URL"),
    paths: list[str] = typer.Argument(default=None, help="Paths to select (default: repo root)"),
    output: str = typer.Option("output.md", "--output", "-o", help="Output file"),
    model: str = typer.Option(None, "--model", "-m", help="Tiktoken model for token counting"),
    branch: str = typer.Option("main", "--branch", "-b", help="Git branch (GitHub only)"),
    max_size: int = typer.Option(None, "--max-size", help="Max file size in MB"),
) -> None:
    config = Config()
    resolved_model = model or config.default_model
    resolved_max_bytes = (max_size or config.max_file_size_mb) * 1024 * 1024

    provider = GitHubProvider(source, branch=branch) if GITHUB_RE.match(source) else LocalProvider(source)

    engine = Engine(
        provider=provider,
        formatter=MarkdownFormatter(),
        model=resolved_model,
        max_file_size_bytes=resolved_max_bytes,
    )

    try:
        engine.load()
    except (ValueError, RuntimeError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1)

    selected = paths or ["."]
    for p in selected:
        engine.add(p)

    def on_progress(file_entry: FileEntry, count: int, tokens: int) -> None:
        typer.echo(f"\r  [{count}] {file_entry.relative_path}", nl=False)

    try:
        result = engine.generate(output_path=output, progress_callback=on_progress)
        typer.echo("")  # newline after progress
        typer.echo(f"✓ {result.file_count} files · {result.total_token_count:,} tokens → {result.output_path}")
    except EngineCancelledError:
        typer.echo("\nCancelled. Partial output may exist.", err=True)
        raise typer.Exit(1)
    except Exception as e:
        typer.echo(f"\nError: {e}", err=True)
        raise typer.Exit(1)
    finally:
        engine.cleanup()
