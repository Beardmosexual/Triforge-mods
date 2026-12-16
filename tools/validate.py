#!/usr/bin/env python3
"""Checks the catalogue's entries (mods/<Id>.json). Run on every pull request, and by authors before they open one.

    python tools/validate.py [--root <catalogue folder>] [--base-root <folder of the main branch>]
                             [--no-download] [--allow-local] [mods/<Id>.json ...]

What is checked:
  * each entry: its fields and their types; its id is the file's name, well formed and not reserved; https addresses only;
  * each version: its number, API, dependencies, SHA-256, size and date; no version listed twice;
  * with --base-root (the main branch as a folder): no entry disappears, no id changes its author, and a version
    already published keeps its address, SHA-256, size, API and dependencies - published versions are never replaced;
    index.json is not edited by hand;
  * each NEW version (all of them without --base-root): its .tfmod is downloaded (never more than 200 MB), its size and
    SHA-256 compared with the entry, and its mod.json read FROM THE ZIP: id, version, api and dependencies must be
    the entry's; every file it lists must be in the package with the SHA-256 it says; no ROM or game data in it.

A package is only ever read as data (a zip and a JSON text): nothing in it is unpacked to disk, imported or run.

--allow-local (tests only) accepts http://127.0.0.1 addresses. --no-download skips the packages.
Exit code: 0 when everything is right, 1 otherwise (one line a problem).

Python 3, standard library only.
"""
import argparse
import hashlib
import io
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalog  # noqa: E402

MAX_MANIFEST = 1024 * 1024               # a package's mod.json
MAX_UNPACKED = 1024 * 1024 * 1024        # everything a package holds, once unpacked
MAX_ZIP_ENTRIES = 20000
FORBIDDEN_EXTENSIONS = (".sfc", ".smc", ".swc", ".fig")
FORBIDDEN_NAMES = ("zelda3_assets.dat", "zelda3.sfc")

ENTRY_FIELDS = {
    "id": str, "name": str, "author": str, "description": str, "website": str, "repository": str, "license": str,
    "tags": list, "icon": str, "banner": str, "screenshots": list, "versions": list,
}
ENTRY_REQUIRED = ("id", "name", "author", "description", "license", "versions")
VERSION_FIELDS = {
    "version": str, "api": str, "dependencies": list, "url": str, "sha256": str, "size": int, "date": str, "changes": str,
}
VERSION_REQUIRED = ("version", "api", "url", "sha256", "size", "date")
TEXT_LIMITS = {"name": 80, "author": 80, "description": 4000, "license": 80, "changes": 8000}


class Problems:
    def __init__(self):
        self.lines = []

    def add(self, where, text):
        self.lines.append("%s: %s" % (where, text))


def address_ok(url, allow_local):
    """Whether an address is https (or, for the tests, http on this computer itself)."""
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    if parts.scheme == "https" and parts.hostname:
        return True
    return bool(allow_local and parts.scheme == "http" and parts.hostname == "127.0.0.1")


def check_fields(where, data, fields, required, problems):
    ok = True
    for name in required:
        if name not in data:
            problems.add(where, 'the field "%s" is missing' % name)
            ok = False
    for name, value in data.items():
        if name not in fields:
            problems.add(where, 'unknown field "%s"' % name)
            ok = False
        elif type(value) is not fields[name]:   # (bool is not an int here)
            problems.add(where, 'the field "%s" must be %s' % (name, {str: "a text", list: "a list", int: "a whole number"}[fields[name]]))
            ok = False
        elif name in TEXT_LIMITS and len(value) > TEXT_LIMITS[name]:
            problems.add(where, 'the field "%s" is too long (%d characters at most)' % (name, TEXT_LIMITS[name]))
            ok = False
    return ok


