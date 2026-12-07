# Zoo Tycoon Website Archive

This repo has an unofficial recreation of the Microsoft Zoo Tycoon websites from the 2000s. We rebuilt each site from Internet Archive (Wayback Machine) captures.

| Site | Host | Original site | Official dates |
| --- | --- | --- | --- |
| `zootycoon` | [zootycoon.pilzbros.com](https://zootycoon.pilzbros.com) | `microsoft.com/games/zootycoon/`, with the Dinosaur Digs and Marine Mania pages | October 2001 to 2007 |

Microsoft published Zoo Tycoon. Blue Fang Games developed it. Microsoft does not host or endorse this archive.

## What the site shows

- Each page shows its latest real capture from the official dates. Maintenance, redirect, error and login captures are not real pages.
- The PAGE HISTORY bar below the archive notice gives each distinct older capture of a page. The list of all versions is at `/history/`.
- The pages keep their original addresses, for example `/games/zootycoon/features.asp`. The home page `/` sends the visitor to `/games/zootycoon/`.
- The old server did not look at the case of a path. Thus, all paths on this site are in lowercase, and the build changes the links to match.
- Flash files play with Ruffle, an open-source Flash player.
- The links to the animal packs, patches and trial versions on `download.microsoft.com` go to their Wayback Machine captures. [MISSING.md](sites/zootycoon/MISSING.md) lists the files that have no capture.

## Repo layout

```
.commit-identity         the allowed commit author
social-preview.png       repo picture and share image (1280 x 640), from the 2005 home page art
kit/                     pinned copy of WaybackSiteKit (do not edit)
sites/
  zootycoon/
    site.toml            settings of the site
    layouts/             home page redirect and 404 page
    static/              recovered files and query pages, at their original paths
    captures/            each distinct capture of each text page, unchanged
    versions.json        the version list of each page
    manifest.json        original address, capture time and SHA-256 of each file in static/
    cdx/                 saved capture index (CDX) of the site
    MISSING.md           content that we could not recover, and why
    known_missing.txt    links that the link check accepts as known gaps
```

## Build

You need Python 3.11 or later and Hugo 0.131.0 or later.

1. Go to the root of the repo.
2. Do this command:

   ```bash
   bash kit/build.sh zootycoon
   ```

3. The output is in `sites/zootycoon/public`.

> **WARNING:** Do not deploy the output of Hugo alone. That output does not have the archive notice, the PAGE HISTORY bar or the latest captures.

## Rights

Zoo Tycoon, Dinosaur Digs and Marine Mania are trademarks of Microsoft Corporation. The recovered pages, images and files belong to their owners. This repo keeps them only to preserve the old website.
