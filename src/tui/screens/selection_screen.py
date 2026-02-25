import threading
from pathlib import Path
from typing import Any, cast, override

from textual import work
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.css.query import NoMatches
from textual.screen import Screen
from textual.widgets import DirectoryTree, Footer, Header, Static
from textual.worker import Worker, WorkerState

from core.engine import EngineCancelledError
from core.types import FileEntry, GenerationResult
from tui.services.selection_logic import selection_marker, toggle_path_selection
from tui.state import PreparedSelection, SelectionScreenState, validate_selection
from tui.widgets.selection_status import SelectionStatus
from tui.widgets.selection_tree import (
    BackRequested,
    ClearAllRequested,
    GenerateRequested,
    SelectAllRequested,
    SelectionTree,
    ToggleCurrentNodeRequested,
)


class SelectionScreen(Screen[None]):
    def __init__(
        self,
        *,
        prepared: PreparedSelection,
        output_path: str,
        source_type: str,
        source_value: str,
    ) -> None:
        super().__init__()
        self.state = SelectionScreenState(selected_paths=set(prepared.all_files))
        self._engine = prepared.engine
        self._root_path = Path(prepared.root_path)
        self._source_summary = prepared.source_summary
        self._tree_children = prepared.tree_children
        self._dir_descendant_files = prepared.dir_descendant_files
        self._directory_paths = prepared.directory_paths
        self._output_path = output_path
        self._source_type = source_type
        self._source_value = source_value
        self._cancel_event = threading.Event()

    @override
    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(id="selection"):
            yield Static("", id="selection-source-summary", markup=False)
            yield Static("", id="selection-summary", markup=False)
            yield SelectionTree(id="tree-panel")
            yield SelectionStatus(id="selection-controls")
        yield Footer()

    async def on_mount(self) -> None:
        status = self._status()
        self.query_one("#selection-source-summary", Static).update(
            f"{self._source_summary} | Output: {self._output_path.strip() or 'output.md'}"
        )
        status.set_validation("")
        status.set_progress("", "")
        self._set_selection_summary()
        self._refresh_selection_status()
        await self._configure_directory_tree()

    def request_cancel(self) -> None:
        if not self.state.is_generating:
            return

        if self.state.cancel_requested:
            return

        self.state.cancel_requested = True
        self._cancel_event.set()
        self._set_selection_progress("Cancelling...", "")

    def _status(self) -> SelectionStatus:
        return self.query_one(SelectionStatus)

    def _tree_widget(self) -> SelectionTree:
        return self.query_one(SelectionTree)

    async def _configure_directory_tree(self) -> None:
        await self._tree_widget().load_tree(self._root_path, self._tree_label("."))
        self._tree_widget().focus_tree()
        self._refresh_visible_tree_labels()

    def _root_display_name(self) -> str:
        source_value = self._source_value.strip()
        if self._source_type == "local":
            name = Path(source_value).name
            return name or source_value or "."
        repo_name = source_value.rstrip("/").rsplit("/", maxsplit=1)[-1]
        if repo_name.endswith(".git"):
            repo_name = repo_name[:-4]
        return repo_name or "repository"

    def _tree_label(self, path: str) -> str:
        if path == ".":
            return f"    {self._root_display_name()}/"

        marker = selection_marker(
            path=path,
            selected_files=self.state.selected_paths,
            dir_descendant_files=self._dir_descendant_files,
            directory_paths=self._directory_paths,
        )

        label = path.rsplit("/", maxsplit=1)[-1]
        if path in self._directory_paths:
            label = f"{label}/"

        return f"{marker} {label}"

    def _refresh_visible_tree_labels(self) -> None:
        def resolve_label(absolute_path: Path) -> str:
            relative_path = self._relative_path_from_absolute(absolute_path)
            if relative_path is None:
                return str(absolute_path)
            return self._tree_label(relative_path)

        self._tree_widget().refresh_labels(resolve_label)

    def _relative_path_from_node(self, node: Any) -> str | None:
        node_data = getattr(node, "data", None)
        absolute_path = getattr(node_data, "path", None)
        if not isinstance(absolute_path, Path):
            return None

        return self._relative_path_from_absolute(absolute_path)

    def _relative_path_from_absolute(self, absolute_path: Path) -> str | None:
        try:
            relative_path = absolute_path.relative_to(self._root_path).as_posix()
        except ValueError:
            return None

        return "." if not relative_path else relative_path

    def _set_selection_validation(self, message: str) -> None:
        self.state.validation_message = message
        self._status().set_validation(message)

    def _set_selection_progress(self, status: str, summary: str) -> None:
        self.state.progress_status = status
        self.state.progress_summary = summary
        self._status().set_progress(status, summary)

    def _set_selection_summary(self) -> None:
        selected_count = len(self.state.selected_paths)
        total_count = len(self._dir_descendant_files.get(".", ()))
        self.query_one("#selection-summary", Static).update(f"Selected files: {selected_count}/{total_count}")

    def _set_generating_mode(self, generating: bool) -> None:
        self.state.is_generating = generating
        self.state.cancel_requested = False
        self._cancel_event.clear()
        self._status().set_generating(generating)

    def _refresh_selection_status(self) -> None:
        if self.state.is_generating:
            return

        validation_error = validate_selection(self.state.selected_paths)
        self._set_selection_validation(validation_error or "")
        self._status().set_generate_enabled(validation_error is None)

    def _toggle_path_selection(self, path: str, *, is_dir: bool) -> None:
        if path == ".":
            return

        toggle_path_selection(
            path=path,
            is_dir=is_dir,
            selected_files=self.state.selected_paths,
            dir_descendant_files=self._dir_descendant_files,
        )
        self._refresh_visible_tree_labels()
        self._set_selection_summary()
        self._refresh_selection_status()

    def _set_all_selection(self, selected: bool) -> None:
        all_files = self._dir_descendant_files.get(".", ())
        self.state.selected_paths.clear()
        if selected:
            self.state.selected_paths.update(all_files)

        self._refresh_visible_tree_labels()
        self._set_selection_summary()
        self._refresh_selection_status()

    def on_generate_requested(self, _: GenerateRequested) -> None:
        if self.state.is_generating:
            self.request_cancel()
            return

        validation_error = validate_selection(self.state.selected_paths)
        if validation_error is not None:
            self._set_selection_validation(validation_error)
            return

        self._set_generating_mode(True)
        self._set_selection_validation("")
        self._set_selection_progress("Starting generation...", "")
        self._run_generation_worker()

    @work(thread=True, exit_on_error=False)
    def _run_generation_worker(self) -> GenerationResult:
        output_path = self._output_path.strip()

        def on_progress(file_entry: FileEntry, count: int, tokens: int) -> None:
            if self._cancel_event.is_set():
                return

            app = cast(Any, self.app)
            app.call_from_thread(
                self._set_selection_progress,
                f"[{count}] {file_entry.relative_path}",
                f"Processed: {count} files | Tokens: {tokens:,}",
            )

        for selected_path in self._engine.get_paths():
            self._engine.remove(selected_path)

        for selected_path in sorted(self.state.selected_paths):
            self._engine.add(selected_path)

        return self._engine.generate(
            output_path=output_path,
            progress_callback=on_progress,
            should_cancel=self._cancel_event.is_set,
        )

    def on_worker_state_changed(self, event: Worker.StateChanged) -> None:
        if event.worker.name != "_run_generation_worker":
            return

        if event.state == WorkerState.SUCCESS:
            result: GenerationResult = event.worker.result  # type: ignore[assignment]
            self._set_selection_progress(
                "Generation complete.",
                f"{result.file_count} files | {result.total_token_count:,} tokens | {result.output_path}",
            )
            try:
                self._set_generating_mode(False)
                self._refresh_selection_status()
            except NoMatches:
                pass
        elif event.state == WorkerState.ERROR:
            error = event.worker.error
            if isinstance(error, EngineCancelledError):
                self._set_selection_progress("Cancelled. Partial output may exist.", "")
            elif isinstance(error, (ValueError, RuntimeError)):
                self._set_selection_validation(str(error))
                self._set_selection_progress("", "")
            else:
                self._set_selection_validation(f"Generation failed: {error}")
                self._set_selection_progress("", "")
            try:
                self._set_generating_mode(False)
                self._refresh_selection_status()
            except NoMatches:
                pass
        elif event.state == WorkerState.CANCELLED:
            try:
                self._set_generating_mode(False)
                self._refresh_selection_status()
            except NoMatches:
                pass

    def on_toggle_current_node_requested(self, _: ToggleCurrentNodeRequested) -> None:
        if self.state.is_generating:
            return

        cursor_node = self._tree_widget().cursor_node()
        if cursor_node is None:
            return

        relative_path = self._relative_path_from_node(cursor_node)
        if relative_path is None or relative_path == ".":
            return

        self._toggle_path_selection(relative_path, is_dir=relative_path in self._directory_paths)

    def on_select_all_requested(self, _: SelectAllRequested) -> None:
        if self.state.is_generating:
            return
        self._set_all_selection(True)

    def on_clear_all_requested(self, _: ClearAllRequested) -> None:
        if self.state.is_generating:
            return
        self._set_all_selection(False)

    def on_back_requested(self, _: BackRequested) -> None:
        if self.state.is_generating:
            return
        self.app.pop_screen()

    def on_selection_status_back_requested(self, _: SelectionStatus.BackRequested) -> None:
        self.on_back_requested(BackRequested())

    def on_selection_status_select_all_requested(self, _: SelectionStatus.SelectAllRequested) -> None:
        self.on_select_all_requested(SelectAllRequested())

    def on_selection_status_clear_all_requested(self, _: SelectionStatus.ClearAllRequested) -> None:
        self.on_clear_all_requested(ClearAllRequested())

    def on_selection_status_generate_requested(self, _: SelectionStatus.GenerateRequested) -> None:
        self.on_generate_requested(GenerateRequested())

    def on_directory_tree_file_selected(self, event: DirectoryTree.FileSelected) -> None:
        if self.state.is_generating:
            return

        relative_path = self._relative_path_from_absolute(event.path)
        if relative_path is None:
            return

        self._toggle_path_selection(relative_path, is_dir=False)

    def on_directory_tree_directory_selected(self, event: DirectoryTree.DirectorySelected) -> None:
        if self.state.is_generating:
            return

        relative_path = self._relative_path_from_absolute(event.path)
        if relative_path is None or relative_path == ".":
            return

        self._toggle_path_selection(relative_path, is_dir=True)

    def on_directory_tree_node_expanded(self, _: DirectoryTree.NodeExpanded) -> None:
        self._refresh_visible_tree_labels()

    def on_directory_tree_node_collapsed(self, _: DirectoryTree.NodeCollapsed) -> None:
        self._refresh_visible_tree_labels()

    def on_unmount(self) -> None:
        self._cancel_event.set()
        self._cleanup_loaded_engine()

    def _cleanup_loaded_engine(self) -> None:
        self._engine.cleanup()
