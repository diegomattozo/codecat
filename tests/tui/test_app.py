from tui.services.selection_logic import build_descendant_files, selection_marker, toggle_path_selection
from tui.state import SourceScreenState, validate_inputs, validate_selection


def test_validate_inputs_rejects_empty_local_source() -> None:
    state = SourceScreenState(source_type="local", source_value="", output_path="output.md", max_size_mb=10)

    assert validate_inputs(state) == "Source path is required"


def test_validate_inputs_rejects_empty_branch_for_github() -> None:
    state = SourceScreenState(
        source_type="github", source_value="https://github.com/a/b", branch="", output_path="out.md", max_size_mb=10
    )

    assert validate_inputs(state) == "Branch is required for GitHub"


def test_validate_inputs_accepts_valid_local_state() -> None:
    state = SourceScreenState(source_type="local", source_value=".", output_path="output.md", max_size_mb=5)

    assert validate_inputs(state) is None


def test_validate_selection_requires_at_least_one_path() -> None:
    assert validate_selection(set()) == "Select at least one file or folder"


def test_toggle_path_selection_cascades_for_directory() -> None:
    selected_files = {"src/a.py", "src/b.py"}
    dir_descendant_files: dict[str, tuple[str, ...]] = {
        ".": ("src/a.py", "src/b.py"),
        "src": ("src/a.py", "src/b.py"),
    }

    toggle_path_selection(
        path="src",
        is_dir=True,
        selected_files=selected_files,
        dir_descendant_files=dir_descendant_files,
    )

    assert selected_files == set()


def test_selection_marker_returns_partial_for_mixed_directory_state() -> None:
    selected_files = {"src/a.py"}
    dir_descendant_files: dict[str, tuple[str, ...]] = {
        ".": ("src/a.py", "src/b.py"),
        "src": ("src/a.py", "src/b.py"),
    }
    directory_paths = {".", "src"}

    marker = selection_marker(
        path="src",
        selected_files=selected_files,
        dir_descendant_files=dir_descendant_files,
        directory_paths=directory_paths,
    )

    assert marker == "[-]"


def test_build_descendant_files_maps_nested_directories() -> None:
    tree_children: dict[str, tuple[str, ...]] = {
        ".": ("src", "README.md"),
        "src": ("src/app.py",),
    }
    all_files = {"README.md", "src/app.py"}

    descendants = build_descendant_files(tree_children, all_files)

    assert descendants["."] == ("src/app.py", "README.md")
    assert descendants["src"] == ("src/app.py",)
