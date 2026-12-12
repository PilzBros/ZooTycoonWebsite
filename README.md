# Zoo Tycoon Website Archive

This repo has an unofficial recreation of the Microsoft Zoo Tycoon websites from the 2000s. We rebuilt each site from Internet Archive (Wayback Machine) captures.

| Site | Host | Original site | Official dates |
| --- | --- | --- | --- |
| `zootycoon` | [zootycoon.pilzbros.com](https://zootycoon.pilzbros.com) | `microsoft.com/games/zootycoon/`, with the Dinosaur Digs and Marine Mania pages | October 2001 to 2007 |
| `zootycoon2` | [zootycoon2.pilzbros.com](https://zootycoon2.pilzbros.com) | `zootycoon.com`, and `microsoft.com/games/zootycoon/zoo2/` with the Endangered Species and African Adventure pages | June 2004 to 2012 |
| `zt2forums` | [forums.zootycoon2.pilzbros.com](https://forums.zootycoon2.pilzbros.com) | `forums.zootycoon.com`, the Official Zoo Tycoon Forum | 2006 to 2013 |
| `ztfanforums` | [fanforums.zootycoon.pilzbros.com](https://fanforums.zootycoon.pilzbros.com) | Four Zoo Tycoon fan forums that the official site linked to (see below) | 2001 to 2010 |

Microsoft published Zoo Tycoon and Zoo Tycoon 2. Blue Fang Games developed them. Microsoft does not host or endorse this archive. The `ztfanforums` site has fan forums of that time.

## What the site shows

- Each page shows its latest real capture from the official dates. Maintenance, redirect, error and login captures are not real pages.
- The PAGE HISTORY bar below the archive notice gives each distinct older capture of a page. The list of all versions is at `/history/`.
- The pages keep their original addresses, for example `/games/zootycoon/features.asp`. On the `zootycoon` site, the home page `/` sends the visitor to `/games/zootycoon/`.
- The old server did not look at the case of a path. Thus, all paths on this site are in lowercase, and the build changes the links to match.
- Flash files play with Ruffle, an open-source Flash player.
- The links to the animal packs, patches and trial versions on `download.microsoft.com` go to their Wayback Machine captures. [MISSING.md](sites/zootycoon/MISSING.md) lists the files that have no capture.

## The Zoo Tycoon 2 site

The `zootycoon2` site has two original sites on one host:

| Pages | Original site | Dates |
| --- | --- | --- |
| `/` and all other paths | `zootycoon.com` | 2006 to 2012 |
| `/games/zootycoon/zoo2/` | `microsoft.com/games/zootycoon/zoo2/` | June 2004 to February 2008 |

- The two sites do not use the same paths. Thus, each page keeps its original address.
- The root `/` of `zootycoon.com` was a region selector (a Flash movie). The English home page was `/default.htm`. Thus, these are two pages on the site.
- The archive notice on each page names the original site of that page.
- The content system of `zootycoon.com` also sent each page from a template address, for example `/ZooTycoonCom/Templates/Secondary.aspx?NRORIGINALURL=/Products/...`. The site uses the normal address of each page. The raw Internet Archive data keeps the template captures.
- The forums (`forums.zootycoon.com`) are a different site, `zt2forums` (see below).
- Images that the Internet Archive did not keep show as a box with the alt text of the image.

## The forum site

The `zt2forums` site is the Official Zoo Tycoon Forum (`forums.zootycoon.com`, 2006 to 2013). The forum program was Community Server.

- Each thread page shows its latest real capture. There is no PAGE HISTORY bar on this site.
- Page 1 of a thread is at `/forums/thread/<thread>.aspx`. Page 2 and later pages are at `/forums/<page>/<thread>/showthread.aspx`. These are the addresses of the page links in the threads.
- The forum had many addresses for one thread page, for example the address of each post (`/forums/permalink/...`). The site does not have a file for each of these addresses. The file `/alias-map.json` gives the page of each address, and the 404 page opens that page.
- Often the Internet Archive has only page 1 of a thread. A later page is on the site only when a capture of it exists.
- Search, login, private messages, post ratings and RSS feeds were server functions. They do not work on a static site.
- The posts are not changed. The site has no search and no list of members.

## The fan forum site

The `ztfanforums` site has four fan forums. The "Fan Sites" page of the official Zoo Tycoon site linked to them. Microsoft and Blue Fang Games did not make these forums.

| Pages | Forum | Original site | Dates |
| --- | --- | --- | --- |
| `/ZTForums/` | Zoo Tycoon Unleashed | `zoxaeus.com/ZTForums/` | 2004 to 2010 |
| `/forums/` | Zoo Tek Forums | `zoo-tek.com/forums/` | 2004 to 2007 |
| `/Zoo_People/` | Zoo People | `x3.invisionfree.com/Zoo_People/` | 2007 and 2009 |
| `/magicianspot/forums/` | Magician's Spot | `zootycoon.magicianspot.com/forums/` | 2001 to 2003 |

- The home page `/` has a link to each forum.
- Magician's Spot also used the folder `/forums/`. Thus, its pages are in `/magicianspot/`.
- Each page shows its latest real capture. There is no PAGE HISTORY bar on this site.
- Zoo Tycoon Unleashed and Zoo Tek used Invision Power Board. One topic page had many addresses, for example with a session code (`s=`), with `&amp;` or with a post code. The `url_map` rules in `site.toml` give each topic page one path, `/<forum>/showtopic/<topic>/` (page 1) or `/<forum>/showtopic/<topic>/st-<start>/` (later pages). Board pages are at `/<forum>/showforum/<board>/`.
- Other addresses with a query string have their own file, for example `index.php__act-announce_....html`.
- A link to a page that the Internet Archive did not keep is not a link. Its text stays.
- Search, login, posts and downloads were server functions. They do not work on a static site.
- The posts are not changed. The site does not add names or other data that are not in the captures.

## Repo layout

```
social-preview.png       repo picture and share image (1280 x 640), from the 2005 home page art
kit/                     pinned copy of WaybackSiteKit (do not edit)
sites/
  zootycoon/  zootycoon2/  zt2forums/  ztfanforums/
    site.toml            settings of the site
    layouts/             home page (redirect or hub page) and 404 page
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
   bash kit/build.sh zootycoon       # or: zootycoon2, zt2forums, ztfanforums
   ```

3. The output is in `sites/<site>/public`, for example `sites/zootycoon2/public`.

> **WARNING:** Do not deploy the output of Hugo alone. That output does not have the archive notice, the PAGE HISTORY bar or the latest captures.

## Rights

Zoo Tycoon, Zoo Tycoon 2, Dinosaur Digs and Marine Mania are trademarks of Microsoft Corporation. The recovered pages, images and files belong to their owners. This repo keeps them only to preserve the old website.
