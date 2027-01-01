# SPDX-FileCopyrightText: 2026 Reion Wong <reionwong@gmail.com>
# SPDX-License-Identifier: BSD-3-Clause

import json
import re
import struct
import zlib
from pathlib import Path
from xml.etree import ElementTree

SCHEMA = 1
LOOK_MAX = 64 * 1024
PREVIEW_MAX = 2 * 1024 * 1024
PREVIEW_SIZE = (1280, 800)
ALLOWED_FILES = {"look.json", "preview.png", "README.md"}
ICONS_FOLDER = "icons"
ICON_MAX = 64 * 1024
ICONS_MAX = 64
# Artwork drawn on a light or a dark surface: icons/light/<name>.svg and
# icons/dark/<name>.svg.
ICON_VARIANTS = ("light", "dark")
VARIANT_ICONS = {
    "audio-volume-high-symbolic", "audio-volume-low-symbolic", "audio-volume-medium-symbolic",
    "audio-volume-muted-symbolic", "bluetooth-symbolic", "brightness", "camera", "dark-mode", "do-not-disturb",
    "media-cover", "media-playback-pause-symbolic", "media-playback-start-symbolic",
    "media-skip-backward-symbolic", "media-skip-forward-symbolic", "microphone", "network-wireless",
}
# Artwork with one file for both: icons/<name>.svg.
PLAIN_ICONS = {"power-profile-balanced", "power-profile-performance", "power-profile-power-saver"}
SVG_NAMESPACE = "http://www.w3.org/2000/svg"
# Drawing only: nothing that runs, loads or embeds.
SVG_ELEMENTS = {
    "svg", "g", "defs", "title", "desc", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon",
    "linearGradient", "radialGradient", "stop", "clipPath", "mask", "use",
}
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
    "depth": (0, 64),
    "profile": (1.5, 6),
}
MATERIAL_CHOICES = {
    "rim_style": ("line", "reflection"),
}
DOCK_RAMPS = {"blur", "refraction", "saturation"}
SPRING_RANGES = {
    "stiffness": (1, 100),
    "duration": (50, 2000),
}
PRESENCE_SPRINGS = ("open", "close")
PRESENCE_RANGES = {
    "lens": (0.25, 4),
    "tint": (0.25, 4),
    "rim": (0.25, 4),
    "swell": (-0.2, 0.2),
    "rise": (-32, 32),
}
# One value for both ways, or [open, close].
PRESENCE_PAIRS = {"rim"}
# How the Control Center is put together; the first choice is the default.
CONTROLCENTER_CHOICES = {
    "modules": ("grouped", "separate"),
    "details": ("slide", "from_module"),
    "knob": ("solid", "lens"),
    "appearance": ("follow", "dark"),
    "icons": ("theme", "pack"),
    "module_on": ("accent", "white"),
}
CONTROLCENTER_RANGES = {
    "module_radius": (4, 32),
    "media_radius": (4, 32),
    "module_shadow": (0.05, 1.5),
}
# The Control Center's own colors under each appearance; one left out is the
# default palette's.
CONTROLCENTER_COLOR_SETS = ("colors_light", "colors_dark")
CONTROLCENTER_COLORS = ("ink", "fill", "fill_pressed", "chevron", "track", "knob", "knob_shadow", "on_pressed",
                        "on_glyph")
