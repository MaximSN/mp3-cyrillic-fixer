from pathlib import Path

from mutagen.id3 import Encoding
from mutagen.mp3 import MP3

from .mojibake import repair_russian_mojibake


def _repair_value(value):
    if isinstance(value, str):
        restored = repair_russian_mojibake(value)
        if restored is not None:
            return restored, [{"before": value, "after": restored}]
        return value, []

    if isinstance(value, list):
        result = []
        changes = []
        for item in value:
            restored, item_changes = _repair_value(item)
            result.append(restored)
            changes.extend(item_changes)
        return result, changes

    if isinstance(value, tuple):
        result = []
        changes = []
        for item in value:
            restored, item_changes = _repair_value(item)
            result.append(restored)
            changes.extend(item_changes)
        return tuple(result), changes

    return value, []


def _inspect_or_repair_frame(frame, apply: bool, target_encoding):
    changes = []

    for attribute in ("text", "desc"):
        if not hasattr(frame, attribute):
            continue

        original = getattr(frame, attribute)
        updated, value_changes = _repair_value(original)
        if value_changes:
            changes.extend({
                "field": attribute,
                "before": item["before"],
                "after": item["after"],
            } for item in value_changes)
            if apply:
                setattr(frame, attribute, updated)
                if hasattr(frame, "encoding"):
                    frame.encoding = target_encoding

    return changes


def _id3_save_settings(tags):
    version = 4
    try:
        if tags.version and tags.version[1] == 3:
            version = 3
    except (AttributeError, TypeError, IndexError):
        pass

    encoding = Encoding.UTF16 if version == 3 else Encoding.UTF8
    return version, encoding


def inspect_mp3(path: Path):
    audio = MP3(str(path))
    if audio.tags is None:
        return []

    _, target_encoding = _id3_save_settings(audio.tags)
    found = []
    for frame_id, frame in audio.tags.items():
        for change in _inspect_or_repair_frame(frame, apply=False, target_encoding=target_encoding):
            found.append({
                "frame": frame_id,
                "field": change["field"],
                "before": change["before"],
                "after": change["after"],
            })
    return found


def repair_mp3(path: Path):
    audio = MP3(str(path))
    if audio.tags is None:
        return []

    version, target_encoding = _id3_save_settings(audio.tags)
    changes = []
    for frame_id, frame in audio.tags.items():
        for change in _inspect_or_repair_frame(frame, apply=True, target_encoding=target_encoding):
            changes.append({
                "frame": frame_id,
                "field": change["field"],
                "before": change["before"],
                "after": change["after"],
            })

    if changes:
        audio.tags.save(str(path), v2_version=version)

    return changes
