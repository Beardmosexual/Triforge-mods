#!/usr/bin/env python3
"""Checks packages before they enter the catalogue. Run on every pull request, and by authors before they open one.

    python tools/validate.py MyMod-1.2.0.tfmod [...]          an author's own check of a package
    python tools/validate.py --pull-request --root <pr> --base-root <main> --owner <GitHub account>
    python tools/validate.py --entries                         the published entries (mods/*.json) well formed

A pull request may only ADD packages, in incoming/: nothing else of the catalogue changes by hand. Each package:
  * is a .tfmod built by the mod's Publish: its mod.json read FROM THE ZIP (id, version, api, name, author,
    description, license...), every file it lists in it with the SHA-256 it says, no other file, no ROM, no game data;
  * its pictures (icon, banner, screenshots) in it, PNG, JPEG, WebP or GIF, 4 MB each at most; 95 MB in all at most;
  * its id is not reserved, and belongs to the GitHub account proposing it (the first to publish an id owns it);
  * its version is not published yet.

Everything is only read as data (a zip and a JSON text): nothing in a package is unpacked to disk, imported or run.
Exit code: 0 when everything is right, 1 otherwise (one line a problem).

Python 3, standard library only.
"""
import argparse
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalog  # noqa: E402

ENTRY_FIELDS = {"id", "name", "author", "owner", "description", "website", "license", "tags", "icon", "banner",
                "screenshots", "versions"}
VERSION_FIELDS = {"version", "api", "dependencies", "url", "sha256", "size", "date", "changes"}


def check_package_file(path, owner, catalogue, problems, where=None):
    """A package file checked on its own and against the catalogue. Returns its Package (None if unreadable)."""
    where = where or os.path.basename(path)
    if os.path.getsize(path) > catalog.MAX_PACKAGE:
        problems.append("%s: it weighs more than 95 MB" % where)
        return None
    with open(path, "rb") as f:
        data = f.read()
    package, found = catalog.read_package(data)
    found += catalog.check_against_catalogue(package, owner, catalogue)
    problems += ["%s: %s" % (where, p) for p in found]
    return package


def tree(root):
    """Every file of a folder (not .git), with its SHA-256."""
    files = {}
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
        for name in names:
            path = os.path.join(folder, name)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            with open(path, "rb") as f:
                files[rel] = hashlib.sha256(f.read()).hexdigest()
    return files


def check_pull_request(root, base_root, owner, problems):
    """A pull request: only packages added in incoming/, each right. Returns how many packages."""
    if not owner or not catalog.LOGIN.match(owner):
        problems.append("the GitHub account proposing the packages is not known")
        return 0
    before, after = tree(base_root), tree(root)
    added = []
    for path in sorted(set(before) | set(after)):
        if before.get(path) == after.get(path):
            continue
        if path not in before and path.startswith(catalog.INCOMING + "/") and path.count("/") == 1 \
                and path.lower().endswith(".tfmod"):
            added.append(path)
        elif path in before and path not in after:
            problems.append("%s: a pull request only adds packages in %s/: it may not remove this file" % (path, catalog.INCOMING))
        else:
            problems.append("%s: a pull request only adds packages (.tfmod) in %s/: this file is written by the "
                            "catalogue itself" % (path, catalog.INCOMING))
    if not added and not problems:
        problems.append("no package added: put your .tfmod in %s/" % catalog.INCOMING)
    catalogue = catalog.entries_by_id(base_root)
    seen = {}
    for rel in added:
        package = check_package_file(os.path.join(root, rel), owner, catalogue, problems, rel)
        if package is not None and isinstance(package.id, str) and "version" in package.manifest:
            key = (package.id.lower(), str(package.manifest["version"]))
            if key in seen:
                problems.append("%s: the same version as %s" % (rel, seen[key]))
            seen[key] = rel
    return len(added)


def check_entries(root, problems):
    """The published entries: what the publishing wrote, still well formed. Returns how many."""
    paths = catalog.entry_files(root)
    folder = os.path.join(root, "mods")
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if name != ".gitkeep" and not name.endswith(".json"):
                problems.append("mods/%s: only <Id>.json files belong in mods/" % name)
    ids = set()
    for path in paths:
        where = "mods/" + os.path.basename(path)
        try:
            entry = catalog.read_entry(path)
        except ValueError as e:
            problems.append("%s: %s" % (where, e))
            continue
        unknown = set(entry) - ENTRY_FIELDS
        if unknown:
            problems.append('%s: unknown field "%s"' % (where, sorted(unknown)[0]))
        mod_id = entry.get("id")
        if not isinstance(mod_id, str) or not catalog.ID.match(mod_id) or os.path.basename(path) != mod_id + ".json":
            problems.append("%s: its id must be the file's name" % where)
            continue
        if mod_id.lower() in ids:
            problems.append("%s: the id is listed twice" % where)
        ids.add(mod_id.lower())
        if not isinstance(entry.get("owner"), str) or not catalog.LOGIN.match(entry["owner"]):
            problems.append("%s: no owner" % where)
        versions = entry.get("versions")
        if not isinstance(versions, list) or not versions:
            problems.append("%s: no version" % where)
            continue
        for v in versions:
            if not isinstance(v, dict) or set(v) - VERSION_FIELDS \
                    or not catalog.VERSION.match(str(v.get("version"))) or not catalog.API.match(str(v.get("api"))) \
                    or not str(v.get("url", "")).startswith("https://") or not catalog.SHA256.match(str(v.get("sha256"))) \
                    or not isinstance(v.get("size"), int) or not catalog.DATE.match(str(v.get("date"))):
                problems.append("%s: version %s is not well formed" % (where, v.get("version") if isinstance(v, dict) else "?"))
    return len(paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    here = os.path.dirname(os.path.abspath(__file__))
    parser.add_argument("--root", default=os.path.join(here, ".."), help="the catalogue's folder")
    parser.add_argument("--pull-request", action="store_true", help="check a pull request: --root against --base-root")
    parser.add_argument("--base-root", help="the catalogue's main branch, as a folder")
    parser.add_argument("--owner", help="the GitHub account proposing the packages")
    parser.add_argument("--entries", action="store_true", help="check the published entries")
    parser.add_argument("packages", nargs="*", help="package files to check")
    args = parser.parse_args()
    root = os.path.abspath(args.root)
    problems = []

    if args.pull_request:
        if not args.base_root:
            parser.error("--pull-request needs --base-root")
        count = check_pull_request(root, os.path.abspath(args.base_root), args.owner, problems)
        what = "%d package%s" % (count, "" if count == 1 else "s")
    elif args.entries:
        count = check_entries(root, problems)
        what = "%d entr%s" % (count, "y" if count == 1 else "ies")
    else:
        if not args.packages:
            parser.error("name the package files to check (or --pull-request, --entries)")
        catalogue = catalog.entries_by_id(root)
        for path in args.packages:
            package = check_package_file(path, args.owner, catalogue, problems)
            if package is not None and package.manifest:
                print("%s: %s %s, API %s, %d bytes, SHA-256 %s, %d picture%s" % (
                    os.path.basename(path), package.id, package.manifest.get("version"), package.manifest.get("api"),
                    package.size, package.sha256, len(package.pictures), "" if len(package.pictures) == 1 else "s"))
        what = "%d package%s" % (len(args.packages), "" if len(args.packages) == 1 else "s")

    for line in problems:
        print("ERROR " + line)
    if problems:
        print("%d problem%s" % (len(problems), "" if len(problems) == 1 else "s"))
        return 1
    print("OK: %s checked" % what)
    return 0


if __name__ == "__main__":
    sys.exit(main())
