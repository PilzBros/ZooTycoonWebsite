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
  .commit-identity          the allowed commit author: "Name <email>"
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
| 2 | `normalize_charset` | Changes all pages to UTF-8. |
| 3 | `versions` | Shows the latest capture on each page. Adds the PAGE HISTORY bar and the `/history/` pages. Makes redirect pages for the other addresses of a page (for example `default.asp`). |
| 4 | `localize` | Changes links to the original host into links to our files. Sends links to pages outside the site to the Wayback Machine. Adds `_headers` rules for `.php`, `.phtml`, `.asp`, `.aspx`, `.shtml`, `.jsp` and `.cfm` pages. |
| 5 | `sitemap` | Makes `sitemap.xml` and `robots.txt`. |
| 6 | `seo` | Adds the description, canonical address, Open Graph, Twitter, hreflang and JSON-LD tags. |
| 7 | `crosslinks` | Changes links to original hosts into links to our live sites. |
| 8 | `banner` | Adds the archive notice to each page. |
| 9 | `flash` | Adds the Ruffle Flash player to the pages that have Flash, and to the pages with a Flash detection script (for example `MM_FlashDispatch`). |
| 10 | `linkcheck` | Fails when an internal link or an anchor is broken. |
| 11 | `seo_check` | Fails when an indexable page has no title, description or canonical address, or when the sitemap is not correct. |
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

The preview obeys the `/*.<ext>` Content-Type rules in `_headers`, the `_redirects` lines with a fixed path, the 404 page, and the `/x` to `/x.html` rule of Cloudflare Pages. It does not do the `*` rules of `_redirects`.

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
- A frame set and an archived redirect page (`<meta http-equiv="refresh">`) are real pages, also with little text. When all captures of a page are short (a menu in a frame), the short captures are real.
- Set `[versions] redirects_are_pages = false` when a redirect must not be a version. Then a page that only sends the browser on at once (refresh of 0 seconds, almost no text) is not real.
- An archived redirect page of 0 or 1 seconds is not indexed and is not in the sitemap. The build changes its address to our page, as it does for links.
- The official dates include the full last day: `end = "2000-08-14"` includes a capture at 23:00 on that day.
- A version is a capture with different bytes from the version before it. When only ads or session codes changed, the version shows "same text".
- The PAGE HISTORY bar is below the archive notice. It has **Older**, **Versions (N)** and **Newer** controls. The menu groups the versions by year. It works without JavaScript.
- An older version has a red bar and a link back to the latest version.
- Old versions are at `/history/<page>/<timestamp>.html`. They are `noindex` and have a canonical link to the latest page. They are not in the sitemap.
- When a page has more than 50 versions, the bar shows each version where the text changed. It also shows one "same text" version for each month, at most. The first and the latest versions are always shown.

## Files, query pages and old servers

The `place` tool writes these files into `static/`. Do not edit them; run the tool again.

- **Files:** each image, style sheet, script, Flash file, sound and download goes to its original path. A data file that the server sent as `text/html` but that has no HTML (for example the text that a Flash movie reads from `news.php`) is a file too. The build steps do not change it. The tool uses the latest capture from the official dates. When there is none, it uses the latest capture.
- **Query pages:** a page with a query string, for example `list.asp?page=2`, goes to `list.asp__page-2.html` in the same folder. The build changes the links to this file. A visitor who comes with the old address gets the file by a small script.
- **Files of old versions:** when an old version used an image that was different at that time, the old image goes to `/history/_files/<timestamp>/<path>`. Only that old version uses it.
- **`manifest.json`:** the original address, the capture time and the SHA-256 of each file that the tool wrote.

Settings for old servers, in `[site]` and `[versions]`:

- `case_insensitive = true`: the old server did not look at the case of a path (IIS). All paths are lowercase. The build changes each link to the lowercase file.
- `ignore_query`: query parameters that do not change the page, for example tracking or session codes. The tools remove them. An address that then has no query string is the page itself, and its captures are versions of that page.
- `origin`: the start of the Wayback links, for example `"http://www.microsoft.com"`.
- `index_to_dir = "always"`: `dir/default.asp`, `dir/index.html` and the like are the page `dir/`, also when `dir/` has no capture. The other addresses get redirect pages.
- `[download] scope` and `exclude` also set which pages belong to the site. On a shared host, put only the folder of the site in `scope`.

## Missing content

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

### Downloads on another host

Old download pages often link to files on a different host, for example `download.microsoft.com`. To keep these files and to link them to their captures:

1. Find the files and get their CDX rows. The rows go to `sites/<site>/cdx/external.cdx`:

   ```bash
   bash kit/wsk.sh requisites <site> --external download.microsoft.com
   ```

2. Download the files into the raw store:

   ```bash
   bash kit/wsk.sh download <site> --external
   ```

3. Put the host in `[localize] wayback_hosts` in `site.toml`. The build then changes each link to a file with a capture into a link to that capture. A link to a file with no capture does not change. Write these files in `MISSING.md`.

## Cross-links

`linkmap.toml` maps each original host to our host. The `crosslinks` step changes only the build output. The archived files do not change.

- Only entries with `live = true` are used. Set `live = true` only after the site is deployed and answers correctly.
- A link goes to the same path on our host. When we do not have that page, the link goes to the home page of our host.
- To tell the kit which pages another site has, put its path list in `linkmap.d/<host>.paths`. Make the list with `bash kit/wsk.sh crosslinks <site> --export-paths`.

## Settings

Each site has its settings in `sites/<site>/site.toml`. The template from `new_site.sh` has each value with a comment. These are the sections:

| Section | Contents |
| --- | --- |
| `[site]` | Site ID, name, game, our host, original hosts, language. |
| `[official]` | First and last date of the official site. |
| `[paths]` | Paths of `versions.json`, `captures/`, `known_missing.txt` and the output. |
| `[rights]` | Rights holder, companies, Wayback link for the banner. |
| `[theme]` | Colours, font and width of the banner and the PAGE HISTORY bar. |
| `[banner]` | Label and era of the archive notice. |
| `[seo]` | Site name, title suffix, share image, descriptions, game data, languages. |
| `[versions]` | Version limit, session-code patterns, markers of captures that are not real. |
| `[flash]` | Address of the Ruffle script. |
| `[checks]` | File limit and extra issue-name patterns. |
| `[gaps]` | Path parts of server programs, for the `gaps` tool. |
| `[download]` | Hosts and paths to download, and patterns to skip. |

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

- the author or the committer is not the identity in `.commit-identity`;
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

The tests do not use the network. They test the version rule, the store paths, the site paths, the cross-links, the issue-reference check, the commit hook, the build of an empty site, the versions build from captures, and the `place` and `localize` steps on a site in a folder of a shared IIS host.
