# SPDX-FileCopyrightText: 2026 Reion Wong <reionwong@gmail.com>
# SPDX-License-Identifier: BSD-3-Clause

import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from looklib import check_look, check_pack, check_svg, png_size  # noqa: E402


def png(width, height):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\0" + b"\x80" * (width * 3) for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


PREVIEW = png(1280, 800)
SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><path d="M2 2h12v12H2z" fill="#fff"/></svg>'


def look(**members):
    base = {"schema": 1, "name": "Test", "version": "1.0.0", "license": "CC-BY-4.0"}
    base.update(members)
    return base


class LookTest(unittest.TestCase):
    def test_minimal_look_is_valid(self):
        self.assertEqual(check_look(look()), [])

    def test_example_is_valid(self):
        example = json.loads((ROOT / "examples" / "classic" / "look.json").read_text())
        self.assertEqual(check_look(example), [])

    def test_required_members(self):
        errors = check_look({"schema": 2})
        for key in ("schema", "name", "version", "license"):
            self.assertTrue(any(error.startswith(key) for error in errors), key)

    def test_unknown_keys_fail(self):
        self.assertTrue(check_look(look(palette={})))
        self.assertTrue(check_look(look(dock={"padding": 4})))
        self.assertTrue(check_look(look(osd={"material": {"specular": 1}})))
        self.assertTrue(check_look(look(menubar_panel={"shadow": 1})))

    def test_ranges(self):
        self.assertEqual(check_look(look(osd={"radius": 32, "shadow": 1.5})), [])
        self.assertTrue(check_look(look(osd={"radius": 33})))
        self.assertTrue(check_look(look(dock={"radius": 4})))
        self.assertTrue(check_look(look(dock={"shadow": 0})))
        self.assertTrue(check_look(look(controlcenter={"material": {"blur": 9}})))
        self.assertTrue(check_look(look(controlcenter={"material": {"blur": True}})))

    def test_depth_and_profile(self):
        for component in ("dock", "dock_tooltip", "menubar_panel", "controlcenter", "osd"):
            self.assertEqual(check_look(look(**{component: {"material": {"depth": 0, "profile": 1.5}}})), [])
            self.assertEqual(check_look(look(**{component: {"material": {"depth": 64, "profile": 6}}})), [])
        self.assertTrue(check_look(look(osd={"material": {"depth": 65}})))
        self.assertTrue(check_look(look(osd={"material": {"profile": 1}})))
        self.assertTrue(check_look(look(dock={"material": {"profile": [2, 2.5, 3]}})))

    def test_presence(self):
        springs = {"open": {"stiffness": 24, "duration": 400}, "close": {"stiffness": 30, "duration": 300}}
        for component in ("controlcenter", "osd"):
            self.assertEqual(check_look(look(**{component: {"presence": springs}})), [])
            full = dict(springs, lens=1.5, tint=2, rim=[2, 1.5], swell=-0.04, rise=2)
            self.assertEqual(check_look(look(**{component: {"presence": full}})), [])
            self.assertEqual(check_look(look(**{component: {"presence": dict(springs, rim=2)}})), [])
        for component in ("dock", "dock_tooltip", "menubar_panel"):
            self.assertTrue(check_look(look(**{component: {"presence": springs}})))
        self.assertTrue(check_look(look(osd={"presence": {}})))
        self.assertTrue(check_look(look(osd={"presence": True})))
        self.assertTrue(check_look(look(osd={"presence": {"open": springs["open"]}})))
        self.assertTrue(check_look(look(osd={"presence": dict(springs, close={"stiffness": 30})})))
        self.assertTrue(check_look(look(osd={"presence": dict(springs, close={"stiffness": 30, "duration": 3000})})))
        self.assertTrue(check_look(look(osd={"presence": dict(springs, open={"stiffness": 0, "duration": 400})})))
        self.assertTrue(check_look(look(osd={"presence": dict(springs, open=dict(springs["open"], delay=1))})))
        self.assertTrue(check_look(look(osd={"presence": dict(springs, lens=5)})))
        self.assertTrue(check_look(look(osd={"presence": dict(springs, tint=[2, 1.5])})))
        self.assertTrue(check_look(look(osd={"presence": dict(springs, rim=[2, 1.5, 1])})))
        self.assertTrue(check_look(look(osd={"presence": dict(springs, swell=0.5)})))
        self.assertTrue(check_look(look(osd={"presence": dict(springs, rise="2")})))
        self.assertTrue(check_look(look(osd={"presence": dict(springs, blur=1)})))

    def test_example_has_no_presence(self):
        example = json.loads((ROOT / "examples" / "classic" / "look.json").read_text())
        for component in ("controlcenter", "osd"):
            self.assertNotIn("presence", example[component])

    def test_controlcenter_structure(self):
        for key, choices in (("modules", ("grouped", "separate")), ("details", ("slide", "from_module")),
                             ("knob", ("solid", "lens")), ("appearance", ("follow", "dark")),
                             ("icons", ("theme", "pack")), ("module_on", ("accent", "white"))):
            for choice in choices:
                self.assertEqual(check_look(look(controlcenter={key: choice})), [])
            self.assertTrue(check_look(look(controlcenter={key: "other"})))
            self.assertTrue(check_look(look(controlcenter={key: True})))
            for component in ("dock", "dock_tooltip", "menubar_panel", "osd"):
                self.assertTrue(check_look(look(**{component: {key: choices[1]}})))

    def test_module_material(self):
        module = {"blur": 2.3, "refraction": 40, "rim": 1, "rim_style": "reflection", "depth": 20, "profile": 2,
                  "tint_light": "#30303080", "tint_dark": [0.2, 0.2, 0.2, 0.4]}
        self.assertEqual(check_look(look(controlcenter={"modules": "separate", "module": module})), [])
        self.assertEqual(check_look(look(controlcenter={"module": {}})), [])
        self.assertTrue(check_look(look(controlcenter={"module": {"blur": 9}})))
        self.assertTrue(check_look(look(controlcenter={"module": {"blur": [1, 2, 3]}})))
        self.assertTrue(check_look(look(controlcenter={"module": {"tint_light": "#FFFFFF20"}})))
        self.assertTrue(check_look(look(controlcenter={"module": {"radius": 20}})))
        self.assertTrue(check_look(look(controlcenter={"module": True})))
        self.assertTrue(check_look(look(osd={"module": module})))

    def test_a_dark_control_center_may_have_clear_modules(self):
        clear = {"tint_dark": "#20202020", "tint_light": [1, 1, 1, 0]}
        self.assertEqual(check_look(look(controlcenter={"appearance": "dark", "module": clear})), [])
        self.assertTrue(check_look(look(controlcenter={"appearance": "follow", "module": clear})))
        self.assertTrue(check_look(look(controlcenter={"module": clear})))
        # Its own glass, which a page wears, keeps the floor.
        self.assertTrue(check_look(look(controlcenter={"appearance": "dark", "material": clear})))
        self.assertTrue(check_look(look(controlcenter={"appearance": "dark", "module": {"tint_dark": "#20202"}})))

    def test_module_radii(self):
        self.assertEqual(check_look(look(controlcenter={"module_radius": 22, "media_radius": 28})), [])
        self.assertEqual(check_look(look(controlcenter={"module_radius": 4, "media_radius": 32})), [])
        self.assertTrue(check_look(look(controlcenter={"module_radius": 3})))
        self.assertTrue(check_look(look(controlcenter={"media_radius": 33})))
        self.assertTrue(check_look(look(controlcenter={"media_radius": "28"})))
        self.assertTrue(check_look(look(osd={"module_radius": 22})))
        self.assertTrue(check_look(look(menubar_panel={"media_radius": 22})))

    def test_module_shadow(self):
        for strength in (0.05, 1.5):
            self.assertEqual(check_look(look(controlcenter={"module_shadow": strength})), [])
        for strength in (0, 1.6, "1"):
            self.assertTrue(check_look(look(controlcenter={"module_shadow": strength})))
        self.assertTrue(check_look(look(osd={"module_shadow": 1})))

    def test_osd_position(self):
        self.assertEqual(check_look(look(osd={"position": "top"})), [])
        self.assertEqual(check_look(look(osd={"position": "bar_item"})), [])
        self.assertTrue(check_look(look(osd={"position": "center"})))
        self.assertTrue(check_look(look(osd={"position": 1})))
        for component in ("dock", "dock_tooltip", "menubar_panel", "controlcenter"):
            self.assertTrue(check_look(look(**{component: {"position": "bar_item"}})))

    def test_frost(self):
        self.assertEqual(check_look(look(controlcenter={"frost": {"blur": 1.6, "spread": 160, "shade": 0.06}})), [])
        self.assertEqual(check_look(look(controlcenter={"frost": {"spread": 0}})), [])
        self.assertEqual(check_look(look(controlcenter={"frost": {}})), [])
        self.assertTrue(check_look(look(controlcenter={"frost": {"blur": 9}})))
        self.assertTrue(check_look(look(controlcenter={"frost": {"spread": 300}})))
        self.assertTrue(check_look(look(controlcenter={"frost": {"shade": 0.6}})))
        self.assertTrue(check_look(look(controlcenter={"frost": {"shade": "0.1"}})))
        self.assertTrue(check_look(look(controlcenter={"frost": {"tint": "#000000"}})))
        self.assertTrue(check_look(look(controlcenter={"frost": 160})))
        self.assertTrue(check_look(look(osd={"frost": {"spread": 40}})))

    def test_colors(self):
        colors = {"ink": "#FFFFFFF2", "fill": "#FFFFFF29", "fill_pressed": [1, 1, 1, 0.26], "chevron": "#FFFFFF8C",
                  "track": "#FFFFFF29", "knob": "#EDEDF0", "knob_shadow": "#00000028", "on_pressed": "#DBDBE0",
                  "on_glyph": "#000000D9"}
        for key in ("colors_light", "colors_dark"):
            self.assertEqual(check_look(look(controlcenter={key: colors})), [])
            self.assertEqual(check_look(look(controlcenter={key: {}})), [])
            self.assertEqual(check_look(look(controlcenter={key: {"knob": [0, 0, 0, 0]}})), [])
            self.assertTrue(check_look(look(controlcenter={key: {"knob": "#EDEDF"}})))
            self.assertTrue(check_look(look(controlcenter={key: {"knob": "white"}})))
            self.assertTrue(check_look(look(controlcenter={key: {"knob": [1, 1, 1]}})))
            self.assertTrue(check_look(look(controlcenter={key: {"knob": [1, 1, 1, 2]}})))
            self.assertTrue(check_look(look(controlcenter={key: {"text": "#FFFFFF"}})))
            self.assertTrue(check_look(look(controlcenter={key: "#FFFFFF"})))
            for component in ("dock", "dock_tooltip", "menubar_panel", "osd"):
                self.assertTrue(check_look(look(**{component: {key: colors}})))

    def test_media_material(self):
        media = {"refraction": 75.6, "bevel": 18.8, "chroma": 0.023}
        self.assertEqual(check_look(look(controlcenter={"modules": "separate", "media": media})), [])
        self.assertEqual(check_look(look(controlcenter={"media": {}})), [])
        self.assertTrue(check_look(look(controlcenter={"media": {"bevel": 60}})))
        self.assertTrue(check_look(look(controlcenter={"media": {"tint_dark": "#20202020"}})))
        self.assertEqual(
            check_look(look(controlcenter={"appearance": "dark", "media": {"tint_dark": "#20202020"}})), [])
        self.assertTrue(check_look(look(controlcenter={"media": 28})))
        self.assertTrue(check_look(look(osd={"media": media})))

    def test_example_keeps_the_default_control_center(self):
        example = json.loads((ROOT / "examples" / "classic" / "look.json").read_text())
        center = example["controlcenter"]
        self.assertEqual((center["modules"], center["details"], center["knob"]), ("grouped", "slide", "solid"))
        self.assertEqual((center["appearance"], center["icons"], center["module_on"]), ("follow", "theme", "accent"))
        for key in ("module", "media", "frost", "module_radius", "media_radius", "module_shadow",
                    "colors_light", "colors_dark"):
            self.assertNotIn(key, center)
        self.assertEqual(example["osd"]["position"], "top")

    def test_rim_style(self):
        for component in ("dock", "dock_tooltip", "menubar_panel", "controlcenter", "osd"):
            self.assertEqual(check_look(look(**{component: {"material": {"rim_style": "line"}}})), [])
            self.assertEqual(check_look(look(**{component: {"material": {"rim_style": "reflection"}}})), [])
        self.assertTrue(check_look(look(osd={"material": {"rim_style": "mirror"}})))
        self.assertTrue(check_look(look(osd={"material": {"rim_style": 1}})))
        self.assertTrue(check_look(look(dock={"material": {"rim_style": ["line", "line", "reflection"]}})))

    def test_dock_ramps_only_on_the_dock(self):
        self.assertEqual(check_look(look(dock={"material": {"blur": [0.6, 1, 8]}})), [])
        self.assertTrue(check_look(look(dock={"material": {"blur": [0.6, 1]}})))
        self.assertTrue(check_look(look(osd={"material": {"blur": [0.6, 1, 8]}})))

    def test_tints(self):
        ok = {"tint_light": "#FFFFFFCC", "tint_dark": [0.1, 0.1, 0.1, 0.5]}
        self.assertEqual(check_look(look(osd={"material": ok})), [])
        self.assertTrue(check_look(look(osd={"material": {"tint_light": "#FFFFFF20"}})))
        self.assertTrue(check_look(look(osd={"material": {"tint_light": "white"}})))
        three = [[1, 1, 1, 0.1], [1, 1, 1, 0.2], "#FFFFFF80"]
        self.assertEqual(check_look(look(dock={"material": {"tint_light": three}})), [])
        self.assertTrue(check_look(look(osd={"material": {"tint_light": three}})))


class PackTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)

    def tearDown(self):
        self.directory.cleanup()

    def pack(self, author="someone", name="test", content=None, preview=PREVIEW):
        folder = self.root / "packs" / author / name
        folder.mkdir(parents=True)
        (folder / "look.json").write_text(json.dumps(content or look()))
        if preview is not None:
            (folder / "preview.png").write_bytes(preview)
        return folder

    def test_valid_pack(self):
        self.assertEqual(check_pack(self.pack()), [])

    def test_author_must_match(self):
        folder = self.pack(author="someone")
        self.assertEqual(check_pack(folder, "Someone"), [])
        self.assertTrue(check_pack(folder, "other"))

    def test_extra_files_fail(self):
        folder = self.pack()
        (folder / "run.sh").write_text("echo")
        self.assertTrue(check_pack(folder))

    def icons(self, name="icons", files=None, **members):
        content = look(controlcenter=dict({"icons": "pack"}, **members))
        folder = self.pack(name=name, content=content)
        for path, text in (files if files is not None else {"icons/dark/camera.svg": SVG}).items():
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_text(text)
        return folder

    def test_a_pack_may_bring_icons(self):
        files = {"icons/dark/camera.svg": SVG, "icons/light/camera.svg": SVG, "icons/dark/network-wireless.svg": SVG,
                 "icons/power-profile-power-saver.svg": SVG, "icons/power-profile-balanced.svg": SVG}
        self.assertEqual(check_pack(self.icons(files=files)), [])

    def test_icons_need_the_key_and_the_key_needs_icons(self):
        self.assertTrue(check_pack(self.icons(name="a", files={})))
        folder = self.pack(name="b")
        (folder / "icons" / "dark").mkdir(parents=True)
        (folder / "icons" / "dark" / "camera.svg").write_text(SVG)
        self.assertTrue(check_pack(folder))
        empty = self.icons(name="c", files={})
        (empty / "icons").mkdir()
        self.assertTrue(check_pack(empty))

    def test_icons_are_named_svg_files_in_their_places(self):
        self.assertTrue(check_pack(self.icons(name="a", files={"icons/dark/rocket.svg": SVG})))
        self.assertTrue(check_pack(self.icons(name="b", files={"icons/camera.svg": SVG})))
        self.assertTrue(check_pack(self.icons(name="c", files={"icons/dark/power-profile-balanced.svg": SVG})))
        self.assertTrue(check_pack(self.icons(name="d", files={"icons/dark/camera.png": SVG})))
        self.assertTrue(check_pack(self.icons(name="e", files={"icons/big/camera.svg": SVG})))
        self.assertTrue(check_pack(self.icons(name="f", files={"icons/dark/more/camera.svg": SVG})))
        self.assertTrue(check_pack(self.icons(name="g", files={"icons/dark/camera.svg": SVG + " " * 70000})))
        executable = self.icons(name="h")
        (executable / "icons" / "dark" / "camera.svg").chmod(0o755)
        self.assertTrue(check_pack(executable))
        linked = self.icons(name="i")
        (linked / "icons" / "light").mkdir()
        (linked / "icons" / "light" / "camera.svg").symlink_to(linked / "icons" / "dark" / "camera.svg")
        self.assertTrue(check_pack(linked))
        folder = self.pack(name="j", content=look(controlcenter={"icons": "pack"}))
        (folder / "icons").write_text(SVG)
        self.assertTrue(check_pack(folder))

    def test_an_icon_only_draws(self):
        self.assertIsNone(check_svg(SVG.encode()))
        gradient = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">'
                    '<defs><linearGradient id="a"><stop offset="0" stop-color="#fff"/></linearGradient></defs>'
                    '<circle cx="8" cy="8" r="6" fill="url(#a)" style="opacity:0.9"/><use xlink:href="#a"/></svg>')
        self.assertIsNone(check_svg(gradient.encode()))
        open_tag = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">'
        for body in ('<script>alert(1)</script>', '<image href="data:image/png;base64,AAAA"/>',
                     '<foreignObject/>', '<style>@import url(x.css);</style>', '<a href="https://example.org"/>',
                     '<use xlink:href="https://example.org/a.svg#b"/>', '<use href="other.svg#b"/>',
                     '<path d="M0 0" onclick="x()"/>', '<path d="M0 0" fill="url(https://example.org/p)"/>',
                     '<path d="M0 0" style="fill: url( other.svg#p )"/>', '<text>hi</text>',
                     '<path xmlns="http://example.org/other" d="M0 0"/>'):
            self.assertIsNotNone(check_svg((open_tag + body + "</svg>").encode()), body)
        self.assertIsNotNone(check_svg(b'<svg viewBox="0 0 16 16"/>'))
        self.assertIsNotNone(check_svg(b'<html xmlns="http://www.w3.org/2000/svg"/>'))
        self.assertIsNotNone(check_svg(b'<svg xmlns="http://www.w3.org/2000/svg">'))
        self.assertIsNotNone(check_svg(b"\xff\xfe"))
        bomb = ('<!DOCTYPE svg [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;">]>'
                '<svg xmlns="http://www.w3.org/2000/svg"><title>&b;</title></svg>')
        self.assertIsNotNone(check_svg(bomb.encode()))
        self.assertIsNotNone(check_svg(('<?xml-stylesheet href="a.css"?>' + SVG).encode()))

    def test_preview_rules(self):
        self.assertTrue(check_pack(self.pack(name="a", preview=None)))
        self.assertTrue(check_pack(self.pack(name="b", preview=png(640, 400))))
        self.assertTrue(check_pack(self.pack(name="c", preview=PREVIEW[:-20])))
        self.assertTrue(check_pack(self.pack(name="d", preview=b"GIF89a")))

    def test_png_size(self):
        self.assertEqual(png_size(PREVIEW), (1280, 800))
        self.assertIsNone(png_size(PREVIEW[:100]))

    def test_index(self):
        self.pack(author="someone", name="one")
        self.pack(author="someone", name="broken", content={"schema": 1})
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        output = self.root / "index.json"
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_index.py"), "--root", str(self.root),
                        "--output", str(output)], check=True, capture_output=True)
        index = json.loads(output.read_text())
        self.assertEqual(index["format"], 1)
        self.assertEqual([entry["id"] for entry in index["looks"]], ["someone/one"])
        entry = index["looks"][0]
        self.assertEqual(entry["look"], "packs/someone/one/look.json")
        self.assertEqual(len(entry["look_sha256"]), 64)
        self.assertNotIn("icons", entry)

    def test_index_lists_a_packs_icons(self):
        self.icons(name="drawn", files={"icons/dark/camera.svg": SVG, "icons/power-profile-balanced.svg": SVG})
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        output = self.root / "index.json"
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_index.py"), "--root", str(self.root),
                        "--output", str(output)], check=True, capture_output=True)
        entry = json.loads(output.read_text())["looks"][0]
        self.assertEqual([icon["name"] for icon in entry["icons"]], ["icons/dark/camera.svg", "icons/power-profile-balanced.svg"])
        self.assertEqual(entry["icons"][0]["path"], "packs/someone/drawn/icons/dark/camera.svg")
        self.assertEqual(len(entry["icons"][0]["sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
