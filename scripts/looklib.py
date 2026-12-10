# SPDX-FileCopyrightText: 2026 Reion Wong <reionwong@gmail.com>
# SPDX-License-Identifier: BSD-3-Clause

import json
import re
import struct
import zlib
from pathlib import Path

SCHEMA = 1
LOOK_MAX = 64 * 1024
PREVIEW_MAX = 2 * 1024 * 1024
PREVIEW_SIZE = (1280, 800)
ALLOWED_FILES = {"look.json", "preview.png", "README.md"}
LICENSES = {"CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "MIT", "BSD-3-Clause"}
ID_PART = re.compile(r"^[A-Za-z0-9._-]{1,100}$")
VERSION = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
HEX_COLOR = re.compile(r"^#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$")

MATERIAL_RANGES = {
    "blur": (0, 8),
    "refraction": (0, 100),
    "chroma": (0, 0.1),
    "saturation": (0.5, 2),
    "rim": (0, 1),
    "bevel": (2, 40),
}
DOCK_RAMPS = {"blur", "refraction", "saturation"}
COMPONENTS = {
    "dock": {"radius": (0.1, 0.5), "shadow": (0.05, 1.5), "alpha": (0, 1)},
    "dock_tooltip": {"radius": (4, 32), "alpha": (0.3, 1)},
    "menubar_panel": {"radius": (4, 32), "alpha": (0.3, 1)},
    "controlcenter": {"radius": (4, 32), "alpha": (0.3, 1)},
    "osd": {"radius": (4, 32), "shadow": (0.05, 1.5), "alpha": (0.3, 1)},
}


def valid_id_part(part):
    return bool(ID_PART.match(part)) and part not in (".", "..")


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def check_number(errors, where, value, low, high):
    if not is_number(value):
        errors.append(f"{where}: must be a number")
    elif not low <= value <= high:
        errors.append(f"{where}: {value} is outside {low}-{high}")


def color_alpha(errors, where, value):
    if isinstance(value, str):
        if not HEX_COLOR.match(value):
            errors.append(f"{where}: must be #RRGGBB, #RRGGBBAA or [r, g, b, a]")
            return None
        return int(value[7:9], 16) / 255 if len(value) == 9 else 1.0
    if isinstance(value, list) and len(value) == 4 and all(is_number(c) for c in value):
        if not all(0 <= c <= 1 for c in value):
            errors.append(f"{where}: components must be 0-1")
            return None
        return value[3]
    errors.append(f"{where}: must be #RRGGBB, #RRGGBBAA or [r, g, b, a]")
    return None


def check_tint(errors, where, value, alpha_range, dock):
    colors = [value]
    if dock and isinstance(value, list) and len(value) == 3 and not all(is_number(c) for c in value):
        colors = value
    for index, color in enumerate(colors):
        label = where if len(colors) == 1 else f"{where}[{index}]"
        alpha = color_alpha(errors, label, color)
        if alpha is not None and not alpha_range[0] <= alpha <= alpha_range[1]:
            errors.append(f"{label}: alpha {alpha:g} is outside {alpha_range[0]:g}-{alpha_range[1]:g}")


def check_material(errors, where, material, component):
    if not isinstance(material, dict):
        errors.append(f"{where}: must be an object")
        return
    dock = component == "dock"
    for key, value in material.items():
        label = f"{where}.{key}"
        if key in MATERIAL_RANGES:
            low, high = MATERIAL_RANGES[key]
            if dock and key in DOCK_RAMPS and isinstance(value, list):
                if len(value) != 3:
                    errors.append(f"{label}: a ramp is [clear, default, tinted]")
                for index, step in enumerate(value[:3]):
                    check_number(errors, f"{label}[{index}]", step, low, high)
            else:
                check_number(errors, label, value, low, high)
        elif key in ("tint_light", "tint_dark"):
            check_tint(errors, label, value, COMPONENTS[component]["alpha"], dock)
        else:
            errors.append(f"{label}: unknown key")


def check_look(look):
    """Errors in a parsed look.json; empty when it is valid."""
    errors = []
    if not isinstance(look, dict):
        return ["look.json: must be an object"]
    if look.get("schema") != SCHEMA:
        errors.append(f"schema: must be {SCHEMA}")
    name = look.get("name")
    if not isinstance(name, str) or not 1 <= len(name) <= 48 or any(ord(c) < 32 for c in name):
        errors.append("name: 1-48 characters, no control characters")
    description = look.get("description", "")
    if not isinstance(description, str) or len(description) > 280 or any(ord(c) < 32 for c in description):
        errors.append("description: up to 280 characters, no control characters")
    if not isinstance(look.get("version"), str) or not VERSION.match(look["version"]):
        errors.append("version: must be MAJOR.MINOR.PATCH")
    if look.get("license") not in LICENSES:
        errors.append(f"license: one of {', '.join(sorted(LICENSES))}")
    for key, value in look.items():
        if key in ("schema", "name", "description", "version", "license"):
            continue
        if key not in COMPONENTS:
            errors.append(f"{key}: unknown key")
            continue
        if not isinstance(value, dict):
            errors.append(f"{key}: must be an object")
            continue
        limits = COMPONENTS[key]
        for member, member_value in value.items():
            label = f"{key}.{member}"
            if member == "material":
                check_material(errors, label, member_value, key)
            elif member in ("radius", "shadow") and member in limits:
                check_number(errors, label, member_value, *limits[member])
            else:
                errors.append(f"{label}: unknown key")
    return errors


def png_size(data):
    """(width, height) of a PNG that decodes fully, or None."""
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    offset = 8
    size = None
    stream = zlib.decompressobj()
    inflated = 0
    while offset + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[offset:offset + 8])
        chunk = data[offset + 8:offset + 8 + length]
        if len(chunk) != length or offset + 12 + length > len(data):
            return None
        if zlib.crc32(kind + chunk) != struct.unpack(">I", data[offset + 8 + length:offset + 12 + length])[0]:
            return None
        if kind == b"IHDR":
            size = struct.unpack(">II", chunk[:8])
            if size != PREVIEW_SIZE:
                return size
        elif kind == b"IDAT":
            try:
                inflated += len(stream.decompress(chunk, 64 * 1024 * 1024))
            except zlib.error:
                return None
            if inflated > 64 * 1024 * 1024:
                return None
        elif kind == b"IEND":
            return size if stream.eof else None
        offset += 12 + length
    return None