def check_entry(path, where, allow_local, problems):
    """An entry file checked on its own. Returns the entry, or None when it cannot be read at all."""
    try:
        entry = catalog.read_entry(path)
    except ValueError as e:
        problems.add(where, str(e))
        return None
    if not check_fields(where, entry, ENTRY_FIELDS, ENTRY_REQUIRED, problems):
        return None

    mod_id = entry["id"]
    name = os.path.splitext(os.path.basename(path))[0]
    if not catalog.ID.match(mod_id):
        problems.add(where, 'the id "%s" is not well formed (a letter, then letters, digits or _; 64 characters at most)' % mod_id)
    elif mod_id.lower() in catalog.RESERVED:
        problems.add(where, 'the id "%s" is reserved' % mod_id)
    if name != mod_id:
        problems.add(where, 'the file must be named after the id: mods/%s.json' % mod_id)
    for field in ("name", "author", "description", "license"):
        if not entry[field].strip():
            problems.add(where, 'the field "%s" is empty' % field)

    for field in ("website", "repository", "icon", "banner"):
        if field in entry and not address_ok(entry[field], allow_local):
            problems.add(where, 'the field "%s" must be an https address' % field)
    for i, shot in enumerate(entry.get("screenshots", [])):
        if not isinstance(shot, str) or not address_ok(shot, allow_local):
            problems.add(where, "screenshot %d must be an https address" % (i + 1))
    if len(entry.get("screenshots", [])) > 12:
        problems.add(where, "12 screenshots at most")
    tags = entry.get("tags", [])
    if len(tags) > 8:
        problems.add(where, "8 tags at most")
    for tag in tags:
        if not isinstance(tag, str) or not tag.strip() or len(tag) > 24 or tag != tag.strip().lower():
            problems.add(where, 'the tag "%s" must be a short text in lower case' % tag)

    if not entry["versions"]:
        problems.add(where, "no version listed")
    seen = set()
    for i, version in enumerate(entry["versions"]):
        at = "%s, version %d" % (where, i + 1)
        if not isinstance(version, dict):
            problems.add(at, "must be an object")
            continue
        if not check_fields(at, version, VERSION_FIELDS, VERSION_REQUIRED, problems):
            continue
        at = "%s, version %s" % (where, version["version"])
        if not catalog.VERSION.match(version["version"]):
            problems.add(at, 'the version must be numbers, as "1.2.0"')
            continue
        key = catalog.version_key(version["version"])
        if key in seen:
            problems.add(at, "listed twice")
        seen.add(key)
        if not catalog.API.match(version["api"]):
            problems.add(at, 'the api must be two numbers, as "14.0"')
        for dependency in version.get("dependencies", []):
            if not isinstance(dependency, str) or not catalog.DEPENDENCY.match(dependency):
                problems.add(at, 'the dependency "%s" must be an id, or an id and its least version ("Other>=1.0")' % dependency)
        if not address_ok(version["url"], allow_local):
            problems.add(at, "the url must be an https address")
        elif not urllib.parse.urlsplit(version["url"]).path.lower().endswith(".tfmod"):
            problems.add(at, "the url must be the address of a .tfmod file")
        if not catalog.SHA256.match(version["sha256"]):
            problems.add(at, "the sha256 must be 64 hexadecimal digits in lower case")
        if version["size"] <= 0 or version["size"] > catalog.MAX_PACKAGE:
            problems.add(at, "the size must be the file's size in bytes (200 MB at most)")
        if not catalog.DATE.match(version["date"]):
            problems.add(at, 'the date must be as "2026-12-24"')
    return entry


def published(version):
    """What may never change of a version once it is published."""
    return (version.get("url"), version.get("sha256"), version.get("size"), version.get("api"),
            sorted(version.get("dependencies", [])))


def check_against_base(root, base_root, entries, problems):
    """What the main branch already lists stays: returns the (id, version) pairs that are new."""
    base = {}
    for path in catalog.entry_files(base_root):
        try:
            entry = catalog.read_entry(path)
        except ValueError:
            continue   # (the main branch itself is not judged here)
        if isinstance(entry.get("id"), str):
            base[entry["id"].lower()] = entry
    current = {e["id"].lower(): (where, e) for where, e in entries}
    new = set()
    for key, old in base.items():
        if key not in current:
            # (an entry that could not be read at all was already reported)
            if os.path.isfile(os.path.join(root, "mods", old["id"] + ".json")):
                continue
            problems.add("mods/%s.json" % old["id"], "an entry of the catalogue may not be removed")
            continue
        where, entry = current[key]
        if entry["id"] != old["id"]:
            problems.add(where, 'the id is "%s" in the catalogue: its case may not change' % old["id"])
        if entry.get("author") != old.get("author"):
            problems.add(where, 'this id belongs to "%s": its author may not change' % old.get("author"))
        now = {}
        for v in entry["versions"]:
            if isinstance(v, dict) and isinstance(v.get("version"), str) and catalog.VERSION.match(v["version"]):
                now[catalog.version_key(v["version"])] = v
        for v in old.get("versions", []):
            try:
                vkey = catalog.version_key(v["version"])
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
            if vkey not in now:
                problems.add(where, "version %s is published: it may not be removed" % v["version"])
            elif published(now[vkey]) != published(v):
                problems.add(where, "version %s is published: its url, sha256, size, api and dependencies may not change "
                                    "(publish a new version instead)" % v["version"])
    for key, (where, entry) in current.items():
        old_versions = set()
        for v in base.get(key, {}).get("versions", []):
            try:
                old_versions.add(catalog.version_key(v["version"]))
            except (KeyError, TypeError, ValueError, AttributeError):
                pass
        for v in entry["versions"]:
            if isinstance(v, dict) and isinstance(v.get("version"), str) and catalog.VERSION.match(v["version"]):
                if catalog.version_key(v["version"]) not in old_versions:
                    new.add((key, catalog.version_key(v["version"])))

    # index.json is built by the catalogue itself when a pull request is merged
    ours, theirs = os.path.join(root, "index.json"), os.path.join(base_root, "index.json")
    if os.path.isfile(theirs):
        same = os.path.isfile(ours) and open(ours, "rb").read() == open(theirs, "rb").read()
        if not same:
            problems.add("index.json", "this file is built by the catalogue: leave it as it is")
    return new


