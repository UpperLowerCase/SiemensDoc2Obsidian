from pathlib import Path
from .source import Source, parse_structure
from .utils import safe_filename, long_path
from .images import Images
from .converter import Converter
def build_vault(source_path, destination_path, attachments: str = "attachments") -> None:
    src = Source(source_path)
    base, info, nodes, root_id = parse_structure(src)
    root = nodes[root_id]
    doc_title = info.get("Title") or root.title

    used: set[str] = {"keyword index"}
    order: list[str] = []

    def unique(name: str, tree_id: str) -> str:
        result = name
        if result.lower() in used:
            result = f"{name} ({tree_id[:6]})"
        used.add(result.lower())
        return result

    def visit(tree_id: str, parent_dir: Path):
        node = nodes[tree_id]
        label = f"{node.chapter} {node.title}".strip() if node.chapter else node.title
        node.name = unique(safe_filename(label), tree_id)
        order.append(tree_id)
        children = [child for child in node.children if child in nodes]
        if tree_id == root_id:
            node.relpath = Path(node.name + ".md")
            child_dir = Path(".")
        elif children:
            node.relpath = parent_dir / node.name / (node.name + ".md")
            child_dir = parent_dir / node.name
        else:
            node.relpath = parent_dir / (node.name + ".md")
            child_dir = parent_dir
        for child in children:
            visit(child, child_dir)

    visit(root_id, Path("."))
    names = {tree_id: nodes[tree_id].name for tree_id in nodes}
    images = Images(src, base, attachments)
    converter = Converter(names, images)

    vault = long_path(destination_path)
    vault.mkdir(parents=True, exist_ok=True)
    content_root = vault / safe_filename(str(doc_title))
    content_root.mkdir(parents=True, exist_ok=True)
    position = {tree_id: i for i, tree_id in enumerate(order)}
    no_content = 0
    written = 0