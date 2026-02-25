from pathlib import Path

import pytest

from core.ignore import IgnoreRules
from core.path_selection import PathSelection
from core.utils import list_children, walk_selection


def test_walk_selection_should_return_selected_files_and_dirs(tmpdir):
    max_file_size = 10 * 1024 * 1024  # 10mb
    root_path = Path(str(tmpdir))
    (root_path / ".gitignore").write_text("*.json\n")
    (root_path / "subfolder1").mkdir()
    (root_path / "subfolder2").mkdir()
    (root_path / "subfolder1" / "file3.md").write_text("content")
    (root_path / "subfolder2" / "file1.txt").write_text("content")
    (root_path / "subfolder2" / "file5.json").write_text('{"ignored": true}')

    path_selection = PathSelection()

    path_selection.add("subfolder1/file3.md")
    path_selection.add("subfolder2")

    ignore_rules = IgnoreRules.from_gitignore(root_path=root_path)
    file_entries = walk_selection(
        path_selection=path_selection,
        root_path=str(root_path),
        ignore_rules=ignore_rules,
        max_file_size_bytes=max_file_size,
        model="gpt-4",
    )

    expected = [
        "subfolder1/file3.md",
        "subfolder2/file1.txt",
    ]

    for f in file_entries:
        assert f.relative_path in expected


def test_list_children_should_return_directories_first_then_files_sorted(tmpdir):
    root_path = Path(str(tmpdir))
    (root_path / "z-dir").mkdir()
    (root_path / "a-dir").mkdir()
    (root_path / "b.txt").write_text("content")
    (root_path / "a.txt").write_text("content")

    ignore_rules = IgnoreRules.from_gitignore(root_path=root_path)

    children = list_children(path=".", root_path=str(root_path), ignore_rules=ignore_rules)

    assert [entry.name for entry in children] == ["a-dir", "z-dir", "a.txt", "b.txt"]
    assert [entry.relative_path for entry in children] == ["a-dir", "z-dir", "a.txt", "b.txt"]
    assert [entry.is_dir for entry in children] == [True, True, False, False]


def test_list_children_should_apply_ignore_rules(tmpdir):
    root_path = Path(str(tmpdir))
    (root_path / ".gitignore").write_text("ignored_dir/\n*.log\n")
    (root_path / "ignored_dir").mkdir()
    (root_path / "visible_dir").mkdir()
    (root_path / "debug.log").write_text("skip")
    (root_path / "main.py").write_text("print('ok')")

    ignore_rules = IgnoreRules.from_gitignore(root_path=root_path)

    children = list_children(path="", root_path=str(root_path), ignore_rules=ignore_rules)

    assert [entry.name for entry in children] == ["visible_dir", ".gitignore", "main.py"]


def test_list_children_should_raise_error_for_non_directory_path(tmpdir):
    root_path = Path(str(tmpdir))
    (root_path / "README.md").write_text("hello")

    ignore_rules = IgnoreRules.from_gitignore(root_path=root_path)

    with pytest.raises(ValueError, match="is not a directory"):
        list_children(path="README.md", root_path=str(root_path), ignore_rules=ignore_rules)


def test_walk_selection_should_skip_binary_files(tmpdir):
    max_file_size = 10 * 1024 * 1024  # 10mb
    root_path = Path(str(tmpdir))
    (root_path / "text.txt").write_text("content")
    (root_path / "binary.bin").write_bytes(b"\x00\x01\x02\x03")

    path_selection = PathSelection()
    path_selection.add("text.txt")
    path_selection.add("binary.bin")

    ignore_rules = IgnoreRules.from_gitignore(root_path=root_path)
    file_entries = list(
        walk_selection(
            path_selection=path_selection,
            root_path=str(root_path),
            ignore_rules=ignore_rules,
            max_file_size_bytes=max_file_size,
            model="gpt-4",
        )
    )

    assert [entry.relative_path for entry in file_entries] == ["text.txt"]


def test_walk_selection_should_deduplicate_when_file_and_parent_directory_are_selected(tmpdir):
    max_file_size = 10 * 1024 * 1024  # 10mb
    root_path = Path(str(tmpdir))
    (root_path / "src").mkdir()
    (root_path / "src" / "app.py").write_text("print('app')\n")

    path_selection = PathSelection()
    path_selection.add("src")
    path_selection.add("src/app.py")

    ignore_rules = IgnoreRules.from_gitignore(root_path=root_path)
    file_entries = list(
        walk_selection(
            path_selection=path_selection,
            root_path=str(root_path),
            ignore_rules=ignore_rules,
            max_file_size_bytes=max_file_size,
            model="gpt-4",
        )
    )

    assert [entry.relative_path for entry in file_entries] == ["src/app.py"]


def test_walk_selection_should_exclude_dot_git_by_default(tmpdir):
    root_path = Path(str(tmpdir))
    (root_path / ".git").mkdir()
    (root_path / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
    (root_path / "main.py").write_text("print('hello')\n")

    path_selection = PathSelection()
    path_selection.add(".")

    ignore_rules = IgnoreRules.from_gitignore(root_path=root_path)
    file_entries = list(
        walk_selection(
            path_selection=path_selection,
            root_path=str(root_path),
            ignore_rules=ignore_rules,
            max_file_size_bytes=10 * 1024 * 1024,
            model="gpt-4",
        )
    )

    assert [e.relative_path for e in file_entries] == ["main.py"]


def test_walk_selection_should_deduplicate_when_nested_directories_are_selected(tmpdir):
    max_file_size = 10 * 1024 * 1024  # 10mb
    root_path = Path(str(tmpdir))
    (root_path / "src").mkdir()
    (root_path / "src" / "pkg").mkdir()
    (root_path / "src" / "pkg" / "main.py").write_text("print('pkg')\n")

    path_selection = PathSelection()
    path_selection.add("src")
    path_selection.add("src/pkg")

    ignore_rules = IgnoreRules.from_gitignore(root_path=root_path)
    file_entries = list(
        walk_selection(
            path_selection=path_selection,
            root_path=str(root_path),
            ignore_rules=ignore_rules,
            max_file_size_bytes=max_file_size,
            model="gpt-4",
        )
    )

    assert [entry.relative_path for entry in file_entries] == ["src/pkg/main.py"]
