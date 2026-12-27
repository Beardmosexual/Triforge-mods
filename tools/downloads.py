#!/usr/bin/env python3
"""Counts how many times each mod was downloaded, for the launcher's Browse page.

    python tools/downloads.py --repo <owner/name> [--root <catalogue folder>]

Every version of a mod is a release of this repository, tagged <Id>-<version>. A mod's number is the downloads of its packages
(.tfmod) in all of them, first installs and updates alike. GitHub keeps that number and nothing else: who downloads is not known.
Written in downloads.json = { "<Id>": <number>, ... }, that tools/build_index.py puts in index.json.

Python 3, standard library only (and the gh command, on GitHub).
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalog  # noqa: E402

FILE = "downloads.json"
COUNTED = '.[] | select(.draft | not) | [.tag_name, ([.assets[] | select(.name | endswith(".tfmod")) | .download_count] | add // 0)] | @json'


def count(lines, ids):
    """The number of each mod, from the releases ('["<Id>-<version>", <number>]', one a line)."""
    known = {i.lower(): i for i in ids}
    numbers = {i: 0 for i in ids}
    for line in lines:
        tag, number = json.loads(line)
        mod = known.get(tag.rpartition("-")[0].lower())
        if mod:
            numbers[mod] += number
    return numbers


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--repo", required=True, help="the repository of the releases (owner/name)")
    parser.add_argument("--root", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."),
                        help="the catalogue's folder (default: the one this script is in)")
    args = parser.parse_args()
    root = os.path.abspath(args.root)
    said = subprocess.run(["gh", "api", "--paginate", "repos/%s/releases?per_page=100" % args.repo, "--jq", COUNTED],
                          check=True, capture_output=True, text=True, encoding="utf-8").stdout
    ids = [os.path.basename(p)[:-len(".json")] for p in catalog.entry_files(root)]
    numbers = count([line for line in said.splitlines() if line.strip()], ids)
    with open(os.path.join(root, FILE), "w", encoding="utf-8", newline="\n") as f:
        json.dump(numbers, f, indent=2)
        f.write("\n")
    print("downloads.json written: %d downloads, %d mods" % (sum(numbers.values()), len(numbers)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
