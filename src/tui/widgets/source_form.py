from dataclasses import dataclass
from typing import override

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.widgets import Input, Label, Select

from tui.state import SourceFormValues


@dataclass(slots=True)
class SourceFormRenderState:
    source_type: str
    source_value: str
    branch: str
    output_path: str
    max_size_mb: int
    disabled: bool


class SourceForm(Vertical):
    class Changed(Message):
        pass

    @override
    def compose(self) -> ComposeResult:
        with Horizontal(classes="form-row"):
            yield Select(
                options=[("Local", "local"), ("GitHub", "github")],
                value="github",
                allow_blank=False,
                id="source-type",
            )
            yield Input(placeholder="https://github.com/owner/repository", id="source-input")

        with Horizontal(id="branch-row", classes="form-row"):
            with Vertical(classes="field"):
                yield Label("Branch", classes="field-label")
                yield Input(value="main", placeholder="main", id="branch-input")

        with Horizontal(classes="form-row"):
            with Vertical(classes="field"):
                yield Label("Output file", classes="field-label")
                yield Input(value="output.md", id="output-input")

            with Vertical(classes="field", id="max-size-field"):
                yield Label("Max input file size (MB)", classes="field-label")
                yield Input(value="10", placeholder="Skip files over 10 MB", type="integer", id="max-size-input")
                yield Label("Larger source files are skipped.", classes="field-help")

    def on_select_changed(self, _: Select.Changed) -> None:
        self.post_message(self.Changed())

    def on_input_changed(self, _: Input.Changed) -> None:
        self.post_message(self.Changed())

    def read_values(self) -> SourceFormValues:
        source_type = str(self.query_one("#source-type", Select).value)
        max_size_text = self.query_one("#max-size-input", Input).value.strip()
        try:
            max_size_mb = int(max_size_text)
        except ValueError:
            max_size_mb = 0

        return SourceFormValues(
            source_type="github" if source_type == "github" else "local",
            source_value=self.query_one("#source-input", Input).value,
            branch=self.query_one("#branch-input", Input).value,
            output_path=self.query_one("#output-input", Input).value,
            max_size_mb=max_size_mb,
        )

    def render_state(self, state: SourceFormRenderState) -> None:
        source_type = self.query_one("#source-type", Select)
        source_input = self.query_one("#source-input", Input)
        branch_row = self.query_one("#branch-row", Horizontal)
        branch_input = self.query_one("#branch-input", Input)
        output_input = self.query_one("#output-input", Input)
        max_size_input = self.query_one("#max-size-input", Input)

        if str(source_type.value) != state.source_type:
            source_type.value = state.source_type
        if source_input.value != state.source_value:
            source_input.value = state.source_value
        source_input.placeholder = (
            "https://github.com/owner/repository" if state.source_type == "github" else "Path to local folder"
        )
        if state.source_type == "github":
            branch_row.remove_class("hidden")
        else:
            branch_row.add_class("hidden")

        if branch_input.value != state.branch:
            branch_input.value = state.branch
        if output_input.value != state.output_path:
            output_input.value = state.output_path
        max_size_value = str(state.max_size_mb)
        if max_size_input.value != max_size_value:
            max_size_input.value = max_size_value

        source_type.disabled = state.disabled
        source_input.disabled = state.disabled
        branch_input.disabled = state.disabled
        output_input.disabled = state.disabled
        max_size_input.disabled = state.disabled
