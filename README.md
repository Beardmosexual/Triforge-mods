# Triforge mods

The catalogue of mods for [Triforge](https://github.com/Lejiww/Triforge). The Triforge launcher reads it to fill its
**Browse** page: players find a mod there, read about it and install it.

> [!CAUTION]
> ## Fan-made. Nothing to do with Nintendo. No copyrighted content.
> **Triforge and this catalogue are made by fans, for free; each mod is made by its author.** None of it is made, approved,
> sponsored or supported by Nintendo, nor linked to it in any way.
>
> **Nothing under someone else's copyright is accepted here**: no ROM, nothing taken out of the game (graphics, music, sounds,
> maps, texts), nothing from another game, and no picture, music or code you have no right to share. A pull request that holds any
> is refused, and a mod found to hold any is taken out of the catalogue. See [Copyright](#copyright).

## For players

Nothing to do here: open the Triforge launcher and choose **Browse**. Every mod of the catalogue is there, with its description, its
pictures, its versions and its author.

- **How a mod works**: its author explains it, not this catalogue. The mod's page in the launcher has the link to its website, when it
  has one: its source code is there, with its guide.
- **A mod does not work as it should**: tell its author, on the mod's website, or open an
  [issue](https://github.com/Lejiww/Triforge-mods/issues) here.
- **How to install, update and remove mods**: [Triforge's guide](https://github.com/Lejiww/Triforge/wiki/Installing-Mods).

## For mod authors

- **Make a mod**: [Getting started](https://github.com/Lejiww/Triforge/wiki/Getting-Started), in Triforge's wiki.
- **Publish it**: [CONTRIBUTING.md](CONTRIBUTING.md). You build the package and propose it in a pull request.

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
  replaced: a fix is a new version. Players in a multiplayer game need the very same version of each mod, so every
  version stays available, unless it has to be taken out (copyright, or harm to players).
- **The same rules for every mod**, whoever made it.

## How a mod is accepted

From 28 December 2026 on, for each mod and each new version:

1. **The automatic check** ([what it looks at](#what-is-checked-on-a-pull-request)).
2. **The source code**: it is open, on its author's GitHub, under the MIT license as Triforge is. It is read, compiled again and compared with the package.
3. **What is in the package**: the pictures, the sounds and the texts are looked at, with what `CREDITS.txt` says of them.
4. **A trial** in the game.
5. **The merge**, by hand. The mod is on the Browse page a few minutes later.

## A mod is a program

**It runs on your computer with the same rights as the game.** What is done before a mod is listed lowers the risk; it is not a
promise that a mod has no fault. Install mods from people you trust.

The launcher says where each mod comes from ("From the catalogue", "Added by you") so that you always know; it never calls a mod
safe. Each file is checked against its SHA-256: what you install is exactly what was published.

## Copyright

- **A mod holds only what its author made, or has the right to share** under the license it names. The work of others
  (sounds, pictures, fonts, code) is allowed only when its license permits it, with its author credited in the package.
- **Never anything of Nintendo's, nor of any other game**: no ROM, no patched ROM, no game data, no graphics, music, sound,
  map or text extracted from a game, even changed or redrawn from the original file.
- A mod that needs such a file asks the player for **their own**, on their computer.
- Screenshots of the mod being played, on its page, are the one exception: they show what the mod does.
- The automatic check finds a ROM or the game's data. It cannot recognise a picture or a music: each pull request is
  looked at and merged by hand, and the author answers for what they publish.
- **You hold rights on something found here?** Open an [issue](https://github.com/Lejiww/Triforge-mods/issues) with the mod's
  name and what is yours: the mod is taken out while it is looked at.

## What is checked on a pull request

`tools/validate.py` runs on every pull request (the main branch's copy of it, never the pull request's):

- the pull request only adds `.tfmod` files to `incoming/`;
- each package is a well-formed `.tfmod`: its `mod.json` (id, version, API, name, author, description, license,
  dependencies, tags), every file it lists in it with the SHA-256 it says and no other, its pictures in it (PNG, JPEG,
  WebP or GIF, 4 MB each at most), 95 MB in all at most;
- no ROM and no game data in it (known by their names and by what is inside);
- its id is well formed and not reserved, and belongs to the account proposing it;
- its version is not published yet.

The package is only read as data. Nothing in it is ever run.

## What the catalogue writes

`.github/workflows/publish.yml` runs after each merge: `tools/publish.py` (the releases and the entries),
`tools/validate.py --entries`, `tools/downloads.py`, `tools/build_index.py`. `.github/workflows/downloads.yml` runs the last
two every day.

`mods/<Id>.json`:

| Field | |
|---|---|
| `id`, `name`, `author`, `description`, `license`, `website`, `tags` | From the newest version's `mod.json`. |
| `owner` | The GitHub account that owns the id. |
| `icon`, `banner`, `screenshots` | The addresses of the pictures, files of the newest version's release. |
| `versions` | Every published version, newest first. |

A version: `version`, `api`, `dependencies` (from its `mod.json`), `url` (its `.tfmod` in its release), `sha256`,
`size`, `date` (the day it was published), `changes`.

`downloads.json`: how many times each mod was downloaded, all its versions together: the number GitHub keeps for each file of
a release. Who downloads is not known, to us either.

`index.json`: `{ "format": 1, "updated": "<time>", "mods": [ ...every entry, with its "downloads"... ] }`: the one file the
launcher reads.

For the maintainers: the `Publish` workflow pushes to `main` with the repository's own token, so a rule protecting
`main` must let GitHub Actions push.

## License

The catalogue's tools are under the MIT license. Each mod has its own license, said in its entry.

*The Legend of Zelda* and *A Link to the Past* are trademarks and works of Nintendo, named here only to say what the mods are for.