class OnlyAllowed(urllib.request.HTTPRedirectHandler):
    """A download sent elsewhere is followed only to an address that is allowed too."""

    def __init__(self, allow_local):
        self.allow_local = allow_local

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not address_ok(newurl, self.allow_local):
            raise urllib.error.URLError("sent to an address that is not https")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(url, limit, allow_local):
    """A file's bytes, never more than limit. Raises ValueError with what is wrong."""
    opener = urllib.request.build_opener(OnlyAllowed(allow_local))
    request = urllib.request.Request(url, headers={"User-Agent": "Triforge-mods-validate"})
    try:
        with opener.open(request, timeout=60) as response:
            announced = response.headers.get("Content-Length")
            if announced and announced.isdigit() and int(announced) > limit:
                raise ValueError("the file is bigger than the entry says")
            chunks, total = [], 0
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > limit:
                    raise ValueError("the file is bigger than the entry says")
                chunks.append(chunk)
            return b"".join(chunks)
    except (urllib.error.URLError, OSError) as e:
        raise ValueError("the file could not be downloaded (%s)" % getattr(e, "reason", e))


def read_bounded(archive, info, limit):
    """A zip entry's bytes, counted as they come (what the zip says of its sizes is not trusted)."""
    data = bytearray()
    with archive.open(info) as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                return bytes(data)
            data.extend(chunk)
            if len(data) > limit:
                raise ValueError("%s is too big" % info.filename)


