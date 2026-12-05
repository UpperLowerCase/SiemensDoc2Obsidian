import os
from pathlib import Path
import re
import sys

_ZW = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"), None)


def clean(s: str) -> str:
    """Removes zero-width characters and replaces non-breaking spaces with regular spaces.

    Args:
        s (str): The input string to be cleaned.

    Returns:
        str: The sanitized string with zero-width characters stripped and NBSPs converted.
    """
    return s.translate(_ZW).replace("\xa0", " ")


def collapse(s: str) -> str:
    """Cleans a string and collapses consecutive whitespace characters into single spaces.

    Args:
        s (str): The input string to clean and normalize.

    Returns:
        str: The cleaned string with all consecutive whitespace collapsed and leading/trailing spaces removed.
    """
    return re.sub(r"\s+", " ", clean(s)).strip()


def safe_filename(s: str, maxlen: int = 60) -> str:
    """Converts a string into a filesystem-safe filename within a maximum length.

    Sanitizes invalid filename characters, normalizes whitespace, strips leading
    and trailing dots or spaces, and truncates cleanly at word boundaries if
    the string exceeds `maxlen`.

    Args:
        s (str): The input string to convert into a safe filename.
        maxlen (int): The maximum allowed character length for the resulting
            filename. Defaults to 60.

    Returns:
        str: A sanitized, truncated filename string, or "Untitled" if the
            resulting string is empty.
    """
    s = clean(s)
    s = s.replace('"', "'").replace("/", "-").replace("\\", "-").replace(":", " -")
    s = re.sub(r"[*?<>|#^\[\]]", "", s)
    s = re.sub(r"\s+", " ", s).strip(" .")
    if len(s) > maxlen:
        cut = s[:maxlen]
        if " " in cut[maxlen // 2:]:
            cut = cut[: cut.rfind(" ")]
        s = cut
    return s.rstrip(" .") or "Untitled"

def long_path(p: Path) -> Path:
    """Adds the Windows extended-length path prefix (`\\\\?\\`) to support paths longer than 260 characters.

    On non-Windows platforms, the original path is returned unchanged.

    Args:
        p (Path): The filesystem path to process.

    Returns:
        Path: The absolute path prefixed with `\\\\?\\` on Windows, or the original path on other operating systems.
    """
    """Windows: Praefix fuer Pfade > 260 Zeichen setzen."""
    platform = str(sys.platform).lower()
    if platform.startswith("win"):
        ap = os.path.abspath(str(p))
        if not ap.startswith("\\\\?\\"):
            ap = "\\\\?\\" + ap
        return Path(ap)
    return p