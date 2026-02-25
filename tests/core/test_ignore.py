from pathlib import Path

from core.ignore import IgnoreRules


def test_from_gitignore_should_return_empty_rules_when_missing(tmp_path: Path):
    ignore_rules = IgnoreRules.from_gitignore(root_path=tmp_path)

    assert ignore_rules.is_ignored("any/file.txt") is False


def test_from_gitignore_should_apply_root_patterns(tmp_path: Path):
    (tmp_path / ".gitignore").write_text("*.log\nnode_modules/\n")

    ignore_rules = IgnoreRules.from_gitignore(root_path=tmp_path)

    assert ignore_rules.is_ignored("debug.log") is True
    assert ignore_rules.is_ignored("node_modules") is True
    assert ignore_rules.is_ignored("src/main.py") is False


def test_from_gitignore_should_ignore_dot_git_by_default(tmp_path: Path):
    ignore_rules = IgnoreRules.from_gitignore(root_path=tmp_path)
    assert ignore_rules.is_ignored(".git") is True


def test_from_gitignore_should_ignore_lock_files_by_default(tmp_path: Path):
    ignore_rules = IgnoreRules.from_gitignore(root_path=tmp_path)
    assert ignore_rules.is_ignored("uv.lock") is True
    assert ignore_rules.is_ignored("package-lock.json") is True
    assert ignore_rules.is_ignored("yarn.lock") is True
    assert ignore_rules.is_ignored("pnpm-lock.yaml") is True
    assert ignore_rules.is_ignored("Cargo.lock") is True
