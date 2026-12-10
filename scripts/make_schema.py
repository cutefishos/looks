#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Reion Wong <reionwong@gmail.com>
# SPDX-License-Identifier: BSD-3-Clause

"""Writes look.schema.json from the rules in looklib, so the two cannot drift."""

import argparse
import json
import sys
from pathlib import Path

from looklib import COMPONENTS, DOCK_RAMPS, LICENSES, MATERIAL_RANGES, SCHEMA

MATERIAL_HELP = {
    "blur": "Backdrop blur strength (sigma, logical px). 0 is clear glass, 8 is fully frosted.",
    "refraction": "How far the glass edge bends what is behind it, in px. 0 gives flat frosted glass.",
    "chroma": "Color fringe at the bent edge, as a fraction of the refraction. 0 is none.",
    "saturation": "Color saturation of what shows through. 1 leaves it as it is.",
    "rim": "Strength of the bright reflection along the edge. 0 is none.",
    "bevel": "Width of the bent edge (the lip), logical px.",
}
COMPONENT_HELP = {
    "dock": "The dock.",
    "dock_tooltip": "The name bubbles shown over dock icons.",
    "menubar_panel": "The panels that open from the menu bar's status icons (Wi-Fi, Bluetooth, sound, battery).",
    "controlcenter": "The Control Center, its detail pages included.",
    "osd": "The volume and brightness indicator (OSD).",
}
RADIUS_HELP = {
    "dock": "Corner radius of the floating dock as a fraction of its thickness; 0.5 is fully round ends.",
}


def number(low, high, description):
    return {"type": "number", "minimum": low, "maximum": high, "description": description}


def color(alpha):
    low, high = alpha
    return {
        "description": f"A color: \"#RRGGBB\", \"#RRGGBBAA\" or [r, g, b, a] with components 0-1. Alpha {low:g}-{high:g}.",
        "oneOf": [
            {"type": "string", "pattern": "^#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$"},
            {"type": "array", "items": {"type": "number", "minimum": 0, "maximum": 1}, "minItems": 4, "maxItems": 4},
        ],
    }


def material(component):
    dock = component == "dock"
    properties = {}
    for key, (low, high) in MATERIAL_RANGES.items():
        value = number(low, high, MATERIAL_HELP[key])
        if dock and key in DOCK_RAMPS:
            value = {
                "description": MATERIAL_HELP[key] + " A number, or [clear, default, tinted]: the values along the "
                               "user's Dock glass tint setting.",
                "oneOf": [number(low, high, ""), {"type": "array", "items": number(low, high, ""),
                                                   "minItems": 3, "maxItems": 3}],
            }
        properties[key] = value
    for key, mode in (("tint_light", "light"), ("tint_dark", "dark")):
        tint = color(COMPONENTS[component]["alpha"])
        tint["description"] = f"Color laid over the glass in {mode} appearance. " + tint["description"]
        if dock:
            tint = {"description": tint["description"] + " Or three colors [clear, default, tinted] along the "
                                   "Dock glass tint setting.",
                    "oneOf": [tint, {"type": "array", "items": tint, "minItems": 3, "maxItems": 3}]}
        properties[key] = tint
    return {"type": "object", "additionalProperties": False, "properties": properties,
            "description": "The glass. A missing key keeps the default look's value."}


def component(name):
    limits = COMPONENTS[name]
    low, high = limits["radius"]
    properties = {
        "material": material(name),
        "radius": number(low, high, RADIUS_HELP.get(name, "Corner radius, px. Inner corners follow one gap inside.")),
    }
    if "shadow" in limits:
        properties["shadow"] = number(*limits["shadow"], "Shadow strength. The default look uses 0.25 for the dock "
                                                         "and 0.7 for the OSD.")
    return {"type": "object", "additionalProperties": False, "description": COMPONENT_HELP[name],
            "properties": properties}


def schema():
    properties = {
        "schema": {"const": SCHEMA, "description": "The look.json format version."},
        "name": {"type": "string", "minLength": 1, "maxLength": 48, "description": "Name shown to users."},
        "description": {"type": "string", "maxLength": 280, "description": "One line shown under the name."},
        "version": {"type": "string", "pattern": r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$",
                    "description": "MAJOR.MINOR.PATCH; raise it with every change."},
        "license": {"enum": sorted(LICENSES), "description": "License of this look, as an SPDX id."},
    }
    properties.update({name: component(name) for name in COMPONENTS})
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://raw.githubusercontent.com/cutefishos/looks/main/look.schema.json",
        "title": "Cutefish look",
        "description": "Style values for the Cutefish shell. Every component is optional; what a look leaves out "
                       "keeps the default look's value.",
        "type": "object",
        "additionalProperties": False,
        "required": ["schema", "name", "version", "license"],
        "properties": properties,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="look.schema.json")
    parser.add_argument("--check", action="store_true", help="fail when the file is out of date")
    args = parser.parse_args()
    text = json.dumps(schema(), indent=2, ensure_ascii=False) + "\n"
    path = Path(args.output)
    if args.check:
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            print(f"{path} is out of date; run scripts/make_schema.py", file=sys.stderr)
            return 1
        return 0
    path.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