def check_package(at, entry, version, allow_local, problems):
    """A version's .tfmod downloaded and read as data: it must be what the entry says."""
    size = version["size"]
    try:
        data = download(version["url"], min(size, catalog.MAX_PACKAGE), allow_local)
    except ValueError as e:
        problems.add(at, str(e))
        return
    if len(data) != size:
        problems.add(at, "the file weighs %d bytes, the entry says %d" % (len(data), size))
        return
    digest = hashlib.sha256(data).hexdigest()
    if digest != version["sha256"]:
        problems.add(at, "the file's SHA-256 is %s, the entry says %s" % (digest, version["sha256"]))
        return
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        problems.add(at, "the file is not a .tfmod (not a zip)")
        return
    with archive:
        infos = [i for i in archive.infolist() if not i.is_dir()]
        if len(infos) > MAX_ZIP_ENTRIES:
            problems.add(at, "the package holds too many files")
            return
        names = {}
        for info in infos:
            name = info.filename
            if name.startswith("/") or "\\" in name or ":" in name or ".." in name.split("/"):
                problems.add(at, 'the package holds a file outside its folder: "%s"' % name)
                return
            lower = name.lower()
            if lower.endswith(FORBIDDEN_EXTENSIONS) or lower.rsplit("/", 1)[-1] in FORBIDDEN_NAMES:
                problems.add(at, 'the package holds a ROM or the game\'s data ("%s"): a mod never ships them' % name)
                return
            names[name] = info
        if "mod.json" not in names:
            problems.add(at, "the package has no mod.json")
            return
        try:
            manifest = json.loads(read_bounded(archive, names["mod.json"], MAX_MANIFEST).decode("utf-8"))
        except (ValueError, UnicodeDecodeError, zipfile.BadZipFile, OSError) as e:
            problems.add(at, "the package's mod.json cannot be read (%s)" % e)
            return
        if not isinstance(manifest, dict):
            problems.add(at, "the package's mod.json is not an object")
            return
        if manifest.get("id") != entry["id"]:
            problems.add(at, 'the package says its id is "%s"' % manifest.get("id"))
        said = manifest.get("version")
        if not isinstance(said, str) or not catalog.VERSION.match(said) \
                or catalog.version_key(said) != catalog.version_key(version["version"]):
            problems.add(at, 'the package says its version is "%s"' % said)
        if manifest.get("api") != version["api"]:
            problems.add(at, 'the package says its api is "%s", the entry says "%s"' % (manifest.get("api"), version["api"]))
        needs = manifest.get("dependencies") or []
        if not isinstance(needs, list) or sorted(map(str, needs)) != sorted(version.get("dependencies", [])):
            problems.add(at, "the package's dependencies are %s, the entry says %s"
                         % (json.dumps(needs), json.dumps(version.get("dependencies", []))))
        # every file the package lists is in it, as listed (the game refuses the package otherwise)
        files = manifest.get("files")
        if not isinstance(files, dict) or not files:
            problems.add(at, "the package's mod.json lists no file")
            return
        left = MAX_UNPACKED
        for name, listed in files.items():
            if name not in names:
                problems.add(at, 'the package lists "%s", which is not in it' % name)
                return
            try:
                content = read_bounded(archive, names[name], left)
            except (ValueError, zipfile.BadZipFile, OSError) as e:
                problems.add(at, 'the package\'s file "%s" cannot be read (%s)' % (name, e))
                return
            left -= len(content)
            if hashlib.sha256(content).hexdigest() != str(listed).lower():
                problems.add(at, 'the package\'s file "%s" is not the one its mod.json lists' % name)
                return
        extra = sorted(set(names) - set(files) - {"mod.json"})
        if extra:
            problems.add(at, 'the package holds a file its mod.json does not list: "%s"' % extra[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    here = os.path.dirname(os.path.abspath(__file__))
    parser.add_argument("--root", default=os.path.join(here, ".."), help="the catalogue's folder to check")
    parser.add_argument("--base-root", help="the catalogue's main branch, as a folder: what is published there stays")
    parser.add_argument("--no-download", action="store_true", help="do not download the packages")
    parser.add_argument("--allow-local", action="store_true", help="tests only: accept http://127.0.0.1 addresses")
    parser.add_argument("files", nargs="*", help="only these entry files (default: every mods/*.json)")
    args = parser.parse_args()
    root = os.path.abspath(args.root)
    problems = Problems()

    folder = os.path.join(root, "mods")
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if name != ".gitkeep" and (not name.endswith(".json") or os.path.isdir(os.path.join(folder, name))):
                problems.add("mods/" + name, "only <Id>.json files belong in mods/")
    paths = [os.path.abspath(f) for f in args.files] if args.files else catalog.entry_files(root)

    entries = []
    for path in paths:
        where = os.path.relpath(path, root).replace(os.sep, "/")
        entry = check_entry(path, where, args.allow_local, problems)
        if entry is not None:
            entries.append((where, entry))

    # an id is a folder on every player's computer: no two that differ only by their case
    by_id = {}
    for path in catalog.entry_files(root):
        key = os.path.splitext(os.path.basename(path))[0].lower()
        if key in by_id:
            problems.add("mods/" + os.path.basename(path), 'the id is taken by mods/%s' % by_id[key])
        by_id[key] = os.path.basename(path)

    new = None
    if args.base_root:
        new = check_against_base(root, os.path.abspath(args.base_root), entries, problems)

    if not args.no_download and not problems.lines:
        for where, entry in entries:
            for version in entry["versions"]:
                key = (entry["id"].lower(), catalog.version_key(version["version"]))
                if new is None or key in new:
                    print("checking %s %s ..." % (entry["id"], version["version"]), flush=True)
                    check_package("%s, version %s" % (where, version["version"]), entry, version, args.allow_local, problems)

    for line in problems.lines:
        print("ERROR " + line)
    if problems.lines:
        print("%d problem%s" % (len(problems.lines), "" if len(problems.lines) == 1 else "s"))
        return 1
    print("OK: %d entr%s checked" % (len(entries), "y" if len(entries) == 1 else "ies"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