def check_pack(folder, author=None):
    """Errors in a pack folder packs/<author>/<name>; empty when it is valid."""
    folder = Path(folder)
    errors = []
    pack_author, name = folder.parent.name, folder.name
    if not valid_id_part(pack_author) or not valid_id_part(name):
        errors.append(f"{folder}: folder names must be [A-Za-z0-9._-], at most 100 characters")
    if author is not None and pack_author.lower() != author.lower():
        errors.append(f"{folder}: a pull request may only change packs under packs/{author}/")
    for entry in sorted(folder.iterdir()):
        if entry.is_symlink() or not entry.is_file() or entry.name not in ALLOWED_FILES:
            errors.append(f"{entry}: only {', '.join(sorted(ALLOWED_FILES))} are allowed")
        elif entry.stat().st_mode & 0o111:
            errors.append(f"{entry}: must not be executable")
    look_path = folder / "look.json"
    if not look_path.is_file():
        errors.append(f"{look_path}: missing")
    elif look_path.stat().st_size > LOOK_MAX:
        errors.append(f"{look_path}: larger than {LOOK_MAX} bytes")
    else:
        try:
            look = json.loads(look_path.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            errors.append(f"{look_path}: not valid JSON ({error})")
        else:
            errors += [f"{look_path}: {message}" for message in check_look(look)]
    preview_path = folder / "preview.png"
    if not preview_path.is_file():
        errors.append(f"{preview_path}: missing")
    elif preview_path.stat().st_size > PREVIEW_MAX:
        errors.append(f"{preview_path}: larger than {PREVIEW_MAX} bytes")
    else:
        size = png_size(preview_path.read_bytes())
        if size is None:
            errors.append(f"{preview_path}: not a PNG that decodes")
        elif size != PREVIEW_SIZE:
            errors.append(f"{preview_path}: {size[0]}x{size[1]}, must be 1280x800")
    return errors
