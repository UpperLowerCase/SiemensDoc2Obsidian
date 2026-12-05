import re

def clean_win_filename(s: str) -> str:
    s = s.replace('"', "'").replace("/", "-").replace("\\", "-").replace(":", " -")
    s = re.sub(r"[*?<>|#^\[\]]", "", s)
    s = re.sub(r"\s+", " ", s).strip(" .")
    if len(s) > maxlen:
        cut = s[:maxlen]
        if " " in cut[maxlen // 2:]:
            cut = cut[: cut.rfind(" ")]
        s = cut
    return s.rstrip(" .") or "Untitled"