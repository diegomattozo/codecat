from dataclasses import dataclass, field
from pathlib import PurePosixPath


@dataclass
class PathSelection:
    paths: set[str] = field(default_factory=set)

    @staticmethod
    def _normalize_path(path: str) -> str:
        return PurePosixPath(path.replace("\\", "/")).as_posix()

    def add(self, path: str) -> None:
        self.paths.add(self._normalize_path(path))

    def remove(self, path: str) -> None:
        self.paths.discard(self._normalize_path(path))

    def contains(self, path: str) -> bool:
        return self._normalize_path(path) in self.paths

    def toggle(self, path: str) -> None:
        normalized_path = self._normalize_path(path)
        if normalized_path in self.paths:
            self.paths.remove(normalized_path)
        else:
            self.paths.add(normalized_path)

    def is_empty(self) -> bool:
        return len(self.paths) == 0

    def get_paths(self) -> tuple[str, ...]:
        return tuple(sorted(self.paths))
