#!/usr/bin/env python3
"""Publishes the packages a merged pull request put in incoming/: run by the catalogue itself (.github/workflows/publish.yml).

    python tools/publish.py --repo <owner/name> --owner <GitHub account>
    python tools/publish.py --owner <account> --assets-dir <folder> --base-url <address>    (tests: no GitHub)

For each package of incoming/, checked again first (tools/validate.py's rules; nothing is published when one is wrong):
  * a release of this repository, tagged <Id>-<version>, holds the package and its pictures: what players download,
    at an address that never changes;
  * mods/<Id>.json gets the version (its address, SHA-256, size, API, dependencies, date, what changed), and the mod's
    name, author, description, license, website, tags and pictures from its newest version; the GitHub account that
    proposed it is the id's owner the first time;
  * the package leaves incoming/.
Then tools/build_index.py makes index.json again. Nothing in a package is ever run: it is read as a zip and JSON.

Python 3, standard library only (and the gh command, on GitHub).
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalog  # noqa: E402


def gh(*args, check=True):
    return subprocess.run(["gh", *args], check=check, capture_output=True, text=True)


def release(repo, tag, title, notes, files):
    """A release of the catalogue holding these files. One left by a publishing that stopped half way (its version
    not in any entry) is made again."""
    if gh("release", "view", tag, "--repo", repo, check=False).returncode == 0:
        gh("release", "delete", tag, "--repo", repo, "--yes", "--cleanup-tag")
    gh("release", "create", tag, *files, "--repo", repo, "--title", title, "--notes", notes or title, "--latest=false")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    here = os.path.dirname(os.path.abspath(__file__))
    parser.add_argument("--root", default=os.path.join(here, ".."), help="the catalogue's folder")
    parser.add_argument("--repo", help="the catalogue's GitHub repository (owner/name)")
    parser.add_argument("--owner", required=True, help="the GitHub account that proposed the packages")
    parser.add_argument("--assets-dir", help="tests: copy the files there instead of making releases")
    parser.add_argument("--base-url", help="tests: the address the --assets-dir folder is served at")
    args = parser.parse_args()
    root = os.path.abspath(args.root)
    if not catalog.LOGIN.match(args.owner):
        raise SystemExit("ERROR the account %r is not a GitHub account" % args.owner)
    if not args.repo and not (args.assets_dir and args.base_url):
        raise SystemExit("ERROR give --repo, or --assets-dir and --base-url")

    paths = catalog.incoming_files(root)
    if not paths:
        print("nothing to publish")
        return 0

    # everything checked before anything is published
    catalogue = catalog.entries_by_id(root)
    packages, problems, seen = [], [], set()
    for path in paths:
        with open(path, "rb") as f:
            data = f.read()
        package, found = catalog.read_package(data)
        found += catalog.check_against_catalogue(package, args.owner, catalogue)
        if not found:
            key = (package.id.lower(), package.version)
            if key in seen:
                found.append("the same version twice")
            seen.add(key)
        problems += ["%s: %s" % (os.path.basename(path), p) for p in found]
        packages.append((path, package))
    if problems:
        for line in problems:
            print("ERROR " + line)
        return 1

    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    for path, package in packages:
        m = package.manifest
        tag = "%s-%s" % (package.id, package.version)
        if args.repo:
            base = "https://github.com/%s/releases/download/%s/" % (args.repo, tag)
        else:
            base = args.base_url.rstrip("/") + "/" + tag + "/"
        work = tempfile.mkdtemp()
        try:
            files = {}
            name = "%s.tfmod" % tag
            shutil.copyfile(path, os.path.join(work, name))
            files["package"] = name
            pictures = []
            if isinstance(m.get("icon"), str) and m["icon"] in package.pictures:
                pictures.append(("icon", m["icon"], "icon"))
            if isinstance(m.get("banner"), str) and m["banner"] in package.pictures:
                pictures.append(("banner", m["banner"], "banner"))
            for i, shot in enumerate(m.get("screenshots") or []):
                if shot in package.pictures:
                    pictures.append(("screenshot", shot, "screenshot-%d" % (i + 1)))
            urls = {"screenshots": []}
            for kind, inside, out in pictures:
                out += os.path.splitext(inside)[1].lower()
                with open(os.path.join(work, out), "wb") as f:
                    f.write(package.pictures[inside])
                if kind == "screenshot":
                    urls["screenshots"].append(base + out)
                else:
                    urls[kind] = base + out
            names = sorted(os.listdir(work))
            if args.repo:
                release(args.repo, tag, "%s %s" % (m["name"].strip(), package.version), m.get("changes"),
                        [os.path.join(work, n) for n in names])
            else:
                target = os.path.join(args.assets_dir, tag)
                os.makedirs(target, exist_ok=True)
                for n in names:
                    shutil.copyfile(os.path.join(work, n), os.path.join(target, n))
        finally:
            shutil.rmtree(work, ignore_errors=True)

        # the entry
        entry_path = os.path.join(root, "mods", package.id + ".json")
        entry = catalog.read_entry(entry_path) if os.path.isfile(entry_path) else {"id": package.id, "owner": args.owner, "versions": []}
        version = {
            "version": package.version,
            "api": m["api"],
            "dependencies": list(m.get("dependencies") or []),
            "url": base + files["package"],
            "sha256": package.sha256,
            "size": package.size,
            "date": today,
        }
        if isinstance(m.get("changes"), str) and m["changes"].strip():
            version["changes"] = m["changes"].strip()
        newest = all(catalog.version_key(v["version"]) < catalog.version_key(package.version) for v in entry["versions"])
        if newest:   # what the mod says of itself: from its newest version
            for field in ("name", "author", "description", "license"):
                entry[field] = m[field].strip()
            for field in ("website", "icon", "banner"):
                entry.pop(field, None)
            if isinstance(m.get("website"), str) and m["website"].strip():
                entry["website"] = m["website"].strip()
            entry["tags"] = sorted({t.strip().lower() for t in (m.get("tags") or [])})
            for field in ("icon", "banner"):
                if field in urls:
                    entry[field] = urls[field]
            entry["screenshots"] = urls["screenshots"]
        entry["versions"] = sorted(entry["versions"] + [version], key=lambda v: catalog.version_key(v["version"]), reverse=True)
        order = ["id", "name", "author", "owner", "description", "website", "license", "tags", "icon", "banner",
                 "screenshots", "versions"]
        entry = {k: entry[k] for k in order if k in entry}
        os.makedirs(os.path.dirname(entry_path), exist_ok=True)
        with open(entry_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(entry, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.remove(path)
        catalogue[package.id.lower()] = entry
        print("published %s %s (%s)" % (package.id, package.version, version["url"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
