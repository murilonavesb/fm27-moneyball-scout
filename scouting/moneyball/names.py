"""Real competition and nation names, from the game files and .lnc edits."""

from __future__ import annotations

import os
import re
import struct
from pathlib import Path

from .paths import DEFAULT_FM27_INSTALL_DIR, USER_LNC_DIR

try:
    from compression import zstd as _zstd
except ImportError:  # Python < 3.14 fallback
    try:
        from backports import zstd as _zstd  # type: ignore[no-redef]
    except ImportError:
        _zstd = None  # type: ignore[assignment]
_FMF_MAGIC = b"\x02\x01fmf."
_TAD_MAGIC = b"\x03\x01tad."
_LNC_LINE_RE = re.compile(
    r'^"(COMP_LONG_NAME_CHANGE|COMP_SHORT_NAME_CHANGE|NATION_LONG_NAME_CHANGE|NATION_SHORT_NAME_CHANGE)"'
    r'\s+(\d+)\s+"([^"]*)"(?:\s+(?:"([^"]*)"|([^\s"#/]+)))?'
)
_SUPPORTED_LNC_LANGS = frozenset({"", "english", "8"})


def _find_lang_db_in_ver(ver_dir: Path) -> Path | None:
    if not ver_dir.is_dir() or not ver_dir.name.isdigit():
        return None
    fm_dir = ver_dir / f"{ver_dir.name}_fm"
    for fname in ("lang_db.dat", "lang_update_db.dat"):
        cand = fm_dir / fname
        if cand.is_file():
            return cand
    return None


def _steam_fm27_dir() -> Path:
    """FM27 folder in the default Steam library or in any other library Steam knows about."""
    if DEFAULT_FM27_INSTALL_DIR.exists():
        return DEFAULT_FM27_INSTALL_DIR
    steamapps = DEFAULT_FM27_INSTALL_DIR.parent.parent
    try:
        listed = (steamapps / "libraryfolders.vdf").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return DEFAULT_FM27_INSTALL_DIR
    for raw in re.findall(r'"path"\s+"([^"]+)"', listed):
        found = Path(raw.replace("\\\\", "\\")) / "steamapps" / "common" / DEFAULT_FM27_INSTALL_DIR.name
        if found.exists():
            return found
    return DEFAULT_FM27_INSTALL_DIR


def _resolve_fm27_lang_db() -> tuple[Path | None, Path | None]:
    env_db = os.environ.get("FM27_DB_DIR", "").strip()
    env_install = os.environ.get("FM27_INSTALL_DIR", "").strip()
    if env_db:
        base = Path(env_db).expanduser()
    elif env_install:
        base = Path(env_install).expanduser()
    else:
        base = _steam_fm27_dir()

    if not base.exists():
        return None, None
    if base.is_file() and base.name in ("lang_db.dat", "lang_update_db.dat"):
        ver_dir = base.parent.parent if base.parent.name.endswith("_fm") else None
        return ver_dir, base

    if (direct := _find_lang_db_in_ver(base)) is not None:
        return base, direct

    candidates = (
        base / "fm.app/Contents/PlugIns/game_plugin.bundle/Contents/Resources/shared/data/database/db",
        base / "Contents/PlugIns/game_plugin.bundle/Contents/Resources/shared/data/database/db",
        base / "shared/data/database/db",
        base / "database/db",
        base,
    )
    for db_root in candidates:
        if not db_root.is_dir():
            continue
        ver_dirs = sorted(
            (d for d in db_root.iterdir() if d.is_dir() and d.name.isdigit()),
            key=lambda d: int(d.name),
            reverse=True,
        )
        for ver_dir in ver_dirs:
            lang_db = _find_lang_db_in_ver(ver_dir)
            if lang_db is not None:
                return ver_dir, lang_db
    return None, None


def _read_tad_string(buf: bytes, pos: int, has_tag: bool) -> tuple[str, int]:
    length = struct.unpack_from("<I", buf, pos)[0]
    pos += 4
    text = buf[pos : pos + length].decode("utf-8", errors="replace")
    pos += length
    if has_tag:
        pos += 1
    return text, pos


def _parse_nation_tad(raw: bytes) -> dict[int, list[str]]:
    """Parse 8_9.dat nation names, supporting both 4-string and FM27 5-string layouts."""
    if len(raw) < 12 or raw[:6] != _TAD_MAGIC:
        return {}
    count = struct.unpack_from("<I", raw, 8)[0]
    for has_nickname in (True, False):
        nations: dict[int, list[str]] = {}
        cur = 12
        ok = True
        try:
            for _ in range(count):
                if cur + 4 > len(raw):
                    ok = False
                    break
                db_id = struct.unpack_from("<I", raw, cur)[0]
                cur += 4
                long_name, cur = _read_tad_string(raw, cur, has_tag=True)
                short_name, cur = _read_tad_string(raw, cur, has_tag=True)
                _code3, cur = _read_tad_string(raw, cur, has_tag=False)
                _adj, cur = _read_tad_string(raw, cur, has_tag=True)
                if has_nickname:
                    _nick, cur = _read_tad_string(raw, cur, has_tag=True)
                nations[db_id] = [long_name, short_name]
        except (IndexError, struct.error):
            ok = False
        if ok and cur == len(raw):
            return nations
    return {}


