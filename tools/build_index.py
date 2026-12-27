#!/usr/bin/env python3
"""Builds index.json, the one file the Triforge launcher reads, from every mods/<Id>.json.

    python tools/build_index.py [--root <catalogue folder>] [--check]

index.json = { "format": 1, "updated": "<UTC time>", "mods": [ ...every entry, sorted by id... ] }
Each version list is sorted newest first, and each entry has its number of downloads when downloads.json tells it
(tools/downloads.py). "updated" only changes when something else does, so building twice gives the same file. With --check nothing is written: the exit code is 1 when index.json is not up to date.

Python 3, standard library only.
"""
import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalog  # noqa: E402


def downloads(root):
    """The downloads counted for each mod; none when they are not known: the catalogue goes without them."""
    try:
        with open(os.path.join(root, "downloads.json"), encoding="utf-8") as f:
            said = json.load(f)
    except (ValueError, OSError):
        return {}
    return {k: n for k, n in said.items() if type(n) is int and n >= 0} if isinstance(said, dict) else {}


def build(root):
    mods = []
    counted = downloads(root)
    for path in catalog.entry_files(root):
        try:
            entry = catalog.read_entry(path)
        except ValueError as e:
            raise SystemExit("%s: %s" % (os.path.relpath(path, root), e))
        versions = entry.get("versions")
        if isinstance(versions, list):
            try:
                entry["versions"] = sorted(versions, key=lambda v: catalog.version_key(v["version"]), reverse=True)
            except (KeyError, TypeError, ValueError):
                raise SystemExit("%s: a version is not well formed (run tools/validate.py)" % os.path.relpath(path, root))
        if entry.get("id") in counted:
            entry["downloads"] = counted[entry["id"]]
        mods.append(entry)
    return mods


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."),
                        help="the catalogue's folder (default: the one this script is in)")
    parser.add_argument("--check", action="store_true", help="write nothing; fail when index.json is not up to date")
    args = parser.parse_args()
    root = os.path.abspath(args.root)
    target = os.path.join(root, "index.json")

    mods = build(root)
    before = None
    if os.path.isfile(target):
        try:
            with open(target, encoding="utf-8") as f:
                before = json.load(f)
        except (ValueError, OSError):
            before = None
    same = isinstance(before, dict) and before.get("format") == catalog.FORMAT and before.get("mods") == mods
    if same:
        print("index.json is up to date (%d mods)" % len(mods))
        return 0
    if args.check:
        print("index.json is not up to date: run tools/build_index.py")
        return 1
    index = {
        "format": catalog.FORMAT,
        "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mods": mods,
    }
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print("index.json written (%d mods)" % len(mods))
    return 0


if __name__ == "__main__":
    sys.exit(main())
