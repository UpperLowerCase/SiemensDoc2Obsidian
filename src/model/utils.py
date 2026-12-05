import re

ZW = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"), None)


def clean(s: str) -> str:
    """Zero-width-Zeichen entfernen, NBSP -> Leerzeichen."""
    return s.translate(_ZW).replace("\xa0", " ")


def collapse(s: str) -> str:
    return re.sub(r"\s+", " ", clean(s)).strip()


def safe_filename(s: str, maxlen: int = 60) -> str:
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