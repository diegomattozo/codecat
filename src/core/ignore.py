from dataclasses import dataclass
from pathlib import Path

from pathspec import PathSpec

DEFAULT_PATTERNS = [
    ".git",
    "*.lock",
    "package-lock.json",
    "pnpm-lock.yaml",
]


@dataclass(frozen=True)
class IgnoreRules:
    spec: PathSpec

    @classmethod
    def from_gitignore(cls, root_path: Path | str) -> "IgnoreRules":
        if not isinstance(root_path, Path):
            root_path = Path(root_path)

        patterns = list(DEFAULT_PATTERNS)

        gitignore_path = root_path / ".gitignore"
        if gitignore_path.exists():
            patterns.extend(gitignore_path.read_text().splitlines())

        return cls(spec=PathSpec.from_lines("gitignore", patterns))  # type: ignore

    def is_ignored(self, relative_path: str) -> bool:
        return self.spec.match_file(relative_path) or self.spec.match_file(f"{relative_path}/")
