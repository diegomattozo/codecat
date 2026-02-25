from typing import override

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.timer import Timer
from textual.widgets import Button, Static

_SPINNER_FRAMES = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")


class SourceStatus(Vertical):
    class NextRequested(Message):
        pass

    _DEFAULT_NEXT_LABEL = "Next: Select Files"

    def __init__(self, *args: object, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)  # type: ignore[arg-type]
        self._spinner_timer: Timer | None = None
        self._spinner_index: int = 0

    @override
    def compose(self) -> ComposeResult:
        yield Static("", id="validation-message", markup=False)
        yield Static("", id="progress-status", markup=False)
        yield Static("", id="progress-summary", markup=False)
        with Horizontal(id="actions"):
            yield Button(self._DEFAULT_NEXT_LABEL, id="next", variant="primary", disabled=True)

    def set_validation(self, message: str) -> None:
        self.query_one("#validation-message", Static).update(message)

    def set_progress(self, status: str, summary: str) -> None:
        self.query_one("#progress-status", Static).update(status)
        self.query_one("#progress-summary", Static).update(summary)

    def set_busy(self, is_busy: bool) -> None:
        next_button = self.query_one("#next", Button)
        next_button.disabled = is_busy
        if is_busy:
            self._spinner_index = 0
            next_button.label = f"{_SPINNER_FRAMES[0]} Loading..."
            self._spinner_timer = self.set_interval(0.08, self._tick_spinner)
        else:
            if self._spinner_timer is not None:
                self._spinner_timer.stop()
                self._spinner_timer = None
            next_button.label = self._DEFAULT_NEXT_LABEL

    def _tick_spinner(self) -> None:
        self._spinner_index = (self._spinner_index + 1) % len(_SPINNER_FRAMES)
        frame = _SPINNER_FRAMES[self._spinner_index]
        self.query_one("#next", Button).label = f"{frame} Loading..."

    def set_next_enabled(self, enabled: bool) -> None:
        self.query_one("#next", Button).disabled = not enabled

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "next":
            self.post_message(self.NextRequested())
