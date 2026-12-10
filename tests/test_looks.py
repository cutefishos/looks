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

from looklib import check_look, check_pack, png_size  # noqa: E402


def png(width, height):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\0" + b"\x80" * (width * 3) for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


PREVIEW = png(1280, 800)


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


if __name__ == "__main__":
    unittest.main()
