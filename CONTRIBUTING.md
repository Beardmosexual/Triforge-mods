# Publishing a mod in the catalogue

You need a GitHub account and a repository of your own for your mod (its releases will hold the mod's files).

## The rules

- **Your id is yours once merged.** The first pull request that adds `mods/<Id>.json` gives that id to its author.
  Later changes to that file come from the same author. Choose the id your mod's code uses: it cannot change later.
- **A version is never replaced.** Once a version is in the catalogue, its file, its SHA-256 and its address stay as
  they are, and it stays listed. To fix something, raise the version number in your mod and publish the new version.
  Keep the old release files online: players in a multiplayer game may need that exact version.
- **No ROM and no game data in a mod.** A mod never ships *A Link to the Past*, its ROM, or anything taken out of
  it (graphics, music, text, `zelda3_assets.dat`). Every player uses their own copy of the game. A package that holds
  any is refused.
- **Only what you may share.** Your mod is your own work, or work you have the right to publish, under the license
  you name.
- **`https` addresses only**, for the mod's file and for its pictures.
- A mod is a program that runs on players' computers. A mod made to harm them, to spy on them or to mislead them is
  removed from the catalogue.

## Step by step

### 1. Build the .tfmod

Build your mod as a package, as the Triforge wiki explains
([Publishing a mod](https://github.com/Lejiww/Triforge/wiki)). You get one file, `<Id>-<version>.tfmod`.
Its id, version, API and the mods it needs are written inside it by the build, from your mod's code.

### 2. Publish it in a release of your own repository

In your mod's repository on GitHub: **Releases** > **Draft a new release**, choose a tag (for example `v1.2.0`),
attach the `.tfmod` file, publish. Copy the address of the attached file. It looks like:

    https://github.com/<you>/<your-repository>/releases/download/v1.2.0/<Id>-1.2.0.tfmod

### 3. Get the file's SHA-256 and size

On Windows (PowerShell):

    (Get-FileHash .\MyMod-1.2.0.tfmod -Algorithm SHA256).Hash.ToLower()
    (Get-Item .\MyMod-1.2.0.tfmod).Length

On macOS or Linux:

    shasum -a 256 MyMod-1.2.0.tfmod
    wc -c < MyMod-1.2.0.tfmod

Use the file exactly as you attached it to the release.

### 4. Add or extend mods/<Id>.json

Fork this repository.

- **A new mod**: add `mods/<Id>.json` (the file's name is your mod's id, with the same capitals). Start from
  [docs/example-entry.json](docs/example-entry.json) and replace every value with your own.
- **A new version of your mod**: open your `mods/<Id>.json` and add one object at the top of `versions`. Leave the
  versions already there untouched.

`api` and `dependencies` must be the ones in your package: open the `.tfmod` as a zip and read its `mod.json` if you
are not sure. Do not edit `index.json`: it is built for you after the merge.

### 5. Check it (optional, recommended)

With Python 3 installed, from your fork's folder:

    python tools/validate.py mods/MyMod.json

It runs the same checks as the pull request and says what is wrong in plain words.

### 6. Open the pull request

One mod per pull request. The checks run by themselves. When they pass and the pull request is merged, your mod
appears in every launcher's Browse page within a few minutes.

## Changing what your entry says

You may change your mod's name, description, tags, pictures, website and license at any time with a pull request.
You may not change its id or its author, nor anything of a published version.
