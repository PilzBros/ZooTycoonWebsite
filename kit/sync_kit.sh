#!/usr/bin/env bash
#
# sync_kit.sh <version> [repo]: copy one pinned kit version into a site repo's kit/.
#
#     bash kit/sync_kit.sh v1.0.0              # from the site repo root
#     bash /path/to/WaybackSiteKit/sync_kit.sh v1.0.0 /path/to/SiteRepo
#
# <version> is a tag or a commit of the kit repo. The script replaces kit/ with
# the files of that version (no .git, no tests) and writes kit/KIT_VERSION with
# the version and the full commit. Then commit kit/ in the site repo.
#
# Source: WSK_SOURCE (a clone or a URL). Default:
#   https://github.com/PilzBros/WaybackSiteKit.git
# Do not change files in kit/ by hand. Change the kit repo, make a new version,
# and sync again.
set -euo pipefail
VERSION="${1:-}"
REPO="$(cd "${2:-$PWD}" && pwd)"
SRC="${WSK_SOURCE:-https://github.com/PilzBros/WaybackSiteKit.git}"
if [ -z "$VERSION" ]; then
  echo "usage: bash kit/sync_kit.sh <tag-or-commit> [site-repo]" >&2
  exit 2
fi
[ -d "$REPO/.git" ] || { echo "error: $REPO is not a git repo" >&2; exit 2; }
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
git clone -q "$SRC" "$TMP/kit"
git -C "$TMP/kit" -c advice.detachedHead=false checkout -q "$VERSION"
COMMIT="$(git -C "$TMP/kit" rev-parse HEAD)"
rm -rf "$TMP/kit/.git" "$TMP/kit/tests"
printf 'version = %s\ncommit = %s\n' "$VERSION" "$COMMIT" > "$TMP/kit/KIT_VERSION"
# Copy the new version next to the old one, then swap them with a rename. A
# tool that runs from kit/ (for example a download) keeps its open files, and
# kit/ is never empty or half copied.
NEW="$REPO/.kit-new.$$"
OLD="$REPO/.kit-old.$$"
rm -rf "$NEW"
cp -a "$TMP/kit" "$NEW"
[ -e "$REPO/kit" ] && mv "$REPO/kit" "$OLD"
mv "$NEW" "$REPO/kit"
if [ -e "$OLD" ] && ! rm -rf "$OLD" 2>/dev/null; then
  echo "note: could not remove $OLD now (files are in use). Remove it later." >&2
fi
echo "kit/ is now WaybackSiteKit $VERSION ($COMMIT)"
