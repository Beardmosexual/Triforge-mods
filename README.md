# Triforge mods

The catalogue of mods for [Triforge](https://github.com/Lejiww/Triforge). The Triforge launcher reads it to fill its
**Browse** page: players find a mod there, read about it and install it in a click.

## What the catalogue is

- **Authors send their package, nothing else.** A pull request adds one `.tfmod` (the file the mod's Publish makes)
  to `incoming/`. Everything players see - name, author, description, pictures, version, API, the mods it needs - is
  read from inside that file.
- **The catalogue keeps the files.** When a pull request is merged, the catalogue publishes each package as a release
  of this repository (tagged `<Id>-<version>`: the package and its pictures), writes its entry `mods/<Id>.json` and
  builds `index.json` again. Nobody writes an address, a SHA-256 or a size by hand.
- **An id belongs to its author.** The GitHub account that first publishes an id owns it; only that account publishes
  its later versions.
- **Published versions never change.** Each version is listed with the SHA-256 of its file. A version is never
  replaced or removed: a fix is a new version. Players in a multiplayer game need the very same version of each mod,
  so every version stays available.

## Listed does not mean reviewed

**A mod is a program.** It runs on your computer with the same rights as the game. The catalogue checks that an
entry is well formed and that the file players download is exactly the file its author published. It does **not**
read or approve the mod's code.

Install mods from people you trust. The launcher says where each mod comes from ("From the catalogue", "Added by you")
so that you always know; it never calls a mod safe.

If a mod of the catalogue misbehaves, open an issue here.

## For players

Nothing to do here: open the Triforge launcher and choose **Browse**.

## For mod authors

See [CONTRIBUTING.md](CONTRIBUTING.md): build the package, upload it to `incoming/` in a pull request.

## What is checked on a pull request

`tools/validate.py` runs on every pull request (the main branch's copy of it, never the pull request's):

- the pull request only adds `.tfmod` files to `incoming/`;
- each package is a well-formed `.tfmod`: its `mod.json` (id, version, API, name, author, description, license,
  dependencies, tags), every file it lists in it with the SHA-256 it says and no other, its pictures in it (PNG, JPEG,
  WebP or GIF, 4 MB each at most), 95 MB in all at most;
- no ROM and no game data in it;
- its id is well formed and not reserved, and belongs to the account proposing it;
- its version is not published yet.

The package is only read as data. Nothing in it is ever run.

## What the catalogue writes

`.github/workflows/publish.yml` runs after each merge: `tools/publish.py` (the releases and the entries),
`tools/validate.py --entries`, `tools/build_index.py`.

`mods/<Id>.json`:

| Field | |
|---|---|
| `id`, `name`, `author`, `description`, `license`, `website`, `tags` | From the newest version's `mod.json`. |
| `owner` | The GitHub account that owns the id. |
| `icon`, `banner`, `screenshots` | The addresses of the pictures, files of the newest version's release. |
| `versions` | Every published version, newest first. |

A version: `version`, `api`, `dependencies` (from its `mod.json`), `url` (its `.tfmod` in its release), `sha256`,
`size`, `date` (the day it was published), `changes`.

`index.json`: `{ "format": 1, "updated": "<time>", "mods": [ ...every entry... ] }`: the one file the launcher reads.

For the maintainers: the `Publish` workflow pushes to `main` with the repository's own token, so a rule protecting
`main` must let GitHub Actions push.

## License

The catalogue's tools are under the MIT license. Each mod has its own license, said in its entry.