def _parse_comp_tad(raw: bytes) -> dict[int, list[str]]:
    """Parse 8_25.dat competition names."""
    if len(raw) < 12 or raw[:6] != _TAD_MAGIC:
        return {}
    count = struct.unpack_from("<I", raw, 8)[0]
    comps: dict[int, list[str]] = {}
    cur = 12
    try:
        for _ in range(count):
            if cur + 4 > len(raw):
                break
            db_id = struct.unpack_from("<I", raw, cur)[0]
            cur += 4
            long_name, cur = _read_tad_string(raw, cur, has_tag=True)
            short_name, cur = _read_tad_string(raw, cur, has_tag=True)
            _code3, cur = _read_tad_string(raw, cur, has_tag=True)
            comps[db_id] = [long_name, short_name]
    except (IndexError, struct.error):
        return {}
    return comps


def _read_lang_db_entries(lang_db_path: Path) -> tuple[dict[int, list[str]], dict[int, list[str]]]:
    if _zstd is None:
        return {}, {}

    with lang_db_path.open("rb") as fh:
        head = fh.read(64)
        base = head.find(_FMF_MAGIC)
        if base < 0 or base + 17 > len(head):
            return {}, {}

        trailer_rel = struct.unpack_from("<Q", head, base + 9)[0]
        trailer_off = base + 9 + trailer_rel

        fh.seek(trailer_off)
        trailer_hdr = fh.read(9)
        if len(trailer_hdr) < 9 or trailer_hdr[:6] != _FMF_MAGIC:
            return {}, {}

        trailer_payload = _zstd.decompress(fh.read())
        if len(trailer_payload) < 8:
            return {}, {}

        save_name_len = struct.unpack_from("<I", trailer_payload, 0)[0]
        pos = 4 + save_name_len + 4

        targets: dict[str, tuple[int, int, int]] = {}
        while pos + 4 <= len(trailer_payload):
            name_len = struct.unpack_from("<I", trailer_payload, pos)[0]
            if name_len == 0 or name_len > 256:
                break
            pos += 4
            if pos + name_len + 4 > len(trailer_payload):
                break
            name = trailer_payload[pos : pos + name_len].decode("ascii", errors="replace")
            pos += name_len
            ext_len = struct.unpack_from("<I", trailer_payload, pos)[0]
            pos += 4
            if ext_len > 64 or pos + ext_len + 40 > len(trailer_payload):
                break
            ext = trailer_payload[pos : pos + ext_len].decode("ascii", errors="replace")
            pos += ext_len
            rel_off, csize, dsize, _t1, _t2 = struct.unpack_from("<5Q", trailer_payload, pos)
            pos += 40
            if ext:
                full_name = f"{name}{ext}" if ext.startswith(".") else f"{name}.{ext}"
            else:
                full_name = name
            if full_name in ("8_9.dat", "8_25.dat"):
                targets[full_name] = (rel_off, csize, dsize)
                if len(targets) == 2:
                    break

        nations: dict[int, list[str]] = {}
        comps: dict[int, list[str]] = {}

        if "8_9.dat" in targets:
            rel_off, csize, _dsize = targets["8_9.dat"]
            fh.seek(base + 26 + rel_off)
            nations = _parse_nation_tad(_zstd.decompress(fh.read(csize)))

        if "8_25.dat" in targets:
            rel_off, csize, _dsize = targets["8_25.dat"]
            fh.seek(base + 26 + rel_off)
            comps = _parse_comp_tad(_zstd.decompress(fh.read(csize)))

    return comps, nations


def _decode_lnc_bytes(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="replace")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig", errors="replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1", errors="replace")


def _apply_lnc_dir(
    lnc_dir: Path,
    comps: dict[int, list[str]],
    nations: dict[int, list[str]],
) -> None:
    if not lnc_dir.is_dir():
        return
    lnc_files = sorted(
        (p for p in lnc_dir.glob("*.lnc") if p.is_file() and not p.name.startswith("._")),
        key=lambda p: p.name.lower(),
    )
    for path in lnc_files:
        try:
            text = _decode_lnc_bytes(path.read_bytes())
        except OSError:
            continue
        for line in text.splitlines():
            stripped = line.strip()
            if not stripped.startswith('"'):
                continue
            match = _LNC_LINE_RE.match(stripped)
            if not match:
                continue
            directive, id_str, val, lang_q, lang_u = match.groups()
            lang = (lang_q if lang_q is not None else (lang_u or "")).strip().lower()
            if lang not in _SUPPORTED_LNC_LANGS:
                continue
            cleaned_val = val.strip()
            if not cleaned_val:
                continue
            db_id = int(id_str)
            target = comps if directive.startswith("COMP_") else nations
            slot = 0 if directive.endswith("_LONG_NAME_CHANGE") else 1
            pair = target.setdefault(db_id, ["", ""])
            pair[slot] = cleaned_val


def load_fm27_names() -> tuple[dict[int, str], dict[int, str]]:
    """Load competition and nation names from FM27's lang_db.dat + .lnc overrides."""
    try:
        ver_dir, lang_db_path = _resolve_fm27_lang_db()
        if lang_db_path is None:
            return {}, {}
        comps, nations = _read_lang_db_entries(lang_db_path)
        if ver_dir is not None:
            _apply_lnc_dir(ver_dir / "lnc" / "all", comps, nations)
        _apply_lnc_dir(USER_LNC_DIR / "all", comps, nations)
        _apply_lnc_dir(USER_LNC_DIR, comps, nations)
    except Exception:
        return {}, {}

    comp_names = {
        db_id: (pair[0].strip() or pair[1].strip())
        for db_id, pair in comps.items()
        if isinstance(db_id, int) and not isinstance(db_id, bool) and (pair[0].strip() or pair[1].strip())
    }
    nation_names = {
        db_id: (pair[0].strip() or pair[1].strip())
        for db_id, pair in nations.items()
        if isinstance(db_id, int) and not isinstance(db_id, bool) and (pair[0].strip() or pair[1].strip())
    }
    return comp_names, nation_names
