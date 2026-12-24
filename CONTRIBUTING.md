# Publishing a mod in the catalogue

You need a GitHub account. That is all: no server, no release of your own, nothing to compute by hand.

## The rules

- **Your id is yours once published.** The GitHub account that first publishes an id owns it: later versions of that
  id are accepted only from the same account. Choose the id your mod's code uses: it cannot change later.
- **A version is never replaced.** Once a version is in the catalogue it stays as it is: players in a
  multiplayer game may need that exact version. To fix something, raise the version number in your mod and publish
  the new version.
- **Nothing of the game in a mod.** A mod never ships *A Link to the Past*, its ROM (patched or not), or anything taken
  out of it (graphics, music, sounds, maps, text, `zelda3_assets.dat`), even changed. Every player uses their own copy of
  the game. A package that holds any is refused.
- **Nothing under someone else's copyright.** No file of another game, no commercial music, no picture found on the web.
  Your mod is your own work, or work whose license lets you share it: then its author and its license are written in a file
  of the package (`CREDITS.txt`). You answer for what you publish.
- **A mod that breaks these rules is taken out of the catalogue**, whenever it is noticed.
- A mod is a program that runs on players' computers. A mod made to harm them, to spy on them or to mislead them is
  removed from the catalogue.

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

On GitHub, in this repository:

1. Open the folder [`incoming`](incoming), then **Add file** > **Upload files**.
2. Drop your `.tfmod` there.
3. Choose **Create a new branch for this commit and start a pull request**, then **Propose changes** and
   **Create pull request**.

(GitHub makes a copy of the repository under your account for this the first time: that is expected.)

One pull request may hold several packages. It may hold nothing else: every other file of the catalogue is written
by the catalogue itself.

### 4. The check, then the merge

The check runs by itself on the pull request and says what it refuses. Correct your mod, build the package again and
upload it to the same pull request (delete the old file from it).

When the pull request is merged, the catalogue publishes the package by itself: it becomes a release of this
repository, at an address that never changes, and the mod appears in every launcher's **Browse** page within a few
minutes.

## Changing what your mod's page says

The name, description, pictures, tags, website and license shown are those of your newest version: publish a new
version to change them.
