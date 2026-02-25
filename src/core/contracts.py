from abc import ABC, abstractmethod
from typing import Iterator

from core.types import FileEntry


class Provider(ABC):
    """Resolves a user input (path or URL) into a local root directory."""

    @abstractmethod
    def resolve(self) -> str:
        """Returns the root path of the repository/directory.
        For GitHub, this triggers a shallow clone.
        For local, this validates and returns the path.
        """
        ...

    @abstractmethod
    def cleanup(self) -> None:
        """Releases any resources (e.g., temp directories)."""
        ...


class Formatter(ABC):
    """Transforms selected files into an output format."""

    @abstractmethod
    def stream(self, root_path: str, files: Iterator[FileEntry]) -> Iterator[str]:
        """Yields formatted chunks (e.g., markdown strings).
        Each chunk can be written directly to the output file
        and fed to the tokenizer.
        """
        ...
