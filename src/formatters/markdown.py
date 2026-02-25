from pathlib import Path
from typing import Iterator

from pygments.lexers import get_lexer_for_filename
from pygments.util import ClassNotFound

from core.contracts import Formatter
from core.types import FileEntry


def _language_for(filename: str) -> str:
    try:
        lexer = get_lexer_for_filename(filename)
        return lexer.aliases[0] if lexer.aliases else ""  # type: ignore
    except ClassNotFound:
        return ""


class MarkdownFormatter(Formatter):
    def __init__(self) -> None: ...

    def stream(self, root_path: str | Path, files: Iterator[FileEntry]) -> Iterator[str]:  # noqa: PLR6301
        root = root_path if isinstance(root_path, Path) else Path(root_path)

        yield "## Files\n"

        for entry in files:
            lang = _language_for(entry.relative_path)
            file_path = root / entry.relative_path

            yield f"\n### `{entry.relative_path}`\n\n"
            yield f"```{lang}\n"

            yield file_path.read_text(encoding="utf-8", errors="ignore")

            yield "```\n"
