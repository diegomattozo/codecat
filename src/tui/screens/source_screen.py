from typing import override

from textual import events, work
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, Static
from textual.worker import Worker, WorkerState

from tui.screens.selection_screen import SelectionScreen
from tui.services.selection_builder import prepare_selection
from tui.state import PreparedSelection, SourceScreenState, validate_inputs
from tui.widgets.source_form import SourceForm, SourceFormRenderState
from tui.widgets.source_status import SourceStatus

MASCOT = r"""
 /\_/\
( o.o )   CodeCat
 > ^ <
""".strip("\n")

NARROW_LAYOUT_WIDTH = 90


class SourceScreen(Screen[None]):
    def __init__(self, *, default_model: str, output_encoding: str, max_size_mb: int) -> None:
        super().__init__()
        self._default_model = default_model
        self._output_encoding = output_encoding
        self.state = SourceScreenState(max_size_mb=max_size_mb)

    @override
    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(id="home"):
            yield Static("CodeCat", id="headline")
            yield Static("Export repositories and folders to Markdown", id="tagline")
            yield Static(MASCOT, id="mascot")
            yield SourceForm(id="source-form")
            yield SourceStatus(id="source-status")
        yield Footer()

    def on_mount(self) -> None:
        self._apply_responsive_layout()
        self._render_form()
        self._refresh_form_status()

    def on_resize(self, _: events.Resize) -> None:
        self._apply_responsive_layout()

    def _apply_responsive_layout(self) -> None:
        home = self.query_one("#home", Vertical)
        if self.size.width < NARROW_LAYOUT_WIDTH:
            home.add_class("stacked")
        else:
            home.remove_class("stacked")

    def _form(self) -> SourceForm:
        return self.query_one(SourceForm)

    def _status(self) -> SourceStatus:
        return self.query_one(SourceStatus)

    def _render_form(self) -> None:
        self._form().render_state(
            SourceFormRenderState(
                source_type=self.state.source_type,
                source_value=self.state.source_value,
                branch=self.state.branch,
                output_path=self.state.output_path,
                max_size_mb=self.state.max_size_mb,
                disabled=self.state.is_tree_loading,
            )
        )

    def _sync_state_from_inputs(self) -> None:
        form_values = self._form().read_values()
        self.state.source_type = form_values.source_type
        self.state.source_value = form_values.source_value
        self.state.branch = form_values.branch
        self.state.output_path = form_values.output_path
        self.state.max_size_mb = form_values.max_size_mb

    def _refresh_form_status(self) -> None:
        if self.state.is_tree_loading:
            return

        validation_error = validate_inputs(self.state)
        self._set_validation_message(validation_error or "")
        self._status().set_next_enabled(validation_error is None)

    def _set_validation_message(self, message: str) -> None:
        self.state.validation_message = message
        self._status().set_validation(message)

    def _set_progress(self, status: str, summary: str) -> None:
        self.state.progress_status = status
        self.state.progress_summary = summary
        self._status().set_progress(status, summary)

    def _set_tree_loading_mode(self, loading: bool) -> None:
        self.state.is_tree_loading = loading
        self._render_form()
        self._status().set_busy(loading)

    def on_source_form_changed(self, _: SourceForm.Changed) -> None:
        self._sync_state_from_inputs()
        self._render_form()
        self._refresh_form_status()

    def on_source_status_next_requested(self, _: SourceStatus.NextRequested) -> None:
        if self.state.is_tree_loading:
            return

        self._sync_state_from_inputs()
        validation_error = validate_inputs(self.state)
        if validation_error is not None:
            self._set_validation_message(validation_error)
            return

        self._set_tree_loading_mode(True)
        self._set_validation_message("")
        self._set_progress("Loading source tree...", "")
        self._run_prepare_selection()

    @work(thread=True, exit_on_error=False)
    def _run_prepare_selection(self) -> PreparedSelection:
        return prepare_selection(
            self.state,
            default_model=self._default_model,
            output_encoding=self._output_encoding,
        )

    def on_worker_state_changed(self, event: Worker.StateChanged) -> None:
        if event.worker.name != "_run_prepare_selection":
            return

        if event.state == WorkerState.SUCCESS:
            self._set_tree_loading_mode(False)
            self._set_progress("", "")
            prepared: PreparedSelection = event.worker.result  # type: ignore[assignment]
            self.app.push_screen(
                SelectionScreen(
                    prepared=prepared,
                    output_path=self.state.output_path,
                    source_type=self.state.source_type,
                    source_value=self.state.source_value,
                )
            )
        elif event.state == WorkerState.ERROR:
            self._set_tree_loading_mode(False)
            error = event.worker.error
            if isinstance(error, (ValueError, RuntimeError)):
                self._set_validation_message(str(error))
            else:
                self._set_validation_message(f"Failed to load source tree: {error}")
            self._set_progress("", "")
        elif event.state == WorkerState.CANCELLED:
            self._set_tree_loading_mode(False)
            self._set_progress("", "")
