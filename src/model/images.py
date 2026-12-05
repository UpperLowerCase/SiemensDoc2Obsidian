from __future__ import annotations

from pathlib import Path, PurePosixPath

from .source import Source


class Images:
    def __init__(self, src: Source, base: str, folder: str):
        self.src, self.base, self.folder = src, base, folder
        self.map: dict[str, str] = {}
        self.used: dict[str, str] = {}
        self.missing: set[str] = set()

    def register(self, srcattr: str) -> str | None:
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
        d = vault / self.folder
        d.mkdir(parents=True, exist_ok=True)
        for real, name in self.map.items():
            (d / name).write_bytes(self.src.read_bytes(real))