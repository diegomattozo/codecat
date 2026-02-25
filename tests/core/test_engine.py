from pathlib import Path
from typing import Any

import pytest

from core.contracts import Provider
from core.engine import Engine, EngineCancelledError
from formatters.markdown import MarkdownFormatter
from providers.local import LocalProvider


class StubProvider(Provider):
    def __init__(self, root_path: Path) -> None:
        self.root_path = root_path
        self.resolve_calls = 0
        self.cleanup_calls = 0

    def resolve(self) -> str:
        self.resolve_calls += 1
        return str(self.root_path)

    def cleanup(self) -> None:
        self.cleanup_calls += 1


def test_engine_load_exposes_children_and_selection_helpers(tmp_path: Path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("print('ok')\n")
    (tmp_path / "README.md").write_text("# hello\n")

    provider = StubProvider(tmp_path)
    formatter = MarkdownFormatter()
    engine = Engine(provider=provider, formatter=formatter, model="gpt-4", max_file_size_bytes=1024 * 1024)

    engine.load()

    children = engine.list_children(path=".")
    assert [entry.name for entry in children] == ["src", "README.md"]

    assert engine.is_empty() is True
    engine.add("src")
    assert engine.contains("src") is True
    assert engine.get_paths() == ("src",)
    engine.toggle("src")
    assert engine.is_empty() is True

    engine.cleanup()
    assert provider.resolve_calls == 1
    assert provider.cleanup_calls == 1

    with pytest.raises(RuntimeError):
        engine.list_children(path=".")


def test_engine_generate_writes_output_and_returns_aggregate_counts(tmp_path: Path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "a.py").write_text("print('a')\n")
    (tmp_path / "pkg" / "b.py").write_text("print('b')\n")

    provider = StubProvider(tmp_path)
    formatter = MarkdownFormatter()
    engine = Engine(provider=provider, formatter=formatter, model="gpt-4", max_file_size_bytes=1024 * 1024)
    engine.load()
    engine.add("pkg")

    output_path = tmp_path / "out.md"
    result = engine.generate(output_path=str(output_path))

    assert result.output_path == str(output_path)
    assert result.file_count == 2  # noqa: PLR2004
    assert result.total_token_count > 0

    output = output_path.read_text(encoding="utf-8")
    assert "## Files" in output
    assert "### `pkg/a.py`" in output
    assert "### `pkg/b.py`" in output


def test_engine_generate_calls_progress_callback_for_each_processed_file(tmp_path: Path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "a.py").write_text("print('a')\n")
    (tmp_path / "pkg" / "b.py").write_text("print('b')\n")

    provider = StubProvider(tmp_path)
    formatter = MarkdownFormatter()
    engine = Engine(provider=provider, formatter=formatter, model="gpt-4", max_file_size_bytes=1024 * 1024)
    engine.load()
    engine.add("pkg")

    progress_calls: list[Any] = []

    def on_progress(*args: object, **kwargs: object) -> None:
        progress_calls.append((args, kwargs))

    engine.generate(output_path=str(tmp_path / "out.md"), progress_callback=on_progress)

    assert len(progress_calls) == 2  # noqa: PLR2004


def test_engine_generate_cancellation_raises_and_keeps_partial_output(tmp_path: Path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "a.py").write_text("print('a')\n")
    (tmp_path / "pkg" / "b.py").write_text("print('b')\n")

    provider = StubProvider(tmp_path)
    formatter = MarkdownFormatter()
    engine = Engine(provider=provider, formatter=formatter, model="gpt-4", max_file_size_bytes=1024 * 1024)
    engine.load()
    engine.add("pkg")

    output_path = tmp_path / "out.md"

    cancel_checks = 0

    def should_cancel() -> bool:
        nonlocal cancel_checks
        cancel_checks += 1
        return cancel_checks >= 2  # noqa: PLR2004

    with pytest.raises(EngineCancelledError):
        engine.generate(output_path=str(output_path), should_cancel=should_cancel)

    assert output_path.exists() is True
    assert output_path.read_text(encoding="utf-8")


def test_engine_load_with_local_provider_resolves_non_normalized_path(tmp_path: Path):
    workspace = tmp_path / "workspace"
    project = workspace / "project"
    project.mkdir(parents=True)
    (project / "main.py").write_text("print('ok')\n")

    provider = LocalProvider(str(workspace / ".." / "workspace" / "project"))
    engine = Engine(provider=provider, formatter=MarkdownFormatter(), model="gpt-4", max_file_size_bytes=1024 * 1024)
    engine.load()

    children = engine.list_children(path=".")
    assert [entry.relative_path for entry in children] == ["main.py"]
