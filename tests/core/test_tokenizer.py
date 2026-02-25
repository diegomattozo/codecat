import os

from core import tokenizer


class StubEncoding:
    def __init__(self, separator: str = " ") -> None:
        self.separator = separator

    def encode(self, text: str) -> list[str]:
        return text.split(self.separator)


def test_count_tokens_sets_tiktoken_cache_dir_from_config(monkeypatch):
    monkeypatch.delenv("TIKTOKEN_CACHE_DIR", raising=False)

    class StubConfig:
        tiktoken_cache_dir = "~/.codecat/tiktoken"

    monkeypatch.setattr(tokenizer, "Config", StubConfig)

    def fake_encoding_for_model(_: str) -> StubEncoding:
        return StubEncoding()

    monkeypatch.setattr(tokenizer.tiktoken, "encoding_for_model", fake_encoding_for_model)

    assert tokenizer.count_tokens("hello world", "gpt-4") == 2  # noqa: PLR2004
    assert os.environ["TIKTOKEN_CACHE_DIR"].endswith("/.codecat/tiktoken")


def test_count_tokens_preserves_existing_tiktoken_cache_dir(monkeypatch):
    monkeypatch.setenv("TIKTOKEN_CACHE_DIR", "/tmp/custom-cache")

    def fake_encoding_for_model(_: str) -> StubEncoding:
        return StubEncoding()

    monkeypatch.setattr(tokenizer.tiktoken, "encoding_for_model", fake_encoding_for_model)

    assert tokenizer.count_tokens("hello world", "gpt-4") == 2  # noqa: PLR2004
    assert os.environ["TIKTOKEN_CACHE_DIR"] == "/tmp/custom-cache"
