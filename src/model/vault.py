from .source import Source, parse_structure

def build_vault(source_path, destination_path) -> None:
    src = Source(source_path)
    base, info, nodes, root_id = parse_structure(src)