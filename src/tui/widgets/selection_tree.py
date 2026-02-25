from pathlib import Path
from typing import Any, Callable, override

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.message import Message
from textual.widgets import DirectoryTree


class ToggleCurrentNodeRequested(Message):
    pass


class SelectAllRequested(Message):
    pass


class ClearAllRequested(Message):
    pass


class GenerateRequested(Message):
    pass


class BackRequested(Message):
    pass


class SelectionDirectoryTree(DirectoryTree):
    BINDINGS = [
        Binding("enter", "expand_folder", "Expand/collapse", show=True, key_display="enter"),
        Binding("space", "toggle_selection", "Toggle select", show=True),
        Binding("a", "select_all", "Select all", show=True),
        Binding("x", "clear_selection", "Select none", show=True),
        Binding("g", "generate", "Generate", show=True),
        Binding("b", "back", "Back", show=True),
        Binding("ctrl+c", "exit_app", "Exit", show=True),
    ]

    def __init__(self, path: str, **kwargs: Any) -> None:
        self.display_root_name: str | None = None
        super().__init__(path=path, **kwargs)

    def process_label(self, label: str | Any) -> Any:
        if isinstance(label, str) and self.display_root_name is not None and label == str(self.path):
            label = self.display_root_name
        return super().process_label(label)

    def action_toggle_selection(self) -> None:
        self.post_message(ToggleCurrentNodeRequested())

    def action_expand_folder(self) -> None:
        cursor_node = self.cursor_node
        if cursor_node is None or cursor_node.data is None:
            return

        if cursor_node.data.path.is_dir():
            cursor_node.toggle()

    def action_select_all(self) -> None:
        self.post_message(SelectAllRequested())

    def action_clear_selection(self) -> None:
        self.post_message(ClearAllRequested())

    def action_generate(self) -> None:
        self.post_message(GenerateRequested())

    def action_back(self) -> None:
        self.post_message(BackRequested())

    def action_exit_app(self) -> None:
        self.app.exit()


class SelectionTree(Vertical):
    @override
    def compose(self) -> ComposeResult:
        yield SelectionDirectoryTree(path=".", id="file-tree")

    def _tree(self) -> SelectionDirectoryTree:
        return self.query_one("#file-tree", SelectionDirectoryTree)

    async def load_tree(self, root_path: Path, root_label: str) -> None:
        tree = self._tree()
        tree.display_root_name = root_label
        tree.path = root_path
        await tree.reload()
        tree.root.expand()

    def refresh_labels(self, label_resolver: Callable[[Path], str]) -> None:
        tree = self._tree()

        def walk(node: Any) -> None:
            node_data = getattr(node, "data", None)
            absolute_path = getattr(node_data, "path", None)
            if isinstance(absolute_path, Path):
                node.set_label(label_resolver(absolute_path))

            for child in node.children:
                walk(child)

        walk(tree.root)

    def focus_tree(self) -> None:
        self._tree().focus()

    def cursor_node(self) -> Any:
        return self._tree().cursor_node
