from typing import override

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.widgets import Button, Static


class SelectionStatus(Vertical):
    class BackRequested(Message):
        pass

    class SelectAllRequested(Message):
        pass

    class ClearAllRequested(Message):
        pass

    class GenerateRequested(Message):
        pass

    @override
    def compose(self) -> ComposeResult:
        yield Static("", id="selection-validation", markup=False)
        yield Static("", id="selection-progress-status", markup=False)
        yield Static("", id="selection-progress-summary", markup=False)
        with Horizontal(id="selection-actions"):
            yield Button("Back", id="back", variant="default")
            yield Button("Select All", id="select-all", variant="default")
            yield Button("Clear All", id="clear-all", variant="default")
            yield Button("Generate", id="generate", variant="primary", disabled=True)

    def set_validation(self, message: str) -> None:
        self.query_one("#selection-validation", Static).update(message)

    def set_progress(self, status: str, summary: str) -> None:
        self.query_one("#selection-progress-status", Static).update(status)
        self.query_one("#selection-progress-summary", Static).update(summary)

    def set_generating(self, is_generating: bool) -> None:
        self.query_one("#back", Button).disabled = is_generating
        self.query_one("#select-all", Button).disabled = is_generating
        self.query_one("#clear-all", Button).disabled = is_generating
        generate_button = self.query_one("#generate", Button)
        generate_button.label = "Cancel" if is_generating else "Generate"
        generate_button.variant = "warning" if is_generating else "primary"
        generate_button.disabled = False

    def set_generate_enabled(self, enabled: bool) -> None:
        self.query_one("#generate", Button).disabled = not enabled

    def on_button_pressed(self, event: Button.Pressed) -> None:
        button_id = event.button.id
        if button_id == "back":
            self.post_message(self.BackRequested())
        elif button_id == "select-all":
            self.post_message(self.SelectAllRequested())
        elif button_id == "clear-all":
            self.post_message(self.ClearAllRequested())
        elif button_id == "generate":
            self.post_message(self.GenerateRequested())