# Where the OSD shows; the first choice is the default.
OSD_CHOICES = {
    "position": ("top", "bar_item"),
}
FROST_RANGES = {
    "blur": (0, 8),
    "spread": (0, 240),
    "shade": (0, 0.5),
}
COMPONENTS = {
    "dock": {"radius": (0.1, 0.5), "shadow": (0.05, 1.5), "alpha": (0, 1)},
    "dock_tooltip": {"radius": (4, 32), "alpha": (0.3, 1)},
    "menubar_panel": {"radius": (4, 32), "alpha": (0.3, 1)},
    "controlcenter": {"radius": (4, 32), "alpha": (0.3, 1), "presence": True, "modules": True},
    "osd": {"radius": (4, 32), "shadow": (0.05, 1.5), "alpha": (0.3, 1), "presence": True, "position": True},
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


def check_material(errors, where, material, component, alpha=None):
    """`alpha` is the tint's range where it is not the component's own."""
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
        elif key in MATERIAL_CHOICES:
            if value not in MATERIAL_CHOICES[key]:
                errors.append(f"{label}: one of {', '.join(MATERIAL_CHOICES[key])}")
        elif key in ("tint_light", "tint_dark"):
            check_tint(errors, label, value, alpha or COMPONENTS[component]["alpha"], dock)
        else:
            errors.append(f"{label}: unknown key")


def check_spring(errors, where, spring):
    if not isinstance(spring, dict):
        errors.append(f"{where}: must be an object with stiffness and duration")
        return
    for key, (low, high) in SPRING_RANGES.items():
        if key not in spring:
            errors.append(f"{where}.{key}: missing")
        else:
            check_number(errors, f"{where}.{key}", spring[key], low, high)
    for key in spring:
        if key not in SPRING_RANGES:
            errors.append(f"{where}.{key}: unknown key")


def check_presence(errors, where, presence):
    if not isinstance(presence, dict):
        errors.append(f"{where}: must be an object")
        return
    for key in PRESENCE_SPRINGS:
        if key not in presence:
            errors.append(f"{where}.{key}: missing")
    for key, value in presence.items():
        label = f"{where}.{key}"
        if key in PRESENCE_SPRINGS:
            check_spring(errors, label, value)
        elif key in PRESENCE_RANGES:
            low, high = PRESENCE_RANGES[key]
            if key in PRESENCE_PAIRS and isinstance(value, list):
                if len(value) != 2:
                    errors.append(f"{label}: a pair is [open, close]")
                for index, step in enumerate(value[:2]):
                    check_number(errors, f"{label}[{index}]", step, low, high)
            else:
                check_number(errors, label, value, low, high)
        else:
            errors.append(f"{label}: unknown key")


def check_frost(errors, where, frost):
    if not isinstance(frost, dict):
        errors.append(f"{where}: must be an object")
        return
    for key, value in frost.items():
        if key in FROST_RANGES:
            check_number(errors, f"{where}.{key}", value, *FROST_RANGES[key])
        else:
            errors.append(f"{where}.{key}: unknown key")


def check_colors(errors, where, colors):
    if not isinstance(colors, dict):
        errors.append(f"{where}: must be an object")
        return
    for key, value in colors.items():
        if key in CONTROLCENTER_COLORS:
            color_alpha(errors, f"{where}.{key}", value)
        else:
            errors.append(f"{where}.{key}: unknown key")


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
            elif member == "presence" and member in limits:
                check_presence(errors, label, member_value)
            elif member in CONTROLCENTER_CHOICES and "modules" in limits:
                if member_value not in CONTROLCENTER_CHOICES[member]:
                    errors.append(f"{label}: one of {', '.join(CONTROLCENTER_CHOICES[member])}")
            elif member in CONTROLCENTER_RANGES and "modules" in limits:
                check_number(errors, label, member_value, *CONTROLCENTER_RANGES[member])
            elif member in OSD_CHOICES and "position" in limits:
                if member_value not in OSD_CHOICES[member]:
                    errors.append(f"{label}: one of {', '.join(OSD_CHOICES[member])}")
            elif member in ("module", "media") and "modules" in limits:
                # Kept dark, the modules' ink is white whatever the
                # appearance, so their tint may be as clear as the look wants.
                dark = value.get("appearance") == "dark"
                check_material(errors, label, member_value, key, (0, 1) if dark else None)
            elif member == "frost" and "modules" in limits:
                check_frost(errors, label, member_value)
            elif member in CONTROLCENTER_COLOR_SETS and "modules" in limits:
                check_colors(errors, label, member_value)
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


def uses_pack_icons(look):
    center = look.get("controlcenter") if isinstance(look, dict) else None
    return isinstance(center, dict) and center.get("icons") == "pack"


def check_svg(data):
    """What is wrong with an icon's SVG; None when it only draws."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return "not UTF-8"
    if "<!DOCTYPE" in text or "<!ENTITY" in text or "<?xml-stylesheet" in text:
        return "must not have a DOCTYPE, entities or a stylesheet"
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError as error:
        return f"not valid XML ({error})"
    if root.tag != f"{{{SVG_NAMESPACE}}}svg":
        return "the root element must be <svg> in the SVG namespace"
    for element in root.iter():
        if not isinstance(element.tag, str):
            continue
        namespace, _, name = element.tag[1:].partition("}") if element.tag.startswith("{") else ("", "", element.tag)
        if namespace != SVG_NAMESPACE or name not in SVG_ELEMENTS:
            return f"<{name}> is not allowed"
        for key, value in element.attrib.items():
            attribute = key.rpartition("}")[2]
            if attribute.lower().startswith("on"):
                return f"{attribute}: event attributes are not allowed"
            if attribute == "href" and not value.startswith("#"):
                return "href: only references inside the file are allowed"
            if "url(" in value.replace(" ", "") and "url(#" not in value.replace(" ", ""):
                return f"{attribute}: only references inside the file are allowed"
            if "javascript:" in value.lower() or "@import" in value.lower():
                return f"{attribute}: not allowed"
    return None


def icon_files(folder):
    """A pack's icon files, as paths under the pack: icons/<name>.svg and icons/<variant>/<name>.svg."""
    icons = Path(folder) / ICONS_FOLDER
    if not icons.is_dir() or icons.is_symlink():
        return []
    return sorted(path.relative_to(folder).as_posix() for path in icons.rglob("*") if path.is_file())


def check_icons(folder):
    """Errors in a pack's icons folder."""
    errors = []
    icons = Path(folder) / ICONS_FOLDER
    if icons.is_symlink() or not icons.is_dir():
        return [f"{icons}: must be a folder"]
    count = 0
    for entry in sorted(icons.rglob("*")):
        parts = entry.relative_to(icons).parts
        if entry.is_symlink():
            errors.append(f"{entry}: links are not allowed")
        elif entry.is_dir():
            if len(parts) != 1 or parts[0] not in ICON_VARIANTS:
                errors.append(f"{entry}: only the folders {' and '.join(ICON_VARIANTS)} belong under {ICONS_FOLDER}/")
        elif not entry.is_file() or entry.suffix != ".svg":
            errors.append(f"{entry}: only .svg files are allowed")
        else:
            count += 1
            names = VARIANT_ICONS if len(parts) == 2 else PLAIN_ICONS
            if len(parts) > 2 or (len(parts) == 2 and parts[0] not in ICON_VARIANTS) or entry.stem not in names:
                errors.append(f"{entry}: not an icon a look can bring; see AGENTS.md for the names")
            elif entry.stat().st_mode & 0o111:
                errors.append(f"{entry}: must not be executable")
            elif entry.stat().st_size > ICON_MAX:
                errors.append(f"{entry}: larger than {ICON_MAX} bytes")
            else:
                problem = check_svg(entry.read_bytes())
                if problem:
                    errors.append(f"{entry}: {problem}")
    if count == 0:
        errors.append(f"{icons}: holds no icon")
    elif count > ICONS_MAX:
        errors.append(f"{icons}: more than {ICONS_MAX} files")
    return errors


def check_pack(folder, author=None):
    """Errors in a pack folder packs/<author>/<name>; empty when it is valid."""
    folder = Path(folder)
    errors = []
    pack_author, name = folder.parent.name, folder.name
    if not valid_id_part(pack_author) or not valid_id_part(name):
        errors.append(f"{folder}: folder names must be [A-Za-z0-9._-], at most 100 characters")
    if author is not None and pack_author.lower() != author.lower():
        errors.append(f"{folder}: a pull request may only change packs under packs/{author}/")
    has_icons = False
    for entry in sorted(folder.iterdir()):
        if entry.name == ICONS_FOLDER:
            has_icons = True
            errors += check_icons(folder)
        elif entry.is_symlink() or not entry.is_file() or entry.name not in ALLOWED_FILES:
            errors.append(f"{entry}: only {', '.join(sorted(ALLOWED_FILES))} and an {ICONS_FOLDER}/ folder are allowed")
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
            if uses_pack_icons(look) and not has_icons:
                errors.append(f"{folder}: controlcenter.icons is \"pack\" but there is no {ICONS_FOLDER}/ folder")
            elif has_icons and not uses_pack_icons(look):
                errors.append(f"{folder}: {ICONS_FOLDER}/ is only read with \"icons\": \"pack\" on controlcenter")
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
