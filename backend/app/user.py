"""Your name and display picture ("DP"). Stored locally: name in settings, picture as a file."""

from __future__ import annotations

import base64
import binascii
import time
from pathlib import Path

from . import config, db

MAX_BYTES = 2 * 1024 * 1024
_MAGIC = {  # file signature -> (extension, media type)
    b"\xff\xd8\xff": ("jpg", "image/jpeg"),
    b"\x89PNG\r\n\x1a\n": ("png", "image/png"),
    b"GIF87a": ("gif", "image/gif"),
    b"GIF89a": ("gif", "image/gif"),
}


def _kind(data: bytes) -> tuple[str, str] | None:
    for sig, kind in _MAGIC.items():
        if data.startswith(sig):
            return kind
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ("webp", "image/webp")
    return None


def _avatar_path() -> Path | None:
    for ext in ("jpg", "png", "gif", "webp"):
        p = config.DATA_DIR / f"avatar.{ext}"
        if p.is_file():
            return p
    return None


def get() -> dict:
    name = db.get_setting("user:name") or ""
    v = db.get_setting("user:avatar_v")
    has = v is not None and _avatar_path() is not None
    return {"name": name, "avatar": f"/api/user/avatar?v={v}" if has else None}


def set_name(name: str) -> dict:
    db.set_setting("user:name", " ".join(name.split())[:40])
    return get()


def set_avatar(data_url: str) -> dict:
    """Accepts a data: URL or bare base64. Only real image bytes (JPEG/PNG/GIF/WebP) are stored."""
    raw = data_url.split(",", 1)[1] if data_url.startswith("data:") else data_url
    try:
        data = base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("That file isn't a valid image.") from exc
    if len(data) > MAX_BYTES:
        raise ValueError("Picture is too large (max 2 MB).")
    kind = _kind(data)
    if kind is None:
        raise ValueError("Use a JPEG, PNG, GIF or WebP picture.")
    remove_avatar(keep_setting=True)
    (config.DATA_DIR / f"avatar.{kind[0]}").write_bytes(data)
    db.set_setting("user:avatar_v", str(int(time.time())))
    return get()


def remove_avatar(keep_setting: bool = False) -> dict:
    for ext in ("jpg", "png", "gif", "webp"):
        (config.DATA_DIR / f"avatar.{ext}").unlink(missing_ok=True)
    if not keep_setting:
        with db.session() as c:
            c.execute("DELETE FROM settings WHERE key = 'user:avatar_v'")
    return get()


def avatar_file() -> tuple[Path, str] | None:
    p = _avatar_path()
    if p is None:
        return None
    kind = _kind(p.read_bytes()[:12])
    return (p, kind[1]) if kind else None
