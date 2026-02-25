from dataclasses import dataclass


@dataclass(frozen=True)
class FileEntry:
    relative_path: str
    size_bytes: int
    token_count: int


@dataclass(frozen=True)
class DirEntry:
    name: str
    relative_path: str
    is_dir: bool


@dataclass(frozen=True)
class GenerationResult:
    output_path: str
    file_count: int
    total_token_count: int
