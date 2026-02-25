from pathlib import Path
from typing import Callable, Iterator

from core.ignore import IgnoreRules
from core.path_selection import PathSelection
from core.tokenizer import count_tokens
from core.types import DirEntry, FileEntry


class WalkCancelledError(Exception):
    """Raised when file walking is cancelled by caller callback."""


def _raise_if_cancelled(should_cancel: Callable[[], bool] | None) -> None:
    if should_cancel is not None and should_cancel():
        raise WalkCancelledError("walk cancelled")


def walk_selection(  # noqa: PLR0913
    *,
    path_selection: PathSelection,
    root_path: str,
    ignore_rules: IgnoreRules,
    max_file_size_bytes: int,
    model: str,
    should_cancel: Callable[[], bool] | None = None,
) -> Iterator[FileEntry]:
    root = Path(root_path)
    seen_relative_paths: set[str] = set()

    def walk_path(path: Path) -> Iterator[FileEntry]:
        _raise_if_cancelled(should_cancel)

        if path.is_file():
            if _is_probably_binary(path):
                return

            relative_path = path.relative_to(root).as_posix()

            if relative_path in seen_relative_paths:
                return

            if ignore_rules.is_ignored(relative_path):
                return

            file_size = path.stat().st_size
            if file_size > max_file_size_bytes:
                return

            seen_relative_paths.add(relative_path)

            _raise_if_cancelled(should_cancel)

            file_content = path.read_text(encoding="utf-8", errors="ignore")

            _raise_if_cancelled(should_cancel)

            yield FileEntry(
                relative_path=relative_path,
                size_bytes=file_size,
                token_count=count_tokens(file_content, model),
            )
        else:
            relative_path = path.relative_to(root).as_posix()
            if ignore_rules.is_ignored(relative_path):
                return
            for child_path in path.iterdir():
                _raise_if_cancelled(should_cancel)
                yield from walk_path(child_path)

    for selected_relative_path in path_selection.get_paths():
        yield from walk_path(root / selected_relative_path)


def _is_probably_binary(path: Path, sample_size: int = 8192) -> bool:
    with path.open("rb") as file_handle:
        sample = file_handle.read(sample_size)

    if not sample:
        return False

    return b"\x00" in sample


def list_children(*, path: str, root_path: str, ignore_rules: IgnoreRules) -> list[DirEntry]:
    root = Path(root_path)
    target_path = Path(path)

    if not target_path.is_absolute():
        target_path = root / target_path

    if not target_path.is_dir():
        raise ValueError(f"`{target_path}` is not a directory")

    entries: list[DirEntry] = []
    for child_path in target_path.iterdir():
        relative_path = child_path.relative_to(root).as_posix()
        if ignore_rules.is_ignored(relative_path):
            continue

        entries.append(
            DirEntry(
                name=child_path.name,
                relative_path=relative_path,
                is_dir=child_path.is_dir(),
            )
        )

    entries.sort(key=lambda entry: (not entry.is_dir, entry.name.lower(), entry.name))
    return entries
