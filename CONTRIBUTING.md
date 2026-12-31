# Publishing a mod in the catalogue

> [!CAUTION]
> ## No copyrighted content. None.
> **A mod that holds anything belonging to Nintendo, to another game, or to anyone who did not allow it is refused.** If it is
> noticed later, the mod is taken out of the catalogue. There is no exception for a small file, a changed one, an old game, or a
> "free" download found on the web.

You need a GitHub account, and your mod's source code open there. That is all: no server, nothing to compute by hand.

## Your source code is open, on GitHub

**Every mod and every new version is accepted only with its source code, whoever made it.** A mod is a program that runs on players'
computers: everyone must be able to read what it does. There is no exception, for anyone.

- **Where**: a public repository of your own GitHub account, from which you propose the mod yourself.
- **Its license: MIT**, the same as Triforge's, for all that you made yourself (since 31 December 2026). What others made keeps its own
  free license, written in `CREDITS.txt` (see below).
- **The link**: in your mod's `Website`, or in the pull request.
- **The very version you propose**: a tag with its number (`v1.2.0`), or the link of its commit.
- The repository follows the same rules as the package: nothing of a game in it, nothing you have no right to share.

The source is read, compiled again and compared with your package before the mod is accepted. No source, or another one than the
package's: the mod waits until it is there.

**Explain your mod there too**: what it does, how to start, its settings, what to do when something goes wrong. The catalogue shows your
description and your pictures; it keeps no guide of any mod, and sends players to your `Website`.

## What a mod may hold

| Refused, always | Accepted |
|---|---|
| A ROM, whole, in part or patched; a patch that holds pieces of the game | Your own code |
| Anything taken out of *A Link to the Past*: graphics, music, sounds, maps, texts, `zelda3_assets.dat`, a save, a replay (`.tfreplay`), or a benchmark (`.tfbench`) that holds saved moments of the game (one recorded from a new game, with Triforge 1.0.9 or later, holds none: accepted) | Pictures, music, sounds and texts you made yourself |
| The same, recolored, resized, converted, or traced over | Work by others whose license lets you share it (CC0, CC BY, MIT, OFL...), **with its author, its source and its license written in a `CREDITS.txt` of the package** |
| Anything taken out of another game, a film or a series | Changes made to the game **through Triforge's API**, while it runs on the player's own copy |
| Commercial music, covers and remixes of the game's music included, unless you hold the rights | |
| Pictures, fonts or sounds "found on the web", with no license that lets you share them | |

- **Does your mod need such a file?** Then it asks the player for theirs: an empty folder where they put it, and a line in the
  description that says so. Never a link to download it.
- **Screenshots** of your mod being played are accepted on its page: they show what the mod does.
- **In doubt, leave it out**, or ask first in an [issue](https://github.com/Lejiww/Triforge-mods/issues).
- **You answer for what you publish.** By opening a pull request, you say that everything in the package is yours or that you have
  the right to share it. The automatic check knows a ROM and the game's data; it cannot recognise a picture or a music, so each
  pull request is also looked at before it is merged.

## The other rules

- **Your id is yours once published.** The GitHub account that first publishes an id owns it: later versions of that
  id are accepted only from the same account. Choose the id your mod's code uses: it cannot change later.
- **A version is never replaced.** Once a version is in the catalogue it stays as it is: players in a
  multiplayer game may need that exact version. To fix something, raise the version number in your mod and publish
  the new version. Only a mod that breaks the rules is taken out.
- **No harm, nobody watched.** Refused: a virus, code that is hidden or scrambled, anything downloaded and run, another program
  started, telemetry, statistics or advertisements, anything read of the player or their computer and sent away. A mod made to
  harm players, to spy on them or to mislead them is taken out of the catalogue.
- **Say what is true.** The description says what the mod does, and if it goes on the Internet. A mod is never presented as made
  or approved by Nintendo.

## Step by step

### 1. Make the package

In your mod's project, fill in what players will read (in the mod's code: `Name`, `Version`, `Author`,
`Description`, `Website`; in its `Package` folder: the icon, the banner, the screenshots, the license, the tags, what
changed), then run the mod's **Publish**. You get one file: `<Id>-<version>.tfmod`.

Everything the catalogue shows comes from that file: there is nothing else to write.

### 2. Check it (optional, recommended)

With Python 3 installed, from a copy of this repository:

    python tools/validate.py path/to/MyMod-1.2.0.tfmod

It runs the same checks as the pull request and says what is wrong in plain words.

### 3. Propose it

You upload your file to your own copy of this repository (a *fork*), then ask for it to be added here. Uploading
straight here does not work: GitHub answers *"Uploads are disabled. File uploads require push access to this
repository."*

1. Make your copy: **[Fork](https://github.com/Lejiww/Triforge-mods/fork)**, at the top right of this page, then
   **Create fork**. You land on `github.com/YOUR-NAME/Triforge-mods`.
2. **In your copy**, open the folder `incoming`, then **Add file** > **Upload files**.
3. Drop your `.tfmod` there, keep **Commit directly to the `main` branch**, then **Commit changes**.
4. Go back to the first page of your copy: **Contribute** > **Open pull request**, fill in the few lines asked, then
   **Create pull request**.

For your next mod or version, the copy is already there: press **Sync fork** on its first page (if GitHub offers to
discard your old commits, accept: what was merged is already here), then go on from step 2.

GitHub's page takes files up to 25 MB. A bigger package goes with git or GitHub Desktop: clone your copy, put the file
in `incoming`, commit, push, then step 4.

One pull request may hold several packages. It may hold nothing else: every other file of the catalogue is written
by the catalogue itself.

### 4. The check, then the merge

The check runs by itself on the pull request and says what it refuses. Correct your mod, build the package again and
upload it to `incoming` in your copy, in place of the old one: the pull request follows by itself.

When the pull request is merged, the catalogue publishes the package by itself: it becomes a release of this
repository, at an address that never changes, and the mod appears in every launcher's **Browse** page within a few
minutes.

## Changing what your mod's page says

The name, description, pictures, tags, website and license shown are those of your newest version: publish a new
version to change them.
