#!/usr/bin/env bash
#
# build.sh <site>: build one site into sites/<site>/public and run all checks.
#
# Run it from the root of the site repo:
#     bash kit/build.sh <site>
#
# Steps (a failed step or check stops the build):
#   1. Hugo                 makes the site from sites/<site>/
#   2. charset              makes all pages, scripts and style sheets UTF-8
#   3. versions             latest capture on each page, PAGE HISTORY bar, /history/
#   4. localize             links to the original host go to our files
#   4b. contents            list of all recovered pages (when [contents] enabled)
#   5. sitemap              sitemap.xml and robots.txt
#   6. seo                  description, canonical, Open Graph, JSON-LD, hreflang
#   7. crosslinks           links to original hosts go to our live sites
#   7b. placeholders        a box for each image that was not archived (when enabled)
#   7c. unlink              no links to lost pages in the [unlink] folders (when set)
#   8. banner               the archive notice on every page
#   8b. frames              a thin notice row on frame sets; the pages in their frames hide the notice
#   8c. compat              style fixes from [[compat]] for old browser code (when set)
#   9. flash                Ruffle on the pages that have Flash
#  10. link check           no broken internal link or anchor
#  11. seo check            title, description and canonical on indexable pages
#  12. file count check     not more than 19,000 files, no file over 25 MiB
#  13. issue-reference check  no task tracker issue name in a file
#
# Do not deploy the output of Hugo alone. It does not have the notice, the
# PAGE HISTORY bar or the latest captures.
#
# Environment:
#   SITE_URL   the address of the site, with http:// or https:// (default:
#              https://<host> from site.toml; a value with no http:// or https:// is ignored)
#   PYTHON     the Python 3.11+ program (default: python3)
#   HUGO       the Hugo program (default: hugo)
set -euo pipefail

KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SITE="${1:-}"
if [ -z "$SITE" ]; then
  echo "usage: bash kit/build.sh <site>" >&2
  exit 2
fi
export WSK_REPO="${WSK_REPO:-$PWD}"
export PYTHONPATH="$KIT${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
PY="${PYTHON:-python3}"
HUGO="${HUGO:-hugo}"

"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' || {
  echo "error: the kit needs Python 3.11 or later." >&2; exit 2; }

eval "$("$PY" -m wsk.shellvars "$SITE")"
export SITE_URL

step() { echo; echo "==> $*"; }

step "Build $SITE_ID for $SITE_URL"
if [ "$SITE_HUGO" = "1" ]; then
  "$HUGO" --gc --cleanDestinationDir --source "$SITE_DIR" --destination "$SITE_PUBLIC" \
    --baseURL "$SITE_URL/"
else
  rm -rf "$SITE_PUBLIC"
  cp -a "$SITE_DIR/static" "$SITE_PUBLIC"
fi

step "charset";    "$PY" -m wsk.normalize_charset "$SITE"
step "versions";   "$PY" -m wsk.versions "$SITE"
step "localize";   "$PY" -m wsk.localize "$SITE"
step "contents";   "$PY" -m wsk.contents "$SITE"
step "sitemap";    "$PY" -m wsk.sitemap "$SITE"
step "seo";        "$PY" -m wsk.seo "$SITE"
step "crosslinks"; "$PY" -m wsk.crosslinks "$SITE"
step "placeholders"; "$PY" -m wsk.placeholders "$SITE"
step "unlink";     "$PY" -m wsk.unlink "$SITE"
step "banner";     "$PY" -m wsk.banner "$SITE"
step "frames";     "$PY" -m wsk.frames "$SITE"
step "compat";     "$PY" -m wsk.compat "$SITE"
step "flash";      "$PY" -m wsk.flash "$SITE"
step "link check"; "$PY" -m wsk.linkcheck "$SITE"
step "seo check";  "$PY" -m wsk.seo_check "$SITE"
step "file count check"; "$PY" -m wsk.count_check "$SITE"
step "issue-reference check"
"$PY" -m wsk.issueref_check --site "$SITE" "$SITE_DIR" "$KIT"

echo
echo "==> Build complete: $SITE_PUBLIC"
