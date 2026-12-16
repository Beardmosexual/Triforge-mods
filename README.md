# Triforge mods

The catalogue of mods for [Triforge](https://github.com/Lejiww/Triforge). The Triforge launcher reads it to fill its
**Browse** page: players find a mod there, read about it and install it in a click.

## What the catalogue is

- **An index, not a store of files.** Each mod has one small file here, `mods/<Id>.json`: its name, its author, what it
  does, and the list of its published versions. The mod itself (its `.tfmod` file) stays where its author published
  it: in the releases of the author's own GitHub repository.
- **Authors publish by pull request.** A pull request adds a mod or a new version of one. Merging it is what puts it in
  the catalogue.
- **An id belongs to its author.** Once `mods/<Id>.json` is merged, only that author's pull requests change it.
- **Published versions never change.** Each version is listed with the SHA-256 of its file. A version is never
  replaced or removed: a fix is a new version. Players in a multiplayer game need the very same version of each mod,
  so every version stays available.
- **`index.json`** is every entry in one file. It is built automatically after each merge
  (`tools/build_index.py`); nobody edits it by hand.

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

See [CONTRIBUTING.md](CONTRIBUTING.md): how to publish a mod and its later versions, step by step.
An entry looks like [docs/example-entry.json](docs/example-entry.json) (an example, not a real mod).

## What is checked on a pull request

`tools/validate.py` runs on every pull request:

- the entry's fields; its id is the file's name, well formed, and not a reserved name;
- only `https` addresses;
- what is already published stays as it is: no entry removed, no author changed, and no change to the address,
  SHA-256, size, API or dependencies of a published version;
- each new version's `.tfmod` is downloaded (200 MB at most) and compared with the entry: its size, its SHA-256, and
  the `id`, `version`, `api` and `dependencies` written in the `mod.json` inside it; every file it lists is in the
  package; it holds no ROM and no game data.

The package is only read as data. Nothing in it is ever run.

## The format

`mods/<Id>.json`:

| Field | | |
|---|---|---|
| `id` | required | The mod's id, as in its code. Also the file's name. |
| `name` | required | The name players see. |
| `author` | required | Who makes it. |
| `description` | required | What it does, in plain words. |
| `license` | required | Its license ("MIT", "GPL-3.0"...). |
| `website`, `repository` | optional | `https` addresses. |
| `tags` | optional | Up to 8 short words in lower case. |
| `icon`, `banner`, `screenshots` | optional | `https` addresses of pictures (PNG, JPEG, WebP or GIF, 4 MB each at most). |
| `versions` | required | The published versions (below). |

A version:

| Field | | |
|---|---|---|
| `version` | required | `"1.2.0"`: the one in the mod's code. |
| `api` | required | The Triforge modding API it was built for (`"14.0"`), as its `mod.json` says. |
| `dependencies` | optional | The mods it needs: `"Other"` or `"Other>=1.0"`, as its `mod.json` says. |
| `url` | required | The `https` address of its `.tfmod` file. |
| `sha256` | required | The SHA-256 of that file, 64 hexadecimal digits in lower case. |
| `size` | required | The file's size in bytes. |
| `date` | required | When it was published, `"2026-12-24"`. |
| `changes` | optional | What is new in this version. |

`index.json`: `{ "format": 1, "updated": "<time>", "mods": [ ...every entry... ] }`.

## License

The catalogue's tools are under the MIT license. Each mod has its own license, said in its entry.
