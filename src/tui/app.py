from textual.app import App

from core.config import Config
from tui.screens.source_screen import SourceScreen


class CodeCatApp(App[None]):
    TITLE = "CodeCat"
    SUB_TITLE = "Code exporter"
    CSS_PATH = "app.tcss"

    BINDINGS = [
        ("escape", "request_cancel", "Cancel"),
        ("ctrl+c", "quit", "Quit"),
    ]

    def __init__(self) -> None:
        super().__init__()
        config = Config()
        self._default_model = config.default_model
        self._output_encoding = config.output_encoding
        self._max_size_mb = config.max_file_size_mb

    def on_mount(self) -> None:
        self.push_screen(
            SourceScreen(
                default_model=self._default_model,
                output_encoding=self._output_encoding,
                max_size_mb=self._max_size_mb,
            )
        )

    def action_request_cancel(self) -> None:
        request_cancel = getattr(self.screen, "request_cancel", None)
        if callable(request_cancel):
            request_cancel()


def main() -> None:
    CodeCatApp().run()


if __name__ == "__main__":
    main()
