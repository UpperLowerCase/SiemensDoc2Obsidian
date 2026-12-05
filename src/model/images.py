from __future__ import annotations

from pathlib import Path, PurePosixPath

from .source import Source


class Images:
    """Manages image discovery, deduplication, and copying from a source to a target folder.

    Attributes:
        src (Source): The source provider used to locate and read image files.
        base (str): The base path prefix used to resolve relative image paths.
        folder (str): The target folder name within the destination vault.
        map (dict[str, str]): Mapping from resolved source paths to unique target filenames.
        used (dict[str, str]): Case-insensitive mapping from lowercase target filenames to source paths.
        missing (set[str]): Set of original source attributes that could not be found.
    """

    def __init__(self, src: Source, base: str, folder: str):
        """Initializes the Images manager.

        Args:
            src (Source): The source provider for locating and reading files.
            base (str): The base path prefix for resolving relative paths.
            folder (str): The destination subfolder name.
        """
        self.src, self.base, self.folder = src, base, folder
        self.map: dict[str, str] = {}
        self.used: dict[str, str] = {}
        self.missing: set[str] = set()

    def register(self, srcattr: str) -> str | None:
        """Registers an image by resolving its path and assigning a unique filename.

        If the image cannot be found in the source, its `srcattr` is recorded in `self.missing`.
        If a filename collision occurs (case-insensitive) for a different source file, a numeric
        suffix (e.g., `_2`) is appended to ensure uniqueness.

        Args:
            srcattr (str): The raw image source attribute or relative path.

        Returns:
            str | None: The assigned unique target filename if found, otherwise None.
        """
        rel = srcattr.replace("\\", "/").lstrip("./")
        real = self.src.find(self.base + rel)
        if not real:
            self.missing.add(srcattr)
            return None
        if real in self.map:
            return self.map[real]
        p = PurePosixPath(real)
        name = f"{p.stem}{p.suffix.lower()}"
        k = 1
        while name.lower() in self.used and self.used[name.lower()] != real:
            k += 1
            name = f"{p.stem}_{k}{p.suffix.lower()}"
        self.used[name.lower()] = real
        self.map[real] = name
        return name

    def copy_all(self, vault: Path):
        """Copies all registered images into the target folder within the given vault.

        Creates the target directory (including parent directories) if it does not exist.

        Args:
            vault (Path): The root destination path where the image folder will be created.
        """
        d = vault / self.folder
        d.mkdir(parents=True, exist_ok=True)
        for real, name in self.map.items():
            (d / name).write_bytes(self.src.read_bytes(real))