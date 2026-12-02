from pathlib import Path, PurePosixPath
import zipfile
import re
import json
from dataclasses import dataclass

__ENCODING__ = "utf-8-sig"

class Source:
    """Abstraction layer for reading files from either a directory or a ZIP archive.

    This class provides a unified interface to locate files and read their contents
    as bytes or text, regardless of whether the underlying source is a local folder
    or a ZIP file.

    Attributes:
        files (dict[str, object]): Mapping of normalized relative file paths
            (using forward slashes) to Path or ZipInfo objects.
        lower (dict[str, str]): Mapping of lowercase relative file paths to their
            actual cased paths for case-insensitive lookups.
    """

    def __init__(self, path: Path):
        """Initializes the Source instance from a directory or ZIP file path.

        Args:
            path (Path): The path to the source directory or ZIP archive.

        Raises:
            zipfile.BadZipFile: If `path` is not a directory and not a valid ZIP file.
            FileNotFoundError: If the specified `path` does not exist.
        """
        self.files: dict[str, object] = {}
        self.lower: dict[str, str] = {}
        self._zip: zipfile.ZipFile | None = None

        if not path.exists():
            raise FileNotFoundError(path)

        if path.is_dir():
            self._zip = None
            for p in path.rglob("*"):
                if p.is_file():
                    n: str = p.relative_to(path).as_posix()
                    if not n.endswith("/") :
                        self.files[n] = p
        else:
            self._zip = zipfile.ZipFile(path)
            for info in self._zip.infolist():
                n: str = info.filename.replace("\\", "/")
                if not n.endswith("/"):
                    self.files[n] = info

        for n in self.files:
            self.lower[n.lower()] = n

    def find(self, rel: str) -> str | None:
        """Finds a file by its relative path.

        Checks for an exact match first and falls back to a case-insensitive
        lookup if no exact match is found.

        Args:
            rel (str): The relative file path to search for.

        Returns:
            str | None: The normalized, actual path within the source if found,
            otherwise None.
        """
        rel = str(PurePosixPath(rel))
        return rel if rel in self.files else self.lower.get(rel.lower())

    def close(self) -> None:
        """Closes the underlying ZIP archive, if one is open."""
        if self._zip is not None:
            self._zip.close()
            self._zip = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

    def __del__(self):
        self.close()

    def read_bytes(self, n: str) -> bytes:
        """Reads the raw byte content of a file from the source.

        Args:
            n (str): The normalized relative path of the file (as stored in `self.files`).

        Returns:
            bytes: The binary content of the file.

        Raises:
            KeyError: If the file path `n` does not exist in the source.
        """
        handle = self.files[n]
        return self._zip.read(handle) if self._zip is not None else Path(handle).read_bytes()

    def read_text(self, n: str) -> str:
        """Reads the content of a file and decodes it as text.

        Uses the module-level encoding (`__ENCODING__`) and replaces invalid
        byte sequences with the replacement character.

        Args:
            n (str): The normalized relative path of the file.

        Returns:
            str: The decoded text content of the file.

        Raises:
            KeyError: If the file path `n` does not exist in the source.
        """
        return self.read_bytes(n).decode(__ENCODING__, errors="replace")

@dataclass
class Node:
    """Represents a single node within a hierarchical document structure.

    Attributes:
        tree_id (str): Unique identifier of the node within the tree structure.
        doc_id (str): Associated document ID of the node.
        container_id (str): Identifier of the enclosing container.
        chapter (str): Chapter number or label of the node.
        title (str): Display title of the node.
        ntype (str): Type of the node (e.g., 'document', 'chapter', or 'page').
        parent (str): The `tree_id` of the parent node (empty for root nodes).
        children (list[str]): List of `tree_id`s for all direct child nodes.
        name (str): Optional internal or sanitized name of the node. Defaults to "".
        relpath (Path): Relative file path associated with this node.
            Defaults to `Path()`.
    """

    tree_id: str
    doc_id: str
    container_id: str
    chapter: str
    title: str
    ntype: str
    parent: str
    children: list[str]
    name: str = ""
    relpath: Path = Path()

def parse_structure(src: Source):
    """Parses the document structure and metadata from `scriptdata.js`.

    Searches the given source for `js/scriptdata.js`, extracts document metadata
    and all node definitions from `g_nodeDict`, and constructs the hierarchical
    node mapping along with the root node ID.

    Args:
        src (Source): The data source (directory or ZIP archive) containing the
            document files.

    Returns:
        tuple[str, dict, dict[str, Node], str]: A tuple containing:
            - base (str): The relative base path preceding `js/scriptdata.js`.
            - info (dict): The parsed document metadata from `g_documentInfoObject`.
            - nodes (dict[str, Node]): Mapping of `tree_id` to instantiated `Node` objects.
            - root_id (str): The `tree_id` of the first identified root node.

    Raises:
        IndexError: If no `scriptdata.js` file is found in `src.files`.
        ValueError: If no root node can be identified in the parsed structure.
        json.JSONDecodeError: If the embedded JSON strings in `scriptdata.js`
            are malformed.
    """
    scriptdata = sorted([n for n in src.files 
                               if n.lower().endswith("/js/scriptdata.js")\
                                or n.lower().endswith("js/scriptdata.js")])[0]

    if not scriptdata:
        raise ValueError("No scriptdata.js file found in the source.")

    base = scriptdata[:-len("js/scriptdata.js")]
    text = src.read_text(scriptdata)

    default_doc = re.search(r'g_DefaultDocumentId\s*=\s*"(\d+)"', text)

    info = {}
    match = re.search(r'g_documentInfoObject\["\d+"\]\s*=\s*(\{.*\})', text)
    if match:
        info = json.loads(match.group(1))

    nodes: dict[str, Node] = {}
    order: list[str] = []
    for match in re.finditer(r"^[ \t]*g_nodeDict\[\d+\]\s*=\s*(\{.*\})\s*;?\s*$", text, re.M):
        data = json.loads(match.group(1))
        node = Node(
            tree_id=data["TreeId"],
            doc_id=data.get("DocumentId") or (default_doc.group(1) if default_doc else ""),
            container_id=data.get("ContainerId", ""),
            chapter=data.get("Chapter", "") or "",
            title=data.get("Title", "") or "",
            ntype=data.get("NodeType", ""),
            parent=data.get("Parent", "") or "",
            children=[child for child in (data.get("SubNodes") or "").split("|") if child],
        )
        nodes[node.tree_id] = node
        order.append(node.tree_id)

    roots = [tree_id for tree_id in order if nodes[tree_id].ntype == "document" or not nodes[tree_id].parent]
    if not roots:
        raise ValueError("No root node found in the parsed structure.")

    return base, info, nodes, roots[0]
