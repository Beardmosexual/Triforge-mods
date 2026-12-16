"""What the catalogue's tools share: where the entries are, how one is read, the rules of an id and of a version.

Python 3, standard library only.
"""
import json
import os
import re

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

# The most a package may weigh, and an entry file.
MAX_PACKAGE = 200 * 1024 * 1024
MAX_ENTRY_FILE = 256 * 1024


def version_key(text):
    """A version as numbers, "1.2" being "1.2.0"."""
    parts = [int(n) for n in text.split(".")]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def entry_files(root):
    """The entry files of a catalogue folder (mods/<Id>.json), sorted by id whatever its case."""
    folder = os.path.join(root, "mods")
    if not os.path.isdir(folder):
        return []
    names = [n for n in os.listdir(folder) if n.endswith(".json")]
    return [os.path.join(folder, n) for n in sorted(names, key=str.lower)]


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
