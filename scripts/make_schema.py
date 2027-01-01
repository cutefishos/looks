#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Reion Wong <reionwong@gmail.com>
# SPDX-License-Identifier: BSD-3-Clause

"""Writes look.schema.json from the rules in looklib, so the two cannot drift."""

import argparse
import json
import sys
from pathlib import Path

from looklib import (COMPONENTS, CONTROLCENTER_CHOICES, CONTROLCENTER_COLOR_SETS, CONTROLCENTER_COLORS,
                     CONTROLCENTER_RANGES, DOCK_RAMPS, FROST_RANGES, LICENSES, MATERIAL_CHOICES, MATERIAL_RANGES,
                     OSD_CHOICES, PRESENCE_PAIRS, PRESENCE_RANGES, PRESENCE_SPRINGS, SCHEMA, SPRING_RANGES)

MATERIAL_HELP = {
    "blur": "Backdrop blur strength (sigma, logical px). 0 is clear glass, 8 is fully frosted.",
    "refraction": "How far the glass edge bends what is behind it, in px. 0 gives flat frosted glass.",
    "chroma": "Color fringe at the bent edge, as a fraction of the refraction. 0 is none.",
    "saturation": "Color saturation of what shows through. 1 leaves it as it is.",
    "rim": "Strength of the bright reflection along the edge. 0 is none.",
    "bevel": "Width of the bent edge (the lip), logical px.",
    "depth": "How deep the bent edge is, logical px. A deeper edge bends more. Left out, it follows the bevel: "
             "bevel * 16 / 14.",
    "profile": "How the bent edge rolls over. Low is a soft, even curve; high is a flat top with a tight turn at "
               "the edge.",
    "rim_style": "What the lit edge shows when rim is above 0: \"line\" is a plain bright line, \"reflection\" "
                 "mirrors what lies past the opposite edge of the glass.",
}
SPRING_HELP = {
    "stiffness": "How fast the spring moves. Higher starts quicker and settles sooner.",
    "duration": "How long the animation runs, in milliseconds. The spring is fitted to end exactly then.",
}
PRESENCE_SPRING_HELP = {
    "open": "The spring that brings the glass in.",
    "close": "The spring that takes the glass out.",
}
PRESENCE_HELP = {
    "lens": "How the bent edge follows the spring. 1 follows it evenly; higher comes in later and goes out sooner.",
    "tint": "How the tint and saturation follow the spring. 1 follows it evenly; higher comes in later and goes "
            "out sooner.",
    "rim": "How the edge reflection follows the spring. 1 follows it evenly; higher comes in later and goes out "
           "sooner.",
    "swell": "How much larger the content is when it starts, as a fraction of its size. It settles to its own "
             "size. Negative starts smaller.",
    "rise": "How far above its place the content starts, logical px. It settles into place. Negative starts below.",
}
CONTROLCENTER_HELP = {
    "modules": "How the modules are drawn: \"grouped\" is tiles on one panel of glass, \"separate\" makes each "
               "module its own piece of glass on a grid.",
    "details": "How a module's detail page comes in: \"slide\" slides it in from the side, \"from_module\" grows it "
               "out of the module that opened it.",
    "knob": "A slider's knob while it is held: \"solid\" leaves it as it is, \"lens\" lifts it into a clear lens "
            "over its track.",
    "appearance": "The colors the Control Center wears: \"follow\" is the user's light or dark appearance, "
                  "\"dark\" keeps its glass dark and its text and icons white in both. With \"dark\" its "
                  "materials use tint_dark in both appearances.",
    "module_on": "How what is switched on is lit: \"accent\" is the accent color with a white icon, \"white\" is "
                 "white with the icon in the accent color; a module that is all disc then takes a dark icon.",
    "icons": "Where the modules' artwork comes from: \"theme\" is the built-in artwork, \"pack\" reads the SVG "
             "files in the look's icons/ folder, each standing in for the built-in icon of the same name.",
}
CONTROLCENTER_RANGE_HELP = {
    "module_radius": "Corner radius of the separate modules that are neither pills nor circles, px. Left out, "
                     "they take this component's radius.",
    "media_radius": "Corner radius of the separate media module, px. Left out, it takes module_radius.",
    "module_shadow": "Shadow strength of the separate modules. It is painted in the room frost gives them, so it "
                     "needs a frost with a spread. Left out, the modules cast no shadow.",
}
OSD_HELP = {
    "position": "Where the indicator shows: \"top\" is the top of the screen, centered under the menu bar. "
                "\"bar_item\" hangs it under the menu bar item the level belongs to, as a slider module of the "
                "Control Center's.",
}
MODULE_HELP = ("The glass of each module when modules is \"separate\". A missing key keeps the value of this "
               "component's material. Its tint alpha is 0.3-1, or 0-1 when appearance is \"dark\".")
MEDIA_HELP = ("The glass of the separate media module, the largest one. A missing key keeps the value of module. "
              "Its tint alpha is 0.3-1, or 0-1 when appearance is \"dark\".")
