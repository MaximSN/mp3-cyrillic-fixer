import os
from pathlib import Path

from flask import Flask, jsonify, render_template, request

MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", "/media")).resolve()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "local-development-key")


def safe_path(relative=""):
    candidate = (MEDIA_ROOT / relative).resolve()
    try:
        candidate.relative_to(MEDIA_ROOT)
    except ValueError as exc:
        raise ValueError("Путь находится за пределами разрешённой медиатеки") from exc
    return candidate


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/browse")
def browse():
    relative = request.args.get("path", "")
    try:
        folder = safe_path(relative)
        if not folder.exists() or not folder.is_dir():
            return jsonify(error="Папка не найдена"), 404

        folders = []
        for item in sorted(folder.iterdir(), key=lambda path: path.name.casefold()):
            if item.is_dir() and not item.is_symlink():
                folders.append({
                    "name": item.name,
                    "path": item.relative_to(MEDIA_ROOT).as_posix()
                })

        current = "" if folder == MEDIA_ROOT else folder.relative_to(MEDIA_ROOT).as_posix()
        parent = None
        if folder != MEDIA_ROOT:
            parent_folder = folder.parent
            parent = "" if parent_folder == MEDIA_ROOT else parent_folder.relative_to(MEDIA_ROOT).as_posix()

        return jsonify(current=current, parent=parent, folders=folders)
    except (ValueError, OSError) as exc:
        return jsonify(error=str(exc)), 400


@app.post("/api/scan")
def scan():
    from .id3_fixer import inspect_mp3

    data = request.get_json(silent=True) or {}
    try:
        folder = safe_path(data.get("path", ""))
        if not folder.exists() or not folder.is_dir():
            return jsonify(error="Выбранная папка не найдена"), 404

        files = []
        errors = []
        scanned = 0

        for current_root, dirs, names in os.walk(folder, followlinks=False):
            dirs[:] = [
                name for name in dirs
                if not (Path(current_root) / name).is_symlink()
            ]

            for name in names:
                if not name.lower().endswith(".mp3"):
                    continue

                path = Path(current_root) / name
                if path.is_symlink():
                    continue

                try:
                    path.resolve().relative_to(MEDIA_ROOT)
                except ValueError:
                    continue

                scanned += 1
                try:
                    changes = inspect_mp3(path)
                    if changes:
                        files.append({
                            "path": path.relative_to(MEDIA_ROOT).as_posix(),
                            "changes": changes,
                            "change_count": len(changes)
                        })
                except Exception as exc:
                    errors.append({
                        "file": path.relative_to(MEDIA_ROOT).as_posix(),
                        "error": str(exc)
                    })

        return jsonify(
            selected=data.get("path", ""),
            scanned=scanned,
            found=len(files),
            files=files,
            errors=errors
        )
    except (ValueError, OSError) as exc:
        return jsonify(error=str(exc)), 400


@app.post("/api/repair")
def repair():
    from .id3_fixer import repair_mp3

    data = request.get_json(silent=True) or {}
    paths = data.get("paths", [])
    if not isinstance(paths, list) or not paths:
        return jsonify(error="Не выбраны файлы для исправления"), 400

    repaired = []
    errors = []

    for relative in paths:
        try:
            path = safe_path(relative)
            if path.is_symlink():
                raise ValueError("Символические ссылки не обрабатываются")
            if not path.is_file() or path.suffix.lower() != ".mp3":
                raise ValueError("Файл не найден или это не MP3")

            changes = repair_mp3(path)
            if changes:
                repaired.append({"file": relative, "changes": len(changes)})
        except Exception as exc:
            errors.append({"file": str(relative), "error": str(exc)})

    return jsonify(
        repaired=repaired,
        errors=errors,
        repaired_count=len(repaired)
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8088, threaded=True)
