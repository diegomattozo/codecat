from pathlib import Path

from core.path_selection import PathSelection


def test_path_selection_should_store_paths():
    root_path = "tests/testdata/test_repo"
    repo_path = Path(root_path)
    path_selection = PathSelection()

    for path in repo_path.rglob("*"):
        rel_path = path.as_posix().replace(root_path + "/", "")
        path_selection.add(rel_path)

    for path in repo_path.rglob("*"):
        rel_path = path.as_posix().replace(root_path + "/", "")
        assert path_selection.contains(rel_path)


def test_path_selection_should_normalize_path_variants_to_same_value():
    path_selection = PathSelection()

    path_selection.add("./src//")

    assert path_selection.contains("src")
    assert path_selection.contains("src/")
    assert path_selection.contains("./src")


def test_path_selection_should_normalize_empty_path_to_root_dot():
    path_selection = PathSelection()

    path_selection.add("")

    assert path_selection.contains(".")
    assert path_selection.get_paths() == (".",)


def test_path_selection_toggle_and_remove_should_use_normalized_paths():
    path_selection = PathSelection()

    path_selection.toggle("src/")
    assert path_selection.contains("src")

    path_selection.toggle("./src")
    assert path_selection.is_empty()

    path_selection.add("pkg/module.py")
    path_selection.remove("./pkg/module.py")
    assert path_selection.is_empty()