FROST_HELP = {
    "blur": "Blur of the frost (sigma, logical px). Left out, the frost has the modules' blur.",
    "spread": "How far the frost reaches past the modules before it has faded out, logical px. Left out or 0, "
              "there is no frost.",
    "shade": "How much the frost darkens what is behind it. 0 is none.",
}
COLOR_SET_HELP = {
    "colors_light": "The Control Center's own colors in light appearance. A color left out is the default "
                    "look's. Not used when appearance is \"dark\".",
    "colors_dark": "The Control Center's own colors in dark appearance, and in both when appearance is \"dark\". "
                   "A color left out is the default look's.",
}
COLOR_HELP = {
    "ink": "Text and icons of a separate module. Left out, the appearance's text color.",
    "fill": "The flat fill of a separate module's disc that is off, and of the media module's empty cover. Left "
            "out, the disc of a grouped tile.",
    "fill_pressed": "The same disc while it is pressed.",
    "chevron": "The chevron a separate module shows under the pointer. Left out, the secondary text color.",
    "track": "The unfilled part of a slider's thin line. Left out, the default slider's track.",
    "knob": "The knob on a slider's thin line. Left out, the default slider's knob.",
    "knob_shadow": "The shadow under that knob. Left out, the default slider's knob shadow.",
    "on_pressed": "With module_on \"white\", the white disc while it is pressed. Left out, a light gray.",
    "on_glyph": "With module_on \"white\", the icon on a switched-on module that is all disc. Left out, the "
                "light appearance's text color.",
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
    for key, choices in MATERIAL_CHOICES.items():
        properties[key] = {"enum": list(choices), "description": MATERIAL_HELP[key]}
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


def presence():
    spring = {key: number(low, high, SPRING_HELP[key]) for key, (low, high) in SPRING_RANGES.items()}
    properties = {key: {"type": "object", "additionalProperties": False, "required": list(SPRING_RANGES),
                        "description": PRESENCE_SPRING_HELP[key], "properties": spring}
                  for key in PRESENCE_SPRINGS}
    for key, (low, high) in PRESENCE_RANGES.items():
        value = number(low, high, PRESENCE_HELP[key])
        if key in PRESENCE_PAIRS:
            value = {
                "description": PRESENCE_HELP[key] + " A number, or [open, close] for a different value each way.",
                "oneOf": [number(low, high, ""), {"type": "array", "items": number(low, high, ""),
                                                   "minItems": 2, "maxItems": 2}],
            }
        properties[key] = value
    return {"type": "object", "additionalProperties": False, "required": list(PRESENCE_SPRINGS),
            "properties": properties,
            "description": "How the glass comes in when the component opens and goes out when it closes. Left "
                           "out, the component shows and hides at once. The blur always switches at once."}


def component(name):
    limits = COMPONENTS[name]
    low, high = limits["radius"]
    properties = {
        "material": material(name),
        "radius": number(low, high, RADIUS_HELP.get(name, "Corner radius, px. Inner corners follow one gap inside.")),
    }
    if "shadow" in limits:
        properties["shadow"] = number(*limits["shadow"], "Shadow strength. The default look uses 0.25 for the dock "
                                                         "and 0.7 for the OSD. An OSD at bar_item casts "
                                                         "one only when this is set.")
    if "presence" in limits:
        properties["presence"] = presence()
    if "modules" in limits:
        for key, choices in CONTROLCENTER_CHOICES.items():
            properties[key] = {"enum": list(choices), "description": CONTROLCENTER_HELP[key]}
        for key, (low, high) in CONTROLCENTER_RANGES.items():
            properties[key] = number(low, high, CONTROLCENTER_RANGE_HELP[key])
        for glass, text in (("module", MODULE_HELP), ("media", MEDIA_HELP)):
            properties[glass] = material(name)
            properties[glass]["description"] = text
            for key in ("tint_light", "tint_dark"):
                tint = properties[glass]["properties"][key]
                tint["description"] = tint["description"].replace(
                    "Alpha 0.3-1.", "Alpha 0.3-1, or 0-1 when appearance is \"dark\".")
        properties["frost"] = {
            "type": "object", "additionalProperties": False,
            "properties": {key: number(low, high, FROST_HELP[key]) for key, (low, high) in FROST_RANGES.items()},
            "description": "A blurred field behind separate modules that fades out around them. Left out, there "
                           "is none.",
        }
        for colors in CONTROLCENTER_COLOR_SETS:
            members = {}
            for key in CONTROLCENTER_COLORS:
                members[key] = color((0, 1))
                members[key]["description"] = COLOR_HELP[key] + " " + members[key]["description"]
            properties[colors] = {"type": "object", "additionalProperties": False, "properties": members,
                                  "description": COLOR_SET_HELP[colors]}
    if "position" in limits:
        for key, choices in OSD_CHOICES.items():
            properties[key] = {"enum": list(choices), "description": OSD_HELP[key]}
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
