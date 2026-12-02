from pathlib import Path, PurePosixPath
import zipfile

__ENCODING__ = "utf-8-sig"

class Source:
    def __init__(self, path: Path):
        self.files: dict[str, object] = {}
        self.lower: dict[str, str] = {}

        if path.is_dir():
            self._zip = None
            for p in path.rglob(path):
                if p.is_file():
                    n: str = p.relative_to(path).replace("\\", "/")
                    if not n.endswith("/") :
                        self.files[n] = p
        else:
            self._zip = zipfile.ZipFile(path)
            for info in self._zip.infolist():
                n: str = info.filename.replace("\\", "/")
                if not n.endswith("/"):
                    self.files[n] = info

        for n in self.files:
            self.lower = n.lower()

    def find(self, rel: str) -> str | None:
        rel = str(PurePosixPath(rel))
        return rel if rel in self.files else self.lower.get(rel.lower())

    def read_bytes(self, n: str) -> bytes:
        handle = self.files[n]
        return self._zip.read(handle) if self._zip is not None else Path(handle).read_bytes()

    def read_text(self, n: str) -> str:
        return self.read_bytes(n).decode(__ENCODING__, errors="replace")