from collections.abc import Callable, Iterator
from pathlib import Path

from core.contracts import Formatter, Provider
from core.ignore import IgnoreRules
from core.path_selection import PathSelection
from core.types import DirEntry, FileEntry, GenerationResult
from core.utils import WalkCancelledError, walk_selection
from core.utils import list_children as list_children_impl


class EngineCancelledError(Exception):
    """Raised when generation is cancelled by caller callback."""


class Engine:
    def __init__(
        self,
        *,
        provider: Provider,
        formatter: Formatter,
        model: str,
        max_file_size_bytes: int,
        output_encoding: str = "utf-8",
    ) -> None:
        self._provider = provider
        self._formatter = formatter
        self._model = model
        self._max_file_size_bytes = max_file_size_bytes
        self._output_encoding = output_encoding
        self._path_selection = PathSelection()

        self._root_path: str | None = None
        self._ignore_rules: IgnoreRules | None = None

    def load(self) -> None:
        root_path = self._provider.resolve()
        self._root_path = root_path
        self._ignore_rules = IgnoreRules.from_gitignore(root_path)

    def cleanup(self) -> None:
        self._provider.cleanup()
        self._root_path = None
        self._ignore_rules = None

    def add(self, path: str) -> None:
        self._path_selection.add(path)

    def remove(self, path: str) -> None:
        self._path_selection.remove(path)

    def toggle(self, path: str) -> None:
        self._path_selection.toggle(path)

    def contains(self, path: str) -> bool:
        return self._path_selection.contains(path)

    def is_empty(self) -> bool:
        return self._path_selection.is_empty()

    def get_paths(self) -> tuple[str, ...]:
        return self._path_selection.get_paths()

    def list_children(self, *, path: str) -> list[DirEntry]:
        root_path, ignore_rules = self._require_loaded()
        return list_children_impl(path=path, root_path=root_path, ignore_rules=ignore_rules)

    def generate(
        self,
        *,
        output_path: str,
        progress_callback: Callable[[FileEntry, int, int], None] | None = None,
        should_cancel: Callable[[], bool] | None = None,
    ) -> GenerationResult:
        root_path, ignore_rules = self._require_loaded()

        selected_files = walk_selection(
            path_selection=self._path_selection,
            root_path=root_path,
            ignore_rules=ignore_rules,
            max_file_size_bytes=self._max_file_size_bytes,
            model=self._model,
            should_cancel=should_cancel,
        )

        processed_file_count = 0
        total_token_count = 0

        def tracked_files() -> Iterator[FileEntry]:
            nonlocal processed_file_count, total_token_count

            for entry in selected_files:
                if should_cancel is not None and should_cancel():
                    raise EngineCancelledError("generation cancelled")

                yield entry

                processed_file_count += 1
                total_token_count += entry.token_count

                if progress_callback is not None:
                    progress_callback(entry, processed_file_count, total_token_count)

        destination_path = Path(output_path)
        destination_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with destination_path.open("w", encoding=self._output_encoding) as output_file:
                for chunk in self._formatter.stream(root_path, tracked_files()):
                    output_file.write(chunk)
        except WalkCancelledError as exc:
            raise EngineCancelledError("generation cancelled") from exc

        return GenerationResult(
            output_path=str(destination_path),
            file_count=processed_file_count,
            total_token_count=total_token_count,
        )

    def _require_loaded(self) -> tuple[str, IgnoreRules]:
        if self._root_path is None or self._ignore_rules is None:
            raise RuntimeError("engine is not loaded")

        return self._root_path, self._ignore_rules
