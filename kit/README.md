# WaybackSiteKit

WaybackSiteKit has the shared tools that rebuild old websites from Internet Archive (Wayback Machine) captures. Each site repo keeps a pinned copy of the kit in `kit/`. Thus, a Cloudflare Pages build does not need access to a second repo.

The kit does these tasks:

- It gets the full capture index (CDX) of a site.
- It downloads captures into a raw store and does not change them.
- It makes the page versions and the PAGE HISTORY bar.
- It builds a site with Hugo and runs all checks.
- It packs the raw store of a site into a tested 7z file.

## Requirements

- Python 3.11 or later. The tools use only the standard library.
- Hugo 0.131.0 or later.
- `curl`, for the downloads.
- `7z`, for the pack script.

## Site repo layout

```
SiteRepo/
  kit/                      pinned copy of WaybackSiteKit (do not edit)
  sites/
    <site>/
      site.toml             settings of the site
      hugo.toml             Hugo settings
      layouts/  content/    Hugo pages
      static/               recovered pages and files, at their original paths
      captures/             each distinct capture of each text page, unchanged
      versions.json         the version list of each page
      cdx/                  saved capture index (CDX) of the site
      known_missing.txt     links that the link check accepts as known gaps
      MISSING.md            content that we could not recover, and why
      media/                files larger than 25 MiB (not deployed)
```

## Start a new site

1. Go to the root of the site repo.
2. Make the site folder:

   ```bash
   bash kit/new_site.sh simcity3000 simcity3000.pilzbros.com "SimCity 3000"
   ```

