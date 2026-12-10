#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Reion Wong <reionwong@gmail.com>
# SPDX-License-Identifier: BSD-3-Clause

"""Writes index.json from the packs folder."""

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from looklib import check_pack, icon_files

FORMAT = 1


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def updated(root, folder):
    """The last commit time of the folder, so the index only changes when a pack does."""
    stamp = subprocess.run(["git", "-C", str(root), "log", "-1", "--format=%cI", "--", str(folder.relative_to(root))],
                           capture_output=True, text=True).stdout.strip()
    if not stamp:
        return None
    return datetime.fromisoformat(stamp).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument("--output", default="index.json")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    looks = []
    for folder in sorted(root.glob("packs/*/*")):
        if not folder.is_dir() or check_pack(folder):
            print(f"skipping {folder.relative_to(root)}: it does not pass validate.py", file=sys.stderr)
            continue
        look = json.loads((folder / "look.json").read_text(encoding="utf-8"))
        relative = folder.relative_to(root).as_posix()
        entry = {
            "id": f"{folder.parent.name}/{folder.name}",
            "name": look["name"],
            "description": look.get("description", ""),
            "author": folder.parent.name,
            "version": look["version"],
            "license": look["license"],
            "schema": look["schema"],
            "look": f"{relative}/look.json",
            "look_sha256": sha256(folder / "look.json"),
            "preview": f"{relative}/preview.png",
            "preview_sha256": sha256(folder / "preview.png"),
            "updated": updated(root, folder),
        }
        # Only for a look that brings its own: each file to fetch beside look.json.
        icons = [{"path": f"{relative}/{path}", "name": path, "sha256": sha256(folder / path)}
                 for path in icon_files(folder)]
        if icons:
            entry["icons"] = icons
        looks.append(entry)
    looks.sort(key=lambda entry: entry["updated"] or "", reverse=True)
    newest = max((entry["updated"] for entry in looks if entry["updated"]), default=None)
    index = {"format": FORMAT, "generated": newest, "looks": looks}
    Path(args.output).write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(looks)} look(s) in {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
