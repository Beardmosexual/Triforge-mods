"""What the catalogue's tools share: where things are, how an entry and a package are read, the rules of an id and
of a version.

A package (.tfmod) is only ever read as data here: a zip and the JSON text inside it. Nothing in it is unpacked to
disk, imported or run.

Python 3, standard library only.
"""
import hashlib
import io
import json
import os
import re
import zipfile

FORMAT = 1

ID = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
# Ids no mod may take: the game's own stores, and the names Windows keeps for its devices (a mod's id is a folder).
RESERVED = {"triforge", "mapevents", "con", "prn", "aux", "nul"} \
    | {"com%d" % n for n in range(1, 10)} | {"lpt%d" % n for n in range(1, 10)}
VERSION = re.compile(r"^\d+\.\d+(\.\d+)?$")
API = re.compile(r"^\d+\.\d+$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DEPENDENCY = re.compile(r"^([A-Za-z][A-Za-z0-9_]{0,63})(>=(\d+\.\d+(\.\d+)?))?$")
LOGIN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")

INCOMING = "incoming"                    # where a pull request puts a package
MAX_PACKAGE = 95 * 1024 * 1024           # GitHub keeps no file over 100 MB in a repository
MAX_ENTRY_FILE = 256 * 1024
MAX_MANIFEST = 1024 * 1024               # a package's mod.json
MAX_UNPACKED = 1024 * 1024 * 1024        # everything a package holds, once unpacked
MAX_ZIP_ENTRIES = 20000
MAX_PICTURE = 4 * 1024 * 1024            # what the launcher reads of a picture
PICTURE_TYPES = (".png", ".jpg", ".jpeg", ".webp", ".gif")
FORBIDDEN_EXTENSIONS = (".sfc", ".smc", ".swc", ".fig")
FORBIDDEN_NAMES = ("zelda3_assets.dat", "zelda3.sfc")
REPLAY = ".tfreplay"                                         # a player's recording: it begins with a saved moment of the game
RECORDING = b"TFREPLAY"                                      # how a replay or a benchmark begins
GAME_TITLES = (b"THE LEGEND OF ZELDA", b"LA LEGENDE DE ZELDA", b"ZELDANODENSETSU")   # what the game's ROM calls itself, at 0x7FC0
GAME_DATA = b"Zelda3_v0"                                     # how the game's data begins
TEXT_LIMITS = {"name": 80, "author": 80, "description": 4000, "license": 80, "changes": 8000, "website": 400}


def version_key(text):
    """A version as numbers, "1.2" being "1.2.0"."""
    parts = [int(n) for n in text.split(".")]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def version_text(text):
    """A version written with its three numbers ("1.2" is "1.2.0")."""
    return ".".join(str(n) for n in version_key(text))


def is_game_file(content):
    """Whether a file is a ROM of the game (with or without a copier's header) or the data made from one, whatever its name."""
    return content.startswith(GAME_DATA) or any(content[at:at + 21].startswith(GAME_TITLES) for at in (0x7FC0, 0x81C0))


def holds_moments(content):
    """Whether a recording holds saved moments of the game, its graphics and sounds included. A benchmark recorded from a new
    game (Triforge 1.0.9 and later) holds none: the buttons pressed, and how that game begins."""
    if not content.startswith(RECORDING):
        return False
    if len(content) <= 8 or content[8] not in (2, 3):         # an older or a newer one: nothing here tells what it holds
        return True
    at = 9
    while at < len(content):                                  # its pieces: a letter, a size on 4 bytes, the piece
        size = int.from_bytes(content[at + 1:at + 5], "little")
        if content[at:at + 1] == b"S" or at + 5 + size > len(content):   # a moment, or a damaged file
            return True
        at += 5 + size
    return False


def entry_files(root):
    """The entry files of a catalogue folder (mods/<Id>.json), sorted by id whatever its case."""
    folder = os.path.join(root, "mods")
    if not os.path.isdir(folder):
        return []
    names = [n for n in os.listdir(folder) if n.endswith(".json")]
    return [os.path.join(folder, n) for n in sorted(names, key=str.lower)]


def incoming_files(root):
    """The packages waiting in incoming/, sorted by name."""
    folder = os.path.join(root, INCOMING)
    if not os.path.isdir(folder):
        return []
    return [os.path.join(folder, n) for n in sorted(os.listdir(folder), key=str.lower) if n.lower().endswith(".tfmod")]


def read_entry(path):
    """An entry file's JSON object. Raises ValueError with what is wrong."""
    if os.path.getsize(path) > MAX_ENTRY_FILE:
        raise ValueError("the file is too big")
    with open(path, "rb") as f:
        raw = f.read()
    try:
        data = json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError:
        raise ValueError("the file is not UTF-8 text")
    except json.JSONDecodeError as e:
        raise ValueError("the file is not valid JSON (line %d: %s)" % (e.lineno, e.msg))
    if not isinstance(data, dict):
        raise ValueError("the file must hold one JSON object")
    return data


def entries_by_id(root):
    """Every entry of a catalogue folder, by its id in lower case (entries that cannot be read are left out)."""
    found = {}
    for path in entry_files(root):
        try:
            entry = read_entry(path)
        except ValueError:
            continue
        if isinstance(entry.get("id"), str):
            found[entry["id"].lower()] = entry
    return found


class Package:
    """A .tfmod read as data: its mod.json, its pictures' bytes, its own SHA-256 and size."""

    def __init__(self):
        self.manifest = {}
        self.pictures = {}      # path in the package -> bytes
        self.sha256 = ""
        self.size = 0

    @property
    def id(self):
        return self.manifest.get("id")

    @property
    def version(self):
        return version_text(self.manifest["version"])


def _read_bounded(archive, info, limit):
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


def _text(manifest, name, required, problems):
    value = manifest.get(name)
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            problems.append('its mod.json has no "%s": set %s in the mod\'s code or its Package folder' % (name, name))
        return
    if not isinstance(value, str):
        problems.append('its mod.json\'s "%s" is not a text' % name)
    elif name in TEXT_LIMITS and len(value) > TEXT_LIMITS[name]:
        problems.append('its "%s" is too long (%d characters at most)' % (name, TEXT_LIMITS[name]))


def read_package(data):
    """A package's bytes read and checked. Returns (Package, problems): a list of plain sentences, empty when right."""
    problems = []
    package = Package()
    package.size = len(data)
    package.sha256 = hashlib.sha256(data).hexdigest()
    if package.size > MAX_PACKAGE:
        return package, ["it weighs more than 95 MB"]
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        return package, ["it is not a .tfmod (not a zip)"]
    with archive:
        infos = [i for i in archive.infolist() if not i.is_dir()]
        if len(infos) > MAX_ZIP_ENTRIES:
            return package, ["it holds too many files"]
        names = {}
        for info in infos:
            name = info.filename
            if name.startswith("/") or "\\" in name or ":" in name or ".." in name.split("/"):
                return package, ['it holds a file outside its folder: "%s"' % name]
            lower = name.lower()
            if lower.endswith(FORBIDDEN_EXTENSIONS) or lower.rsplit("/", 1)[-1] in FORBIDDEN_NAMES:
                return package, ['it holds a ROM or the game\'s data ("%s"): a mod never ships them' % name]
            if lower.endswith(REPLAY):
                return package, ['it holds a replay ("%s"): it keeps saved moments of the game, its graphics and sounds included, '
                                 'so the catalogue takes none. Take it out of the package' % name]
            if name in names:
                return package, ['it holds "%s" twice' % name]
            names[name] = info
        if "mod.json" not in names:
            return package, ["it has no mod.json: build it with the mod's Publish"]
        try:
            manifest = json.loads(_read_bounded(archive, names["mod.json"], MAX_MANIFEST).decode("utf-8"))
        except (ValueError, UnicodeDecodeError, zipfile.BadZipFile, OSError) as e:
            return package, ["its mod.json cannot be read (%s)" % e]
        if not isinstance(manifest, dict):
            return package, ["its mod.json is not an object"]
        package.manifest = manifest

        mod_id = manifest.get("id")
        if not isinstance(mod_id, str) or not ID.match(mod_id):
            problems.append('its id "%s" is not well formed (a letter, then letters, digits or _; 64 at most)' % mod_id)
        elif mod_id.lower() in RESERVED:
            problems.append('its id "%s" is reserved' % mod_id)
        version = manifest.get("version")
        if not isinstance(version, str) or not VERSION.match(version):
            problems.append('its version "%s" is not numbers, as "1.2.0"' % version)
        api = manifest.get("api")
        if not isinstance(api, str) or not API.match(api):
            problems.append('its api "%s" is not two numbers, as "14.0": build it with a Triforge of today' % api)
        for name in ("name", "author", "description", "license"):
            _text(manifest, name, True, problems)
        for name in ("website", "changes"):
            _text(manifest, name, False, problems)
        website = manifest.get("website")
        if isinstance(website, str) and website.strip() and not website.startswith("https://"):
            problems.append("its website must be an https address")
        needs = manifest.get("dependencies") or []
        if not isinstance(needs, list):
            problems.append("its dependencies are not a list")
        else:
            for need in needs:
                if not isinstance(need, str) or not DEPENDENCY.match(need):
                    problems.append('the dependency "%s" must be an id, or an id and its least version ("Other>=1.0")' % need)
        tags = manifest.get("tags") or []
        if not isinstance(tags, list) or len(tags) > 8:
            problems.append("8 tags at most")
        else:
            for tag in tags:
                if not isinstance(tag, str) or not tag.strip() or len(tag) > 24:
                    problems.append('the tag "%s" must be a short word' % tag)

        # every file it lists is in it, as listed (the game refuses the package otherwise), and nothing else
        files = manifest.get("files")
        if not isinstance(files, dict) or not files:
            problems.append("its mod.json lists no file")
            return package, problems
        left = MAX_UNPACKED
        for name, listed in files.items():
            if name not in names:
                problems.append('it lists "%s", which is not in it' % name)
                return package, problems
            try:
                content = _read_bounded(archive, names[name], left)
            except (ValueError, zipfile.BadZipFile, OSError) as e:
                problems.append('its file "%s" cannot be read (%s)' % (name, e))
                return package, problems
            left -= len(content)
            if is_game_file(content):
                return package, ['it holds a ROM or the game\'s data ("%s"): a mod never ships them' % name]
            if holds_moments(content):
                return package, ['it holds a recording with saved moments of the game ("%s"), its graphics and sounds included: the '
                                 'catalogue takes none. Record the benchmark again from a new game, with Triforge 1.0.9 or later' % name]
            if hashlib.sha256(content).hexdigest() != str(listed).lower():
                problems.append('its file "%s" is not the one its mod.json lists' % name)
                return package, problems
        extra = sorted(set(names) - set(files) - {"mod.json"})
        if extra:
            problems.append('it holds a file its mod.json does not list: "%s"' % extra[0])

        # its pictures: what the launcher shows on the Browse page
        wanted = []
        for name in ("icon", "banner"):
            if isinstance(manifest.get(name), str) and manifest[name]:
                wanted.append(manifest[name])
        shots = manifest.get("screenshots") or []
        if not isinstance(shots, list) or len(shots) > 12:
            problems.append("12 screenshots at most")
            shots = []
        wanted += [s for s in shots if isinstance(s, str)]
        for path in wanted:
            if path not in names:
                problems.append('its picture "%s" is not in it' % path)
            elif not path.lower().endswith(PICTURE_TYPES):
                problems.append('its picture "%s" must be PNG, JPEG, WebP or GIF' % path)
            elif names[path].file_size > MAX_PICTURE:
                problems.append('its picture "%s" weighs more than 4 MB' % path)
            else:
                try:
                    package.pictures[path] = _read_bounded(archive, names[path], MAX_PICTURE)
                except (ValueError, zipfile.BadZipFile, OSError) as e:
                    problems.append('its picture "%s" cannot be read (%s)' % (path, e))
    return package, problems


def check_against_catalogue(package, owner, catalogue):
    """What the catalogue already holds decides: the id belongs to the GitHub account that published it first, and a
    published version is never published again. owner: the GitHub account proposing the package (None: not known,
    the author's own check). Returns a list of problems."""
    problems = []
    if not package.id or not ID.match(package.id):
        return problems
    known = catalogue.get(package.id.lower())
    if known is None:
        return problems
    if known.get("id") != package.id:
        problems.append('the id is "%s" in the catalogue: its capitals may not change' % known.get("id"))
    if owner is not None and str(known.get("owner", "")).lower() != owner.lower():
        problems.append('the id "%s" belongs to the GitHub account "%s": choose another id' % (known.get("id"), known.get("owner")))
    try:
        mine = version_key(package.manifest.get("version", ""))
    except (ValueError, AttributeError):
        return problems
    for v in known.get("versions", []):
        try:
            if version_key(v["version"]) == mine:
                problems.append("version %s is already published: raise the version in the mod's code" % v["version"])
        except (KeyError, TypeError, ValueError, AttributeError):
            pass
    return problems
