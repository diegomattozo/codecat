from pathlib import Path

from core.contracts import Provider


class LocalProvider(Provider):
    def __init__(self, root_path: str) -> None:
        self.root_path = root_path

    def resolve(self) -> str:
        return str(Path(self.root_path).expanduser().resolve())

    def cleanup(self) -> None:
        pass