3. Edit `sites/simcity3000/site.toml`. See [Settings](#settings).
4. Build the empty site to make sure that it works:

   ```bash
   bash kit/build.sh simcity3000
   ```

## Download from the Internet Archive

All downloads go through the lanes: the direct lane and the NordVPN SOCKS exits. Each lane waits about 3 seconds between requests and has its own backoff. The tools test each lane before they start.

You can run downloads for many sites at the same time. All downloads use the same lanes, thus each lane has a gate file in `<raw store>/_lanes/`. The gate keeps the requests in one lane a minimum of 3 seconds apart for all downloads together. When the Internet Archive refuses a request in a lane, all downloads wait for that lane. All downloads must use the same raw store folder for the gate to work. More downloads at the same time do not make the total faster; they divide the same rate.

1. Set the raw store folder and the NordVPN service credentials:

   ```bash
   export WSK_RAW_STORE=/path/to/ia-raw
   export NORD_VPN_SERVICE_USERNAME=...   NORD_VPN_SERVICE_SECRET=...
   ```

2. Test the lanes:

   ```bash
   bash kit/wsk.sh lanes
   ```

3. Get the full capture index. The tool writes each CDX response to the raw store. Then it merges the rows into `sites/<site>/cdx/`:

   ```bash
   bash kit/wsk.sh cdx simcity3000
   ```

4. Look at the download plan:

   ```bash
   bash kit/wsk.sh download simcity3000 --dry-run
   ```

5. Download the captures. By default, the tool downloads each distinct capture of each text page (`text/html`, status 200). Use `--mime any` for all files. Use `--status 200,301,302` to also get redirect captures:

   ```bash
   bash kit/wsk.sh download simcity3000
   ```

6. Make `captures/` and `versions.json` from the raw store:

   ```bash
   bash kit/wsk.sh make_versions simcity3000
   ```

   When you change `[download] exclude` or the official dates, add `--prune`. Then the tool also removes the files from `captures/` that no version uses. It does not change the raw store.

7. Put the images, scripts, Flash files, downloads and query pages into `static/`. The tool also writes `manifest.json`:

   ```bash
   bash kit/wsk.sh place simcity3000
   ```

8. On a shared host, the pages can also use files from other folders of the host. Find these files, index them and download them. Then do step 7 again:

   ```bash
   bash kit/wsk.sh requisites simcity3000
   bash kit/wsk.sh download simcity3000 --mime any
   bash kit/wsk.sh place simcity3000
   ```

You can stop a download and start it again. The tool does not download a capture again when the fetch log has it.

A large site can need many days of downloads. To build the site early, first get the latest capture of each page. Then get the older versions:

```bash
bash kit/wsk.sh download <site> --to 2011 --newest 1
bash kit/wsk.sh download <site> --to 2011
```

`--newest N` downloads only the newest N distinct captures of each address.

The tool compares each body with the CDX digest. For many captures from 1996 to 2001, the Wayback Machine sends the correct capture, but the old digest does not agree with the body. When the response has the same address and time as the request, the tool keeps it and does not try again. The fetch log marks it with `"same_capture": true`.

## Raw store

The raw store keeps each response from the Internet Archive, unchanged. It is not in a git repo. The tools only add files to the store. Do not edit or delete files in the store.

```
<store>/<site>/cdx/<query>-<time>/page-NNNNN.txt   CDX responses, as received
<store>/<site>/cdx/<query>-<time>/query.json       the CDX query
<store>/<site>/captures/<timestamp>/<host>/<path>  capture bodies (the "id_" form)
<store>/<site>/fetch-log.jsonl                     one line for each download
```

Each line of `fetch-log.jsonl` has the Wayback URL, the original URL, the capture time, the HTTP status, the SHA-256, the time of the download, the lane and the store path.

A path that ends in `/` gets `index.html`. A query string stays in the file name as `%3F<query>`. When two captures have the same store path, the second one gets `~2`.

### Pack a site

When the work on a site is complete, pack its store folder:

```bash
WSK_RAW_STORE=/path/to/ia-raw bash kit/pack_raw.sh simcity3000
```

The script writes `<store>/_packed/<site>-ia-raw-<date>.7z` and a `.sha256` file next to it. The 7z file has the site folder and a `SHA256SUMS` list. The script tests the 7z file, unpacks it and checks each file against the list. For a second pack of the same site, add a label, for example `phase2`.

## Build

Go to the root of the site repo. Then do this command:

```bash
bash kit/build.sh <site>
```

The output goes into `sites/<site>/public`. The build does these steps. When a step or a check fails, the build stops.

| Step | Tool | Function |
| --- | --- | --- |
| 1 | Hugo | Makes the site from `sites/<site>/`. |
| 2 | `normalize_charset` | Changes all pages, scripts and style sheets to UTF-8. |
| 3 | `versions` | Shows the latest capture on each page. Adds the PAGE HISTORY bar and the `/history/` pages. Makes redirect pages for the other addresses of a page (for example `default.asp`). |
| 4 | `localize` | Changes links to the original host into links to our files. Sends links to pages outside the site and links to FTP files (`ftp://`) to the Wayback Machine. Adds `_headers` rules for `.php`, `.phtml`, `.asp`, `.aspx`, `.shtml`, `.jsp`, `.cfm`, `.pl` and `.cgi` pages. |
| 4b | `contents` | When `[contents] enabled = true`: makes a page with a link to each recovered page. `[contents] intro` replaces the text below the heading. The top bar of the archive notice gets the buttons **HOME** and **ALL PAGES**. Use it when the menu of the old site is a lost Flash movie. |
| 5 | `sitemap` | Makes `sitemap.xml` and `robots.txt`. Each address is the one that Cloudflare Pages serves with a 200: `/a/b` for `a/b.html`, `/a/` for `a/index.html`. |
| 6 | `seo` | Adds the description, canonical address, Open Graph, Twitter, hreflang and JSON-LD tags. The addresses have no `.html`, as in the sitemap. |
| 7 | `crosslinks` | Changes links to original hosts into links to our live sites. |
| 7b | `placeholders` | Shows a box with the alt text for each image that was not archived. Only when `[placeholders] enabled = true`. |
| 7c | `unlink` | On the pages in the `[unlink] prefixes` folders, a link to an address that the site does not have is not a link any more. The text stays. |
| 8 | `banner` | Adds the archive notice to each page. The notice pushes the page down; a small script also moves down the parts that have `position:absolute` and a top value. |
| 8b | `frames` | Adds a thin archive notice row to each frame set. A page in a frame of our frame set hides its notice and its PAGE HISTORY bar. See [Frame sets](#frame-sets). |
| 8c | `compat` | Adds the style sheets of `[[compat]]` to the pages that they select. |
| 9 | `flash` | Adds the Ruffle Flash player to the pages that have Flash, and to the pages with a Flash detection script (for example `MM_FlashDispatch`). |
| 10 | `linkcheck` | Fails when an internal link or an anchor is broken. A link to `#top` is always correct, because the browser then goes to the top of the page. |
| 11 | `seo_check` | Fails when an indexable page has no title, description or canonical address, when the sitemap is not correct, or when a sitemap, canonical or `og:url` address ends in `.html` (Pages answers those with a 308 redirect). |
| 12 | `count_check` | Fails when the output has more than 19,000 files or a file larger than 25 MiB. |
| 13 | `issueref_check` | Fails when a file in the site or the kit has a task tracker issue name. |

> **WARNING:** Do not deploy the output of Hugo alone. That output does not have the archive notice or the PAGE HISTORY bar. It also does not show the latest captures.

To run one step only, use `wsk.sh`. Add `--check` to report and not write:

```bash
bash kit/wsk.sh seo <site> --check
```

### Preview on the LAN

To look at the build before it goes to Cloudflare Pages, do this command:

```bash
bash kit/wsk.sh preview <site> --port 8820
```

The preview obeys the `/*.<ext>` Content-Type rules in `_headers`, the `_redirects` lines (also a `*` at the end of the source, with `:splat` in the target), the 404 page, and the `/x` to `/x.html` rule of Cloudflare Pages. It does not do the `:name` placeholders of `_redirects`.

### Cloudflare Pages

| Setting | Value |
| --- | --- |
| Build command | `bash kit/build.sh <site>` |
| Build output directory | `sites/<site>/public` |
| Environment variables | `HUGO_VERSION=0.131.0`, `PYTHON_VERSION=3.11` |
| Build watch paths | `sites/<site>/*`, `kit/*` |

The free plan allows 20,000 files for each site and 25 MiB for each file. Put files larger than 25 MiB in `media/` and link them to the Wayback copy.

## Page versions

- Each page shows its latest *real* capture from the official dates of the site.
- Maintenance, redirect, login, error, parked and spam captures are not real. `[versions]` in `site.toml` tells the kit how to find them.
- A frame set, an archived redirect page (`<meta http-equiv="refresh">`) and a page with a Flash movie are real pages, also with little text. When all captures of a page are short (a menu in a frame), the short captures are real.
- Some old pages have no `<body>` tag, because a script writes it (for example `writeBody();`). On these pages, the archive notice and the PAGE HISTORY bar go directly after `</head>`. This is where the browser starts the body.
- A text/html capture at the address of a file (for example `.gif`, `.jpg`, `.swf` or `.js`) is not a page. It is an error page or a redirect page of the server.
- Set `[versions] redirects_are_pages = false` when a redirect must not be a version. Then a page that only sends the browser on at once (refresh of 0 seconds, almost no text) is not real.
- An archived redirect page of 0 or 1 seconds is not indexed and is not in the sitemap. The build changes its address to our page, as it does for links.
- The official dates include the full last day: `end = "2000-08-14"` includes a capture at 23:00 on that day.
- A version is a capture with different bytes from the version before it. When only ads or session codes changed, the version shows "same text".
- The PAGE HISTORY bar is below the archive notice. It has **Older**, **Versions (N)** and **Newer** controls. The menu groups the versions by year. It works without JavaScript.
- An older version has a red bar and a link back to the latest version.
- A page with a query string has no history. But when all the parameters of the query are in `[versions] query_pages`, the address is a page with history. For example, with `query_pages = ["languageCode"]`, each language of `about.php?languageCode=2` has its own PAGE HISTORY bar. The page file is the query file of the `place` tool. The build changes each link to such an address into a link to the page file. When the archive does not have the page, the link goes to the page without the query. With `[versions] query_pages_missing = "own"`, the link goes to the address of the page file, so that the gap lists have it. Use this for the messages of a bulletin board: the page without the query is the message list. A visitor who comes with the old address gets the page file by a small script.
- Old versions are at `/history/<page>/<timestamp>.html`. They are `noindex` and have a canonical link to the latest page. They are not in the sitemap.
- When a page has more than 50 versions, the bar shows each version where the text changed. It also shows one "same text" version for each month, at most. The first and the latest versions are always shown.

### Sites that show only the latest version

A large site can have too many versions for the 20,000-file limit of Cloudflare Pages. Then set `[versions] history = false`:

- Each page shows only its latest real capture. There is no PAGE HISTORY bar and no `/history/` folder.
- `make_versions` still writes all versions to `versions.json`, but it copies only the latest capture of each page into `captures/`. Add `--prune` to remove the other copies from `captures/`.
- To show only the latest version in some folders, set `[versions] no_history` to their path prefixes, for example `["/exchange/", "/members/"]`. The pages in these folders show only their latest real capture. The other pages keep their PAGE HISTORY. Do not use `[versions] exclude` for this: a page in an `exclude` folder is not a page of the site.
- To keep the older versions in the repo, pack them. The tool reads them from the raw store:

  ```bash
  bash kit/wsk.sh archive_versions <site>
  ```

  The output is `sites/<site>/archive/<site>-older-versions.7z.001`, `.002` and so on. Each part is smaller than 95 MB, because GitHub refuses files larger than 100 MB. The archive has the older captures, unchanged, at `captures/<timestamp>/<host>/<path>`, with `versions.json`, `SHA256SUMS` and `README.txt`. The tool tests the archive and checks each file against `SHA256SUMS`. The build does not deploy the `archive/` folder.
- To get all versions back into `captures/`, unpack the first part into the site folder: `7z x sites/<site>/archive/<site>-older-versions.7z.001 -osites/<site>`.

### Forums

On a forum, many addresses show the same page. For example, page 2 of a thread can be at `/forums/2/7/ShowThread.aspx`, at `/forums/2/9/ShowThread.aspx` (with the ID of a post, not of the thread), and at the address of each post on that page (`/forums/permalink/7/9/ShowThread.aspx`). Often the address does not tell which page it shows, but the page itself does. A redirect page for each of these addresses can use too many files. Use these settings:

- `[[versions.content_keys]]` gives the page of a capture from its content. For a capture at a path that matches `url`, the tool searches each regex in `find` in the capture. The named groups of the matches fill the `to` template. When a group has no match, the value comes from `defaults`. When a value is missing, the capture stays at its own path.

  ```toml
  [[versions.content_keys]]
  url = '^/forums/(thread/\d+\.aspx|\d+/\d+/showthread\.aspx|permalink/\d+/\d+/showthread\.aspx)$'
  find = ['rss\.aspx\?ForumID=\d+&(?:amp;)?PostID=(?P<thread>\d+)', 'Page (?P<page>\d+) of \d+']
  defaults = { page = "1" }
  to = "/forums/{page}/{thread}/showthread.aspx"
  ```

- `[versions] alias_patterns` sends paths that match a regex to a page, also the result of a content key. The first pattern that matches is used. Use simple regexes that also work in JavaScript (no `(?i)`), because the 404 page uses them too. For example, page 1 of a thread is the thread page:

  ```toml
  alias_patterns = [['^/forums/1/(\d+)/showthread\.aspx$', '/forums/thread/\1.aspx']]
  ```

- An address belongs to the page of its latest capture that has a key. Each page shows its latest real capture from all its addresses.
- `[versions] alias_files = false`: the other addresses of a page get no redirect page. The build writes them in one file, `/alias-map.json`, with the `alias_patterns`. The build changes each link to such an address into a link to the page. The 404 page reads the map and opens the page, for example for a link from another site.
- `[localize] same_page_anchors` lists regexes of paths, for example `['^/forums/permalink/']`. A link to such a path with an anchor (`/forums/permalink/7/12/ShowThread.aspx#12`) becomes `#12` when the page has the anchor `12`. Thus the link to each post goes to the post on the same page.
- A `<link rel="alternate">` (for example an RSS feed) to an address outside the site goes to the Wayback Machine, as a link does.
- `bash kit/wsk.sh crosslinks <site> --export-paths` also writes the other addresses, as `<address><TAB><page>` lines.

### Frame sets

Many old sites use frame sets with small frames of a fixed size and no scroll bars. A full archive notice and a PAGE HISTORY bar in each frame cover the old content. Thus the `frames` step does these things:

- Each frame set gets one more row at the top, 26 pixels high (`[frames] height`). This row has the label of the archive notice, a link to the full notice, and PAGE HISTORY links for the frame set and for each frame that has older versions. The links open in the full window.
- A page in a frame of our frame set hides its notice and its bar. When the page opens alone, or with no JavaScript, it shows the full notice and bar.
- A frame set in `[[frames.fixed]]` keeps its old size in a large window. It shows in the middle, below the notice row, with the `[frames] fill` colour around it. Use this for frame sets that the old site opened in a small pop-up window, for example:

  ```toml
  [[frames.fixed]]
  regex = "(^|/)(past|future)\\.html$"
  width = 700
  height = 500
  ```

- The archived files do not change. Set `[frames] enabled = false` to keep the frame sets as they are.

### Pop-up windows

Set `[localize] popups = "same-window"` to open the pop-up windows of the old site (`window.open`) in the full window. When the page has a frame with the name of the pop-up, the address opens in that frame. Pop-up blockers stop many old pop-ups, so this is often the better choice.

### Old versions and `<base>`

An old version in `/history/` is not in the folder of its original address. Thus it gets `<base href>`, so that its relative links still work. Its links to its own anchors (`href="#"`, `href="#top"`) get the address of the file, because with `<base>` the browser sends `#` to the base folder. The latest version of a page is in the folder of its original address, so it gets no `<base>`.

## Files, query pages and old servers

The `place` tool writes these files into `static/`. Do not edit them; run the tool again.

- **Files:** each image, style sheet, script, Flash file, sound and download goes to its original path. A data file that the server sent as `text/html` but that has no HTML (for example the text that a Flash movie reads from `news.php`) is a file too. The build steps do not change it. The tool uses the latest capture from the official dates. When there is none, it uses the latest capture. When the archive has a file only with a query string (for example `nav.swf?clue=2`), the file goes to its path without the query.
- **Query pages:** a page with a query string, for example `list.asp?page=2`, goes to `list.asp__page-2.html` in the same folder. The build changes the links to this file. A visitor who comes with the old address gets the file by a small script.
- **Files of old versions:** when an old version used an image that was different at that time, the old image goes to `/history/_files/<timestamp>/<path>`. Only that old version uses it. Set `[versions] files_at_page_time = true` to do the same for the latest version of a page, when a file changed after the last capture of the page.
- **Large files:** a file that is larger than `[checks] max_file_bytes` (25 MiB) goes to `media/`, not to `static/`. Cloudflare Pages does not deploy it. The build changes each link to the file into a link to its Wayback capture.
- **`manifest.json`:** the original address, the capture time and the SHA-256 of each file that the tool wrote.

Settings for old servers, in `[site]` and `[versions]`:

- `case_insensitive = true`: the old server did not look at the case of a path (IIS). All paths are lowercase. The build changes each link to the lowercase file.
- `ignore_query`: query parameters that do not change the page, for example tracking or session codes. The tools remove them. An address that then has no query string is the page itself, and its captures are versions of that page.
- `origin`: the start of the Wayback links, for example `"http://www.microsoft.com"`.
- `index_to_dir = "always"`: `dir/default.asp`, `dir/index.html` and the like are the page `dir/`, also when `dir/` has no capture. The other addresses get redirect pages.
- `[download] scope` and `exclude` also set which pages belong to the site. On a shared host, put only the folder of the site in `scope`.
- `[download] store_only`: patterns of addresses that go into the raw store but not on the site. The download tool gets them, and the other tools skip them. Use it for a second address form of the same pages, for example the template addresses of a content system (`/Templates/Page.aspx?ID=...`) when the site also has the normal addresses.
- `url_map`: rules that give addresses a new path on our site. Each rule is `[regex, path]`. The regex must match all of the unquoted original path and query. The path can use the groups of the regex. The first rule that matches wins. Use it for addresses of server programs that have a session code: then all captures of one page get one path, and they are versions of that page. The links to these addresses go to the new path. When we do not have the page, the link goes to the Wayback Machine. With `[versions] query_pages_missing = "own"`, the link goes to the new path also when we do not have the page. Then the gap lists have it, and `[unlink]` can remove the link. A rule applies only to addresses in `[download] scope` that no `exclude` pattern matches. For example, a forum from 1996:

  ```toml
  [site]
  url_map = [
    ['/cgi-bin/WebX(\?14@\^\d+@/)?', "/forums/board/"],
    ['/cgi-bin/WebX\?1[34]@\^\d+@\.ee6c4f0', "/forums/board/simcity-2000/"],
    ['/cgi-bin/WebX\?14@\^\d+@\.ee6c4f0/(\d+)', '/forums/board/simcity-2000/\1/'],
  ]
  ```
- `[versions] show`: the capture that a page shows, when the latest real capture is not the best one, for example `{ "/forums/sc2000bbs/" = "19990428144410" }`. The other captures stay in the PAGE HISTORY bar.

### More than one original site on one host

One of our sites can have more than one original site. The first host in `original_hosts` goes at the root. Each other host goes in a folder:

```toml
[site]
original_hosts = ["legend.example.com"]
host_prefix = { "dev.example.com" = "/dev", "korea.example.co.kr" = "/korea" }
host_origin = { "korea.example.co.kr" = "http://korea.example.co.kr" }   # default: http://www.<host>

[[banner.sections]]
prefix = "/korea/"
host = "korea.example.co.kr"
era = "2002 to 2004"
wayback = "https://web.archive.org/web/2003/http://korea.example.co.kr/"
```

- A page of `korea.example.co.kr/img/a.htm` is at `/korea/img/a.htm`.
- The build resolves the links of a page on its own original host. Thus `/img/a.gif` on a page in `/korea/` goes to `/korea/img/a.gif`.
- The SEO original address and the links to the Wayback Machine use the original host of the page.
- `[[banner.sections]]` gives the pages in a folder their own original host, era and Wayback link in the archive notice. A `text` value replaces the full text of the notice for that folder, as `[banner] text` does for the site (use `{wayback_link}` for the link). Use it when the folder is not the official site of the game, for example a message board.
- In `linkmap.toml`, `to_prefix` sends the links of another site to the folder, for example `to_prefix = "/korea"`.
- `path_alias` puts a copy of a folder on the main folder, for example `path_alias = [["dev.example.com/copy/", "/main/"]]`. The page `/copy/a.html` is then the page `/main/a.html`, and the captures of the copy are versions of that page. The version list keeps the original address of each capture.

A second host can have different official dates. For example, a message board on the company host was in use for a longer time than the game site. Give its folder its own dates. A missing `start` or `end` comes from `[official]`:

```toml
[[official.sections]]
prefix = "/forums/"
end = "2000-12-31"
```

When the captures of the second host are in a different folder of the raw store (for example `game-forums/`, from an earlier download), do not download them again. Put the folder in `[download] more_stores`. Then `make_versions`, `place` and `gaps` also read that folder. The download tools write only to the folder of the site:

```toml
[download]
more_stores = ["game-forums"]
```

A second site can continue the download of a first site, for example the second phase of a large site on a second host. Then both sites use one raw store folder. Put the folder of the first site in `[download] store`. All tools then read and write that folder, and the download tool does not download a capture again when the first site has it:

```toml
[download]
store = "game"      # default: the site ID
```

A second host can also stay at the root, when its pages were in a folder that the first site does not use. Do not put the host in `host_prefix`. Put its folder in `[download] scope`. The kit then knows that the pages in that folder are from the second host:

```toml
[site]
original_hosts = ["game.example.com", "big.example.com"]

[download]
scope = ["game.example.com", "big.example.com/games/game2"]
```

- A page of `big.example.com/games/game2/a.asp` is at `/games/game2/a.asp`.
- The links, the SEO original address and the Wayback links of the pages in `/games/game2/` use `big.example.com`. The other pages use `game.example.com`.
- If the first host also has pages in that folder, the two sites collide. Find this before you build.

Some sites moved from host to host, and kept the same paths on each host. For example, the same `/us/guide/` pages were on `simcity.ea.com` in 2001 and on `simcity3000unlimited.ea.com` from 2002. Put the old hosts in `moved_hosts`:

```toml
[site]
original_hosts = ["new.example.com", "old.example.com"]
moved_hosts = ["old.example.com"]

[download]
scope = ["new.example.com", "old.example.com/us/"]
```

- The captures of each host at the same path are versions of one page.
- A moved host does not own its scope folder. The links of all pages resolve on the first host.
- The SEO original address of a page is its latest capture, on the host of that capture.
- A moved host can serve another site at a different time. For example, the home page of `simcity.ea.com` was the SimCity 4 site in 2003. Put a regex of the full address in `[localize] not_own`. A link that names that address (with `http://`, `https://` or `//`) then does not go to a page of this site. When a live link map entry has the address, the crosslinks step sends the link to our copy of the other site. Else the link goes to the Wayback Machine copy from the time of the page:

  ```toml
  [localize]
  not_own = ['^https?://(www\.)?simcity\.ea\.com(:80)?/?$']
  ```

## Missing content

### Images that were not archived

Old crawls often kept a page but not its images. Then the browser shows a broken-image icon for each image. Set `[placeholders] enabled = true` to show a box of the same size in the site colours, with the alt text of the image. Also set `[placeholders] flash = true` to show a box of the same size for each Flash movie (`<object>` or `<embed>`) whose `.swf` file was not archived. Without it, the Flash player shows a large error panel. The box removes the link to the missing file, thus the `gaps` tool does not find it. Write these files in `MISSING.md` yourself. To get the list of these files, build with `WSK_PLACEHOLDER_LIST=<file>`. The file gets one line for each missing image or Flash movie and each page that uses it (spacer images are not in the list). The build changes only the output; `captures/` and `static/` do not change. The links around the images stay. A small script does the same for rollover images that a page script loads.

A spacer image (for example `clear.gif`, or an image of 2 pixels or less) gets a transparent placeholder with no box. When a site uses a spacer image with a different name, put the file name in `[placeholders] spacers`, for example `spacers = ["P2.gif"]`.

When the menu of a page was a Flash movie that was not archived, the page has no menu. Then add `[placeholders.menus]`. The key is the file name of the `.swf` file. The value is a list of `[label, address]` pairs. That movie then becomes a bar of the same size with these links, and with the text **MENU (NOT ORIGINAL)**. This needs `[placeholders] flash = true`. The link check examines the addresses. Write in `MISSING.md` that the menu is not original. For example:

```toml
[placeholders.menus]
"nav_top_index.swf" = [["HOME", "/index.html"], ["ABOUT THE GAME", "/about.html"]]
```

An image from an FTP server (`src="ftp://..."`) also gets a box. Browsers do not load images from FTP servers, thus such an image cannot show.

### Links to lost pages

A message list of a bulletin board links to many messages that the Internet Archive did not keep. Do not show a link that goes to the 404 page. Put the folder in `[unlink] prefixes`:

```toml
[unlink]
prefixes = ["/forums/"]
```

On the pages in these folders, and on their older versions in `/history/`, each link to an address that is not in the build output is not a link any more. The text of the link stays, and a mouse pointer on it shows "This page was not archived". The build changes `<a href="X">` into `<a data-wsk-lost="X">`. The link check reads `data-wsk-lost` as a link, thus the address must be in `known_missing.txt`, and the `gaps` tool still writes it in `MISSING.md`. Links to anchors, to other hosts, and `mailto:` and `javascript:` links do not change.

### Missing addresses

Old pages link to many addresses that the Internet Archive does not have. Each of these addresses must be in `known_missing.txt`, and `MISSING.md` must tell why. The `gaps` tool does this work for you.

1. Build the site:

   ```bash
   bash kit/build.sh <site>
   ```

2. Write the list of missing addresses:

   ```bash
   bash kit/wsk.sh gaps <site> --write
   ```

3. Build the site again. The link check now accepts the missing addresses.

The tool finds the reason for each address in the capture index and the fetch log. For example, the Internet Archive did not capture the address, or it has only redirect captures. The tool writes one block in `known_missing.txt` (`path:` and `anchor:` lines) and one block in `MISSING.md`. It does not change the other text of these files. Write your own notes outside the blocks.

`[gaps] dynamic` in `site.toml` lists the path parts of server programs, for example `/cgi-bin/`. These addresses get the reason "server program".

### Files from a sister site

Some sites had a sister site from the same agency, with the same paths, for example a European site with the same layout. When the Internet Archive lost a file of our site but has the sister site's file at the same path, the sister file can fill the gap:

1. Put the sister host in `site.toml`:

   ```toml
   [substitute]
   hosts = ["sister.example.com"]
   note = ""        # text of the MISSING.md block; empty = the kit text
   ```

2. Get the index and the captures of the sister site. The `cdx` tool also indexes the `[substitute]` hosts. `download --substitute` gets all captures of these hosts into the raw store:

   ```bash
   bash kit/wsk.sh cdx <site>
   bash kit/wsk.sh download <site> --substitute
   ```

3. Do `bash kit/wsk.sh place <site>` again.

- The tool uses a sister file only when a page of our site uses the path and our hosts have no file there. A file of our hosts always wins. An HTML error page at the address of an image is not a file.
- The tool finds the paths in the page versions that the PAGE HISTORY bar shows, in the query pages, and in the scripts and style sheets.
- Sister pages are not used. Our site shows only the pages of our hosts.
- In `manifest.json`, each sister file has `"substitute": true`, its real address (`original`) and the address that the page used (`substitute_for`).
- The tool writes the list of sister files in a block of `MISSING.md`. Thus, nobody thinks that they are captures of our hosts.

### Files on another host

Old download pages often link to files on a different host, for example `download.microsoft.com`. Some pages also show an image from a different host, for example a logo in the footer. When that host is not available, the browser waits for the image. To keep these files and to link them to their captures:

1. Find the files and get their CDX rows. The rows go to `sites/<site>/cdx/external.cdx`:

   ```bash
   bash kit/wsk.sh requisites <site> --external download.microsoft.com
   ```

2. Download the files into the raw store:

   ```bash
   bash kit/wsk.sh download <site> --external
   ```

3. Put the host in `[localize] wayback_hosts` in `site.toml`. The build then changes each link to a file, and each image address, with a capture into a link to that capture. It uses the latest capture at or before the time of the page, else the first capture after it. A link to a file with no capture does not change. Write these files in `MISSING.md`.

## Cross-links

`linkmap.toml` maps each original host to our host. The `crosslinks` step changes only the build output. The archived files do not change. The step changes links in pages and in `.js` files, because old scripts write links with `document.write` (for example a banner that links to a sister site).

- Only entries with `live = true` are used. Set `live = true` only after the site is deployed and answers correctly.
- A site can link to one of our hosts before it is live. Put the host in `[crosslinks] live` in `site.toml`, for example `live = ["zootycoon2.pilzbros.com"]`. Use this only for a sister site that is on its way.
- When a live entry is a folder of this site's own original host (for example `microsoft.com/games/zootycoon/zoo2/` in the Zoo Tycoon site), the build also writes `_redirects` rules for that folder. Then a link that the build cannot change, for example a link in a Flash movie, also goes to the other site.
- One original site can be on two of our sites, when it has more files than one site can have. Then one folder can have pages of both sites, for example `/ex/results/` on one site and `/ex/results/r.php` on the other. Give each part its own entry with a `path_prefix`, also the parts of this site. Put the other site in `[crosslinks] live` of each site. A `_redirects` rule is not possible for a folder that this site also serves. Thus `404.html` gets a small script: an address of the other site's part opens on the other site. The entries to this site's own host stop the script, also when they are not live, so that the two sites do not send an address to each other.
- A link goes to the same path on our host. When we do not have that page, the link goes to the home page of our host.
- When two entries have the same host, the entry with the longer `path_prefix` is used. For example, `simcity.ea.com` with `path_prefix = "/us/"` goes to the SimCity 3000 Unlimited site, and all other paths of `simcity.ea.com` go to the SimCity 4 site. The `localize` step uses the same rule.
- `to_prefix` puts the path in a folder of our host, for an original site that is in a folder (see [More than one original site on one host](#more-than-one-original-site-on-one-host)).
- To tell the kit which pages another site has, put its path list in `linkmap.d/<host>.paths`. Make the list with `bash kit/wsk.sh crosslinks <site> --export-paths`.
- A line `<address><TAB><page>` in a `.paths` file is another address of a page. A link to that address goes to the page.
- `case_insensitive = true` in a link entry compares the path in lowercase, for a target site from an IIS server.
- `missing = "wayback"` in a link entry sends a link to a path that the `.paths` file does not have to its Wayback Machine copy, not to the home page of our host.

## Settings

Each site has its settings in `sites/<site>/site.toml`. The template from `new_site.sh` has each value with a comment. These are the sections:

| Section | Contents |
| --- | --- |
| `[site]` | Site ID, name, game, our host, original hosts, language. |
| `[official]` | First and last date of the official site. `[[official.sections]]`: other dates for a folder. |
| `[paths]` | Paths of `versions.json`, `captures/`, `known_missing.txt` and the output. |
| `[rights]` | Rights holder, companies, Wayback link for the banner. |
| `[theme]` | Colours, font and width of the banner and the PAGE HISTORY bar. |
| `[banner]` | Label and era of the archive notice. |
| `[seo]` | Site name, title suffix, share image, descriptions, game data, languages. |
| `[versions]` | Version limit, history on or off, session-code patterns, markers of captures that are not real, aliases and content keys (forums). |
| `[placeholders]` | On or off, and the colours of the boxes for images that were not archived. `[placeholders.menus]`: menus of links for lost Flash menus. |
| `[flash]` | Address of the Ruffle script, and the Ruffle `autoplay` and `unmute_overlay` settings. Set `autoplay = "on"` and `unmute_overlay = "hidden"` when the menus of a site are Flash movies with sound. Without these settings, such a menu shows only a play button. |
| `[unlink]` | `prefixes`: folders whose pages get no links to lost pages, for example `["/forums/"]`. |
| `[localize]` | `wayback_hosts` for files on other hosts; `popups = "same-window"` to open pop-up windows in the full window; `same_page_anchors` for forum post links; `not_own` for addresses on an original host that are part of another site. |
| `[frames]` | `enabled` and `height` of the notice row of frame sets; `fill` and `[[frames.fixed]]` for frame sets of a fixed size. |
| `[[compat]]` | Style sheets and scripts for pages whose old scripts (for Internet Explorer 4 or Netscape 4) do not run in modern browsers, for example to show hidden text. See `wsk/compat.py`. |
| `[charset]` | The charset of pages that declare none: `default` (Windows-1252), and `prefixes` for folders, for example `{ "/korea/" = "cp949" }`. A page that declares a charset is read with it. |
| `[checks]` | File limit and extra issue-name patterns. |
| `[gaps]` | Path parts of server programs, for the `gaps` tool. |
| `[download]` | Hosts and paths to download, and patterns to skip. `more_stores`: other raw store folders of the site. `store`: the raw store folder of the site (default: the site ID). |
| `[substitute]` | Sister hosts with the same paths, whose files can fill gaps. |

## Keep the kit copy up to date

Do not change files in a site repo's `kit/` folder. To fix a tool:

1. Change the tool in this repo.
2. Run the tests: `bash tests/run_tests.sh`.
3. Make a new version tag, for example `v1.1.0`.
4. In the site repo, copy the new version into `kit/`:

   ```bash
   bash kit/sync_kit.sh v1.1.0
   ```

5. Build the site, and then commit `kit/`.

## Commit rules

Each repo has a commit hook that refuses a commit when:

- the message has a `Co-Authored-By` line;
- the message or the branch name has a task tracker issue name;
- the message names an AI tool.

Install the hook one time in each clone:

```bash
bash kit/install_hooks.sh     # site repo
bash install_hooks.sh         # this repo
```

## Writing standard

Text that we write must obey ASD-STE100. This includes READMEs, `MISSING.md`, the archive notice, the PAGE HISTORY bar, hub pages and 404 pages. Do not edit recovered text. Use [STE-CHECKLIST.md](STE-CHECKLIST.md) before you finish.

## Tests

```bash
bash tests/run_tests.sh
```

The tests do not use the network. They test the version rule, the store paths, the site paths, the cross-links, the issue-reference check, the commit hook, the build of an empty site, the versions build from captures, the `place` and `localize` steps on a site in a folder of a shared IIS host, the files from a sister site, the message board of a second host in a folder, and a forum with content keys and an alias map.
