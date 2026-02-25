import os
from pathlib import Path

import tiktoken

from core.config import Config


def count_tokens(text: str, model: str) -> int:
    _configure_tiktoken_cache_dir()
    encoding = tiktoken.encoding_for_model(model)
    return len(encoding.encode(text))


def _configure_tiktoken_cache_dir() -> None:
    if os.environ.get("TIKTOKEN_CACHE_DIR"):
        return

    configured_cache_dir = Path(Config().tiktoken_cache_dir).expanduser()
    os.environ["TIKTOKEN_CACHE_DIR"] = str(configured_cache_dir)
