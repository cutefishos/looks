#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Reion Wong <reionwong@gmail.com>
# SPDX-License-Identifier: BSD-3-Clause

"""Checks look packs: every pack, or the folders given."""

import argparse
import sys
from pathlib import Path

from looklib import check_pack


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="*", help="packs/<author>/<name> folders; all when none")
    parser.add_argument("--author", help="the pull request author, who may only change their own packs")
    parser.add_argument("--root", default=".", help="repository root")
    args = parser.parse_args()

    root = Path(args.root)
    folders = [Path(folder) for folder in args.folders] or sorted(root.glob("packs/*/*"))
    errors = []
    for folder in folders:
        if folder.is_dir():
            errors += check_pack(folder, args.author)
        elif folder.exists():
            errors.append(f"{folder}: packs/<author>/<name> must be a folder")
    for stray in sorted(root.glob("packs/*")):
        if not stray.is_dir():
            errors.append(f"{stray}: only folders belong under packs/")
    for error in errors:
        print(error, file=sys.stderr)
    print(f"{len(folders)} pack(s) checked, {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
