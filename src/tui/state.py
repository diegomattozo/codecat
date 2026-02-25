from dataclasses import dataclass, field
from typing import Literal

from core.engine import Engine


@dataclass(slots=True)
class SourceFormValues:
    source_type: Literal["local", "github"]
    source_value: str
    branch: str
    output_path: str
    max_size_mb: int


@dataclass(slots=True)
class SourceScreenState:
    source_type: Literal["local", "github"] = "github"
    source_value: str = ""
    branch: str = "main"
    output_path: str = "output.md"
    max_size_mb: int = 10
    is_tree_loading: bool = False
    validation_message: str = ""
    progress_status: str = ""
    progress_summary: str = ""


@dataclass(slots=True)
class SelectionScreenState:
    selected_paths: set[str] = field(default_factory=set)
    is_generating: bool = False
    cancel_requested: bool = False
    validation_message: str = ""
    progress_status: str = ""
    progress_summary: str = ""


@dataclass(slots=True)
class PreparedSelection:
    engine: Engine
    root_path: str
    source_summary: str
    tree_children: dict[str, tuple[str, ...]]
    dir_descendant_files: dict[str, tuple[str, ...]]
    directory_paths: set[str]
    all_files: set[str]


def validate_inputs(state: SourceScreenState | SourceFormValues) -> str | None:
    if not state.source_value.strip():
        if state.source_type == "github":
            return "Source URL is required"
        return "Source path is required"

    if state.source_type == "github" and not state.branch.strip():
        return "Branch is required for GitHub"

    if not state.output_path.strip():
        return "Output path is required"

    if state.max_size_mb <= 0:
        return "Max file size must be greater than zero"

    return None


def validate_selection(selected_paths: set[str]) -> str | None:
    if len(selected_paths) == 0:
        return "Select at least one file or folder"
    return None
