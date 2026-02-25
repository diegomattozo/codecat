def build_descendant_files(
    tree_children: dict[str, tuple[str, ...]], all_files: set[str]
) -> dict[str, tuple[str, ...]]:
    descendants: dict[str, tuple[str, ...]] = {path: (path,) for path in all_files}

    def collect(path: str) -> tuple[str, ...]:
        if path in descendants:
            return descendants[path]

        files: list[str] = []
        for child_path in tree_children.get(path, ()):  # pragma: no branch
            files.extend(collect(child_path))

        descendants[path] = tuple(files)
        return descendants[path]

    for directory_path in tree_children:
        collect(directory_path)

    descendants.setdefault(".", ())
    return descendants


def selection_marker(
    *,
    path: str,
    selected_files: set[str],
    dir_descendant_files: dict[str, tuple[str, ...]],
    directory_paths: set[str],
) -> str:
    if path not in directory_paths:
        return "[x]" if path in selected_files else "[ ]"

    descendant_files = dir_descendant_files.get(path, ())
    selected_count = sum(1 for file_path in descendant_files if file_path in selected_files)
    if selected_count == 0:
        return "[ ]"
    if selected_count == len(descendant_files):
        return "[x]"
    return "[-]"


def toggle_path_selection(
    *,
    path: str,
    is_dir: bool,
    selected_files: set[str],
    dir_descendant_files: dict[str, tuple[str, ...]],
) -> None:
    if not is_dir:
        if path in selected_files:
            selected_files.remove(path)
        else:
            selected_files.add(path)
        return

    descendant_files = dir_descendant_files.get(path, ())
    if len(descendant_files) == 0:
        return

    should_select = any(file_path not in selected_files for file_path in descendant_files)
    if should_select:
        selected_files.update(descendant_files)
    else:
        selected_files.difference_update(descendant_files)
