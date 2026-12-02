from pathlib import Path, PurePosixPath
import zipfile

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