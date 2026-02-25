from core.engine import Engine
from formatters.markdown import MarkdownFormatter
from providers.github import GitHubProvider
from providers.local import LocalProvider
from tui.services.selection_logic import build_descendant_files
from tui.state import PreparedSelection, SourceScreenState


def build_tree_structure(engine: Engine) -> tuple[dict[str, tuple[str, ...]], set[str], set[str]]:
    tree_children: dict[str, tuple[str, ...]] = {}
    directory_paths: set[str] = {"."}
    all_files: set[str] = set()

    def walk_directory(path: str) -> None:
        entries = engine.list_children(path=path)
        child_paths = tuple(entry.relative_path for entry in entries)
        tree_children[path] = child_paths

        for entry in entries:
            if entry.is_dir:
                directory_paths.add(entry.relative_path)
                walk_directory(entry.relative_path)
            else:
                all_files.add(entry.relative_path)

    walk_directory(".")
    return tree_children, directory_paths, all_files


def prepare_selection(
    state: SourceScreenState,
    *,
    default_model: str,
    output_encoding: str,
) -> PreparedSelection:
    source_value = state.source_value.strip()
    if state.source_type == "github":
        provider = GitHubProvider(source_value, branch=state.branch.strip())
        source_summary = f"GitHub: {source_value} @ {state.branch.strip()}"
    else:
        provider = LocalProvider(source_value)
        source_summary = f"Local: {source_value}"

    root_path = provider.resolve()

    engine = Engine(
        provider=provider,
        formatter=MarkdownFormatter(),
        model=default_model,
        max_file_size_bytes=state.max_size_mb * 1024 * 1024,
        output_encoding=output_encoding,
    )

    try:
        engine.load()
        tree_children, directory_paths, all_files = build_tree_structure(engine)
        dir_descendant_files = build_descendant_files(tree_children, all_files)
    except Exception:
        engine.cleanup()
        raise

    return PreparedSelection(
        engine=engine,
        root_path=root_path,
        source_summary=source_summary,
        tree_children=tree_children,
        dir_descendant_files=dir_descendant_files,
        directory_paths=directory_paths,
        all_files=all_files,
    )
