import re
from typing import Optional

CYRILLIC = re.compile(r"[А-Яа-яЁё]")
CONTROL = re.compile(r"[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]")


def _looks_like_restored_russian(original: str, candidate: str) -> bool:
    if not candidate or candidate == original or CONTROL.search(candidate):
        return False

    letters = [char for char in candidate if char.isalpha()]
    if len(letters) < 2:
        return False

    cyrillic_count = sum(bool(CYRILLIC.fullmatch(char)) for char in letters)
    if cyrillic_count / len(letters) < 0.65:
        return False

    if len(CYRILLIC.findall(candidate)) <= len(CYRILLIC.findall(original)):
        return False

    return True


def repair_russian_mojibake(value: str) -> Optional[str]:
    """Recover common Russian text decoded with the wrong legacy encoding."""
    if not isinstance(value, str) or not value:
        return None

    candidates = []

    # UTF-8 bytes mistakenly interpreted as Windows-1252 or Latin-1.
    for source_encoding in ("cp1252", "latin1"):
        try:
            raw = value.encode(source_encoding)
        except UnicodeEncodeError:
            continue

        for target_encoding in ("cp1251", "utf-8"):
            try:
                candidates.append(raw.decode(target_encoding))
            except UnicodeDecodeError:
                pass

    # CP1251 bytes mistakenly interpreted as UTF-8.
    try:
        candidates.append(value.encode("cp1251").decode("utf-8"))
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass

    seen = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        if _looks_like_restored_russian(value, candidate):
            return candidate

    return None
