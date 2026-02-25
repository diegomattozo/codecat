from pydantic_settings import BaseSettings


class Config(BaseSettings):
    default_model: str = "gpt-4"
    output_encoding: str = "utf-8"
    max_file_size_mb: int = 10
    log_level: str = "WARNING"
    git_binary_path: str = "git"
    tiktoken_cache_dir: str = "~/.codecat/tiktoken"
