#!/usr/bin/env bash
#
# new_site.sh <site> [host] [game]: make a new site folder from the template.
#
# Run it from the root of a site repo:
#     bash kit/new_site.sh simcity3000 simcity3000.pilzbros.com "SimCity 3000"
#
# It makes sites/<site>/ with site.toml, a small Hugo site (home page and 404
# page), and empty static/, captures/ and cdx/ folders. Then edit site.toml.
# The new site builds at once with: bash kit/build.sh <site>
set -euo pipefail
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SITE="${1:-}"
HOST="${2:-$SITE.pilzbros.com}"
GAME="${3:-$SITE}"
if ! [[ "$SITE" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
  echo "usage: bash kit/new_site.sh <site> [host] [game]   (site: a-z, 0-9 and -)" >&2
  exit 2
fi
DEST="${WSK_REPO:-$PWD}/sites/$SITE"
if [ -e "$DEST" ]; then
  echo "error: $DEST is already there." >&2
  exit 2
fi
mkdir -p "$(dirname "$DEST")"
cp -a "$KIT/templates/site" "$DEST"
python3 - "$DEST" "$SITE" "$HOST" "$GAME" <<'PY'
import os, sys
dest, site, host, game = sys.argv[1:]
for root, _dirs, files in os.walk(dest):
    for name in files:
        path = os.path.join(root, name)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        new = text.replace("@SITE@", site).replace("@HOST@", host).replace("@GAME@", game)
        if new != text:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(new)
PY
echo "Made $DEST"
echo "Next: edit $DEST/site.toml, then run: bash kit/build.sh $SITE"
