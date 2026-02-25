from pathlib import Path

from core.types import FileEntry
from formatters.markdown import MarkdownFormatter


def collect(formatter: MarkdownFormatter, root_path: Path, files: list[FileEntry]) -> str:
    return "".join(formatter.stream(root_path, iter(files)))


def test_markdown_formatter_renders_file_with_code_fence(tmp_path: Path):
    (tmp_path / "main.py").write_text("print('hello')\n")

    files = [FileEntry(relative_path="main.py", size_bytes=15, token_count=4)]
    formatter = MarkdownFormatter()
    output = collect(formatter, tmp_path, files)

    assert "## Files" in output
    assert "### `main.py`" in output
    assert "```python" in output
    assert "print('hello')" in output


def test_markdown_formatter_renders_multiple_files_in_order(tmp_path: Path):
    (tmp_path / "README.md").write_text("# Hello\n")
    (tmp_path / "app.py").write_text("x = 1\n")

    files = [
        FileEntry(relative_path="README.md", size_bytes=8, token_count=3),
        FileEntry(relative_path="app.py", size_bytes=6, token_count=4),
    ]
    formatter = MarkdownFormatter()
    output = collect(formatter, tmp_path, files)
    readme_pos = output.index("### `README.md`")
    app_pos = output.index("### `app.py`")
    assert readme_pos < app_pos, "files should appear in the order they are yielded"


def test_markdown_formatter_detects_language_from_extension(tmp_path: Path):
    (tmp_path / "query.sql").write_text("SELECT 1;\n")
    (tmp_path / "style.css").write_text("body { margin: 0; }\n")
    (tmp_path / "data.json").write_text('{"key": "value"}\n')

    files = [
        FileEntry(relative_path="query.sql", size_bytes=10, token_count=4),
        FileEntry(relative_path="style.css", size_bytes=20, token_count=7),
        FileEntry(relative_path="data.json", size_bytes=17, token_count=7),
    ]
    formatter = MarkdownFormatter()
    output = collect(formatter, tmp_path, files)
    assert "```tsql" in output  # pygments primary alias for .sql
    assert "```css" in output
    assert "```json" in output


def test_markdown_formatter_falls_back_to_plain_fence_for_unknown_extension(tmp_path: Path):
    (tmp_path / "notes.xyz").write_text("some content\n")

    files = [FileEntry(relative_path="notes.xyz", size_bytes=13, token_count=2)]
    formatter = MarkdownFormatter()
    output = collect(formatter, tmp_path, files)

    assert "### `notes.xyz`" in output
    assert "```\n" in output or "```\r\n" in output  # plain fence, no language tag
