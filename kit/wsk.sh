#!/usr/bin/env bash
#
# wsk.sh <tool> <site> [options]: run one kit tool.
#
#     bash kit/wsk.sh cdx simcity3000                 # full CDX index into the raw store
#     bash kit/wsk.sh download simcity3000 --dry-run  # plan the downloads
#     bash kit/wsk.sh download simcity3000            # download into the raw store
#     bash kit/wsk.sh make_versions simcity3000       # captures/ and versions.json
#     bash kit/wsk.sh requisites simcity3000          # files that the pages use from other paths
#     bash kit/wsk.sh place simcity3000               # files and query pages into static/
#     bash kit/wsk.sh gaps simcity3000 --write        # explain missing addresses (after a build)
#     bash kit/wsk.sh archive_versions simcity3000    # pack older versions (history = false)
#     bash kit/wsk.sh lanes                           # test the network lanes
#     bash kit/wsk.sh preview simcity3000 --port 8820 # serve the build on the LAN
#     bash kit/wsk.sh seo simcity3000 --check         # one build step, report only
#
# Tools: cdx, download, make_versions, requisites, place, lanes, normalize_charset,
# versions, localize, contents, sitemap, seo, crosslinks, placeholders, unlink, banner, flash, linkcheck, seo_check, count_check,
# issueref_check, gaps, preview, archive_versions.
set -euo pipefail
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export WSK_REPO="${WSK_REPO:-$PWD}"
export PYTHONPATH="$KIT${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
TOOL="${1:-}"
if [ -z "$TOOL" ]; then
  sed -n '3,18p' "$0" >&2
  exit 2
fi
shift
if [ "$TOOL" = "lanes" ]; then
  exec "${PYTHON:-python3}" -c 'from wsk import lanes; import sys; sys.exit(0 if lanes.test_lanes() else 1)'
fi
exec "${PYTHON:-python3}" -m "wsk.$TOOL" "$@"
